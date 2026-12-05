"""Read-only Claude evaluation helpers; no model calls on import."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent

def sha(data):
    return hashlib.sha256(data).hexdigest()

def files_digest(path):
    items={}
    for p in sorted(Path(path).rglob('*')):
        if '__pycache__' in p.parts or p.suffix=='.pyc': continue
        if p.is_symlink(): raise ValueError(f'Symlink in frozen input: {p}')
        if p.is_file(): items[p.relative_to(path).as_posix()]=sha(p.read_bytes())
    return items

def write(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Never silently reuse or overwrite an experiment artifact.
    with path.open('x') as f: json.dump(value,f,indent=2)

def parse_stream(stdout, returncode):
    invalid=[]; calls=[]; tool_errors=[]; terminal=None; models=set()
    for line in stdout.splitlines():
        if not line.strip(): continue
        try: event=json.loads(line)
        except ValueError: invalid.append(line); continue
        if not isinstance(event,dict):invalid.append(line);continue
        if event.get('type') in ['assistant','user']:
            message=event.get('message',{})
            if not isinstance(message,dict):invalid.append(line);continue
            model=message.get('model')
            if isinstance(model,str):models.add(model)
            content=message.get('content',[])
            if isinstance(content,str):content=[]
            if not isinstance(content,list):invalid.append(line);continue
            for c in content:
                if not isinstance(c,dict):invalid.append(line);continue
                if c.get('type')=='tool_use':calls.append(c)
                if c.get('type')=='tool_result' and c.get('is_error'):tool_errors.append(c)
        if event.get('type')=='result':terminal=event
    denied=(terminal or {}).get('permission_denials',[])
    answer=(terminal or {}).get('result','')
    if not isinstance(answer,str):invalid.append('Non-text result');answer=''
    valid=returncode==0 and terminal is not None and not terminal.get('is_error') and bool(answer.strip()) and not tool_errors and not denied and not invalid
    return {'valid':valid,'result':answer,
            'calls':calls,'tool_errors':tool_errors,'permission_denials':denied,
            'observed_models':sorted(models),'cost_usd':(terminal or {}).get('total_cost_usd'),
            'terminal':terminal,'unparsed_lines':invalid}

def run_until_skill(cmd, cwd, timeout):
    """Run a stream-json session and stop it at its first Skill tool call. Returns (stdout, stderr, code, stopped):
    a stopped run has code 0 and no result event; one that never loads a skill runs to its own end."""
    p=subprocess.Popen(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL,text=True)
    lines=[];stopped=False;deadline=time.monotonic()+timeout
    try:
        for line in p.stdout:
            lines.append(line)
            if '"Skill"' in line:
                try:event=json.loads(line)
                except ValueError:event={}
                content=(event.get('message') or {}).get('content') if event.get('type')=='assistant' else None
                if isinstance(content,list) and any(isinstance(c,dict) and c.get('type')=='tool_use' and c.get('name')=='Skill' for c in content):
                    stopped=True;break
            if time.monotonic()>deadline:break
    finally:
        if p.poll() is None:
            p.terminate()
            try:p.wait(10)
            except subprocess.TimeoutExpired:p.kill();p.wait()
    stderr=p.stderr.read() if p.stderr else ''
    if stopped:return ''.join(lines),stderr,0,True
    if time.monotonic()>deadline and p.returncode not in (0,):return ''.join(lines),stderr,124,False
    return ''.join(lines),stderr,p.returncode,False

def invoke(prompt, model, cwd, plugin=None, tools='Read,Glob,Grep,Skill,Agent', timeout=900, stop_at_skill=False):
    cmd=['claude','--restricted','--setting-sources','','--strict-mcp-config',
         '--mcp-config','{"mcpServers":{}}','--model',model,'--tools',tools,
         '--output-format','stream-json','--verbose','-p',prompt]
    if tools:cmd+=['--allowedTools',tools]
    for one in (plugin if isinstance(plugin,(list,tuple)) else [plugin] if plugin else []):
        cmd+=['--plugin-dir',str(one),'--add-dir',str(one)]
    started=time.monotonic()
    if stop_at_skill:
        stdout,stderr,code,stopped=run_until_skill(cmd,cwd,timeout)
        result=parse_stream(stdout,code)
        result.update(stdout=stdout,stderr=stderr,returncode=code,seconds=time.monotonic()-started,command=cmd,stopped_at_skill=stopped)
        return result
    try:
        p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=timeout)
        stdout,stderr,code=p.stdout,p.stderr,p.returncode
    except subprocess.TimeoutExpired as e:
        stdout=e.stdout or '';stderr=e.stderr or ''
        if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
        if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
        code=124
    except OSError as e:
        stdout='';stderr=str(e);code=127
    result=parse_stream(stdout,code)
    result.update(stdout=stdout,stderr=stderr,returncode=code,seconds=time.monotonic()-started,command=cmd)
    return result

def verify_frozen(experiment):
    experiment=Path(experiment)
    m=json.loads((experiment/'manifest.json').read_text())
    for name,expected in m['frozen'].items():
        p=experiment/name
        actual=files_digest(p) if p.is_dir() else sha(p.read_bytes())
        if actual!=expected: raise ValueError(f'Experiment input drift: {name}')
    return m

def combine_orders(judgments):
    if len(judgments)!=2 or {j['order'] for j in judgments}!={'AB','BA'}:
        return 'incomplete'
    choices={j['preference'] for j in judgments}
    return choices.pop() if len(choices)==1 else 'order_sensitive'

ANSWER_TOOLS='Read,Glob,Grep,Skill,Agent'
WORKSPACE_TOOLS='Read,Glob,Grep,Skill,Agent,Write,Edit,Bash'
SHELL_TOOLS={'Bash'}
# Looking outside the scratch folder (a screenshot saved in a temp folder, say) is refused; it changes nothing.
READ_ONLY_TOOLS={'Read','Glob','Grep'}

def workspace_validity(result, produced, artifact_check=None, score=None, required_scores=()):
    """Whether a workspace run counts, which refusals it carried, and why it does not count.

    Failed shell commands are normal while working. A refused shell command, or a refused read-only call
    (Read, Glob, Grep), is tolerated when the run still delivered: it ended cleanly with a reply, kept working after the refusal, wrote or changed at least one file,
    passed the artifact check when the task names artifacts, and its scorer found every required_scores key when
    the task names them. Any other refusal (a write, a skill), an error, unparsed output or an empty reply
    invalidates the run. Tolerated refusals stay on the run record for analyze.py to report."""
    t=result.get('terminal') or {}
    reasons=[]
    if result['returncode']!=0:reasons.append(f'exit code {result["returncode"]}')
    if not t:reasons.append('no result event')
    elif t.get('is_error'):reasons.append('error result')
    if not result['result'].strip():reasons.append('empty reply')
    if result['unparsed_lines']:reasons.append('unparsed stream lines')
    denials=result['permission_denials']
    if denials:
        refused=sorted({str(d.get('tool_name') if isinstance(d,dict) else None) for d in denials}-SHELL_TOOLS-READ_ONLY_TOOLS)
        if refused:reasons.append(f'refused {", ".join(refused)}')
        ids=[c.get('id') for c in result.get('calls',[])]
        if ids and any(isinstance(d,dict) and d.get('tool_use_id')==ids[-1] for d in denials):reasons.append('stopped at a refused command')
        if not produced:reasons.append('refused command and no files produced')
        if artifact_check is not None and not artifact_check['valid']:reasons.append('refused command and artifact check failed')
        if required_scores:
            if not isinstance(score,dict) or score.get('returncode')!=0 or 'error' in score:reasons.append('refused command and scorer failed')
            else:
                absent=[k for k in required_scores if not score.get(k)]
                if absent:reasons.append(f'refused command and deliverable missing: {", ".join(absent)}')
    valid=not reasons
    return {'valid':valid,'tolerated_denials':len(denials) if valid else 0,'invalid_reasons':reasons}
ARTIFACTS={'record.json','kpi-tree.json','findings.json','benchmark.json','vendors.json','opportunities.json','results.json'}

def validate_task(t, where='task'):
    """Reject malformed tasks before any model call. Returns the task with defaults applied."""
    if not isinstance(t,dict):raise ValueError(f'{where}: task must be an object')
    for key in ['id','prompt','critical']:
        if not isinstance(t.get(key),str) or not t[key].strip():raise ValueError(f'{where}: missing {key}')
    if not t['id'].replace('-','').replace('_','').isalnum():raise ValueError(f'{where}: unsafe id {t["id"]!r}')
    if not isinstance(t.get('rubric'),list) or not t['rubric'] or not all(isinstance(r,str) for r in t['rubric']):
        raise ValueError(f'{t["id"]}: rubric must be a non-empty list of strings')
    if t.get('skill') is not None and not isinstance(t['skill'],str):raise ValueError(f'{t["id"]}: skill must be a name or null')
    if t.get('skill') is None and not t.get('near'):raise ValueError(f'{t["id"]}: non-trigger tasks list the skills they are "near"')
    mode=t.setdefault('mode','answer')
    if mode not in ('answer','workspace'):raise ValueError(f'{t["id"]}: mode must be answer or workspace')
    expect=t.setdefault('expect_artifacts',[])
    if not set(expect)<=ARTIFACTS:raise ValueError(f'{t["id"]}: unknown artifacts {sorted(set(expect)-ARTIFACTS)}')
    required=t.get('required_scores',[])
    if not isinstance(required,list) or not all(isinstance(k,str) for k in required):raise ValueError(f'{t["id"]}: required_scores must be a list of scorer keys')
    if required and not t.get('scorer'):raise ValueError(f'{t["id"]}: required_scores needs a scorer')
    if 'scorer_key' in t and (not isinstance(t['scorer_key'],dict) or not t.get('scorer')):
        raise ValueError(f'{t["id"]}: scorer_key must be an object and needs a scorer')
    if (expect or t.get('fixture') or t.get('scorer')) and mode!='workspace':
        raise ValueError(f'{t["id"]}: fixtures, scorers and artifacts need mode "workspace"')
    return t

def load_tasks(paths):
    """Tasks from files or folders of *.json. Fixture and scorer paths resolve relative to their task file."""
    files=[]
    for p in paths:
        p=Path(p)
        files+=sorted(p.glob('*.json')) if p.is_dir() else [p]
    if not files:raise ValueError('No task files found')
    tasks=[]
    for f in files:
        data=json.loads(f.read_text())
        if not isinstance(data,list):raise ValueError(f'{f}: expected a list of tasks')
        for t in data:
            t=validate_task(t,str(f))
            for key in ['fixture','scorer']:
                if t.get(key):
                    target=(f.parent/t[key]).resolve()
                    if not target.exists():raise ValueError(f'{t["id"]}: {key} not found: {target}')
                    t[key]=str(target)
            tasks.append(t)
    ids=[t['id'] for t in tasks]
    if len(ids)!=len(set(ids)):raise ValueError('Task ids must be unique across files')
    return tasks

def snapshot_workspace(cwd, limit=200_000):
    """Text files a workspace run produced, for judging and audit. Binary and large files are listed only."""
    files={}
    for p in sorted(Path(cwd).rglob('*')):
        if not p.is_file() or '.git' in p.parts:continue
        rel=p.relative_to(cwd).as_posix()
        data=p.read_bytes()
        if p.suffix.lower() in OFFICE:files[rel]=extract_text(p)[:limit];continue
        try:files[rel]=data.decode() if len(data)<=limit else f'<{len(data)} bytes, not captured>'
        except UnicodeDecodeError:files[rel]=f'<binary {len(data)} bytes>'
    return files

OFFICE={'.docx','.xlsx','.pptx','.pdf'}

def extract_text(path):
    """Readable text from Office/PDF deliverables so judges can assess them. Optional libraries; degrades to a note."""
    path=Path(path);kind=path.suffix.lower()
    try:
        if kind=='.docx':
            import docx
            d=docx.Document(str(path))
            parts=[p.text for p in d.paragraphs]+[' | '.join(c.text for c in r.cells) for t in d.tables for r in t.rows]
        elif kind=='.xlsx':
            import openpyxl
            wb=openpyxl.load_workbook(str(path),data_only=False,read_only=True)
            parts=[]
            for ws in wb.worksheets:
                parts.append(f'## Sheet: {ws.title}')
                parts+=[' | '.join('' if v is None else str(v) for v in row) for row in ws.iter_rows(values_only=True) if any(v is not None for v in row)]
        elif kind=='.pptx':
            import pptx
            parts=[]
            for i,slide in enumerate(pptx.Presentation(str(path)).slides,1):
                parts.append(f'## Slide {i}')
                parts+=[sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        elif kind=='.pdf':
            import pypdf
            parts=[(pg.extract_text() or '') for pg in pypdf.PdfReader(str(path)).pages]
        else:
            return f'<unsupported {kind}>'
        return f'[text extracted from {kind}]\n'+'\n'.join(parts)
    except ImportError as e:
        return f'<{kind} present; text extraction unavailable: {e.name} not installed>'
    except Exception as e:
        return f'<{kind} present; could not be read: {type(e).__name__}>'


def check_artifacts(cwd, expected):
    """Contract check: expected artifacts exist and the folder validates against the shared schemas."""
    import importlib.util
    spec=importlib.util.spec_from_file_location('validate_artifacts',ROOT/'shared/scripts/validate_artifacts.py')
    v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    present={p.name for p in Path(cwd).rglob('*.json')}
    missing=sorted(set(expected)-present)
    checked,errors=v.validate_folder(cwd) if present&ARTIFACTS else ([],[])
    return {'expected':sorted(expected),'missing':missing,'checked':checked,'errors':errors,
            'valid':not missing and not errors}

def answer_for_judging(run, task, max_chars=20_000):
    """The judged answer: the final reply, plus produced artifacts for workspace tasks."""
    text=run['result']
    if task.get('mode')=='workspace':
        files=run.get('workspace',{})
        shown=[f'--- {name} ---\n{files[name]}' for name in sorted(files) if name.endswith(('.json','.md','.csv','.txt',*OFFICE)) and name not in run.get('fixture_files',[])]
        text+='\n\nFiles produced:\n'+('\n'.join(shown) if shown else '(none)')
        check=run.get('artifact_check')
        if check:text+=f'\n\nAutomatic artifact check: valid={check["valid"]}; missing={check["missing"]}; errors={check["errors"][:10]}'
    return text[:max_chars]

def run_jobs(jobs, fn, workers=1):
    """Run fn(job) for every job, up to `workers` at a time. Each job writes its own result file,
    so order does not matter; the first exception is re-raised after running jobs finish."""
    jobs=list(jobs)
    if workers<=1:
        for job in jobs:fn(job)
        return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(fn,job) for job in jobs]
        for f in futures:f.result()


def prompt_suffix(task):
    """The instruction run.py appends to every task prompt. The judge sees the same text, so it can tell real instructions from invented ones."""
    if task.get('mode')=='workspace':
        return '\n\nWork in the current folder and save any files you produce there. When finished, reply with a short summary.'
    return '\n\nReturn the requested answer directly. Do not create or edit files.'
