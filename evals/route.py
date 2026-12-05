"""Routing tests: does each prompt invoke the expected skill (or none), with look-alike skills installed?

Deterministic scoring from Skill tool calls in the trace; no judge model. Cases whose expected or listed
look-alike skills are not in the installed plugins are skipped and reported, so future cases can be written
before the skill exists.

  python3 evals/route.py --model MODEL --output-root /private/path [--extra-plugin vendor/humanizer] [--reps 1]
  python3 evals/route.py --summarize /private/path/RUN_ID
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import uuid
from common import ROOT, ANSWER_TOOLS, files_digest, sha, write, invoke, verify_frozen, run_jobs


BAR={'accuracy':0.9}


def load_cases(path):
    cases=json.loads(Path(path).read_text())
    seen=set()
    for c in cases:
        for key in ['id','prompt']:
            if not isinstance(c.get(key),str) or not c[key].strip():raise ValueError(f'routing case missing {key}: {c}')
        if c['id'] in seen:raise ValueError(f'duplicate routing case {c["id"]}')
        seen.add(c['id'])
        if c.get('expected') is not None and ':' not in c['expected']:raise ValueError(f'{c["id"]}: expected must be plugin:skill or null')
        if not isinstance(c.get('lookalikes',[]),list):raise ValueError(f'{c["id"]}: lookalikes must be a list')
        if not isinstance(c.get('acceptable',[]),list):raise ValueError(f'{c["id"]}: acceptable must be a list')
    return cases


def installed_skills(plugins):
    found=set()
    for plugin in plugins:
        name=json.loads((Path(plugin)/'.claude-plugin/plugin.json').read_text())['name']
        found|={f'{name}:{p.parent.name}' for p in Path(plugin).glob('skills/*/SKILL.md')}
    return found


def score(case, calls):
    invoked=[c['input'].get('skill') for c in calls if c.get('name')=='Skill' and isinstance(c.get('input'),dict)]
    expected=case.get('expected')
    if expected is None:
        outcome='correct' if not invoked else 'false_trigger'
    elif not invoked:
        outcome='missed'
    elif invoked[0]==expected or invoked[0] in case.get('acceptable',[]):
        outcome='correct'
    else:
        outcome='wrong_skill'
    return {'invoked':invoked,'outcome':outcome}


def routing_valid(result):
    """A routing decision is readable whenever the session ran to completion. Tool errors or denials after
    the choice (for example, a disabled tool the loaded skill asked for) do not change which skill was chosen. With
    --stop-at-skill a run ends at its first Skill call, so it has no result event and no cost figure."""
    t=result.get('terminal') or {}
    if result.get('stopped_at_skill'):
        return not result.get('unparsed_lines')  # stopped at the first Skill call: the choice is made
    return result.get('returncode')==0 and bool(t) and not t.get('is_error') and not result.get('unparsed_lines')


def summarize(folder):
    folder=Path(folder);verify_frozen(folder)
    m=json.loads((folder/'manifest.json').read_text())
    totals=Counter();confusion=Counter();by_case={};by_skill={}
    for f in sorted((folder/'runs').glob('*.json')):
        r=json.loads(f.read_text())
        if not r.get('routing_valid',r['valid']):totals['invalid']+=1;continue
        totals[r['routing']['outcome']]+=1
        by_case.setdefault(r['case'],[]).append(r['routing']['outcome'])
        by_skill.setdefault(r['expected'] or '(none)',Counter())[r['routing']['outcome']]+=1
        first=(r['routing']['invoked'] or ['(none)'])[0]
        if r['routing']['outcome']!='correct':confusion[f'{r["expected"] or "(none)"} -> {first}']+=1
    scored=sum(v for k,v in totals.items() if k!='invalid')
    skills={}
    for skill,c in sorted(by_skill.items()):
        n=sum(c.values())
        skills[skill]={'runs':n,'accuracy':round(c['correct']/n,4) if n else None,**dict(c)}
        if skill.startswith('pm-toolkit:'):
            skills[skill]['meets_bar']=n>0 and c['correct']/n>=BAR['accuracy'] and c['wrong_skill']==0
    false_triggers=by_skill.get('(none)',Counter())['false_trigger']
    return {'cases_run':len(m['cases']),'cases_skipped':m['skipped'],'outcomes':dict(totals),
            'accuracy':round(totals['correct']/scored,4) if scored else None,
            'errors':dict(confusion.most_common()),
            'by_expected_skill':skills,'false_triggers':false_triggers,
            'bar':f"pm-toolkit skills: accuracy >= {BAR['accuracy']:.0%}, no wrong-skill picks; no false triggers on non-trigger cases",
            'unstable_cases':sorted(c for c,o in by_case.items() if len(set(o))>1),
            'interpretation':'Skill calls are read from traces. A missing Skill event can also mean the model answered without loading a skill. Invalid runs are excluded from accuracy and listed separately.'}


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--model')
    p.add_argument('--cases',type=Path,default=Path(__file__).with_name('routing.json'))
    p.add_argument('--output-root',type=Path)
    p.add_argument('--plugin',type=Path,default=ROOT/'dist/pm-toolkit')
    p.add_argument('--extra-plugin',type=Path,action='append',default=[],help='Also install look-alikes, e.g. vendor/humanizer')
    p.add_argument('--reps',type=int,default=1)
    p.add_argument('--seed',type=int,default=1)
    p.add_argument('--jobs',type=int,default=4,help='Calls to run at once (1 = sequential)')
    p.add_argument('--prompt-suffix',default='',help='Appended to every case prompt. Default: none, because "Answer briefly." was shown to suppress skill loading')
    p.add_argument('--stop-at-skill',action='store_true',help='End each run at its first Skill call; the routing choice is made by then. Saves the cost of doing the task')
    p.add_argument('--summarize',type=Path)
    args=p.parse_args()
    if args.summarize:
        print(json.dumps(summarize(args.summarize),indent=2));return
    if not args.model or not args.output_root:p.error('--model and --output-root are required to run')
    outroot=args.output_root.expanduser().resolve()
    if outroot==ROOT or ROOT in outroot.parents:p.error('Store outputs outside the reusable repository')
    cases=load_cases(args.cases)
    plugins=[args.plugin,*args.extra_plugin]
    available=installed_skills(plugins)
    runnable=[c for c in cases if all(s in available for s in [c.get('expected'),*c.get('lookalikes',[])] if s)]
    skipped=sorted(c['id'] for c in cases if c not in runnable)
    if not runnable:p.error('No runnable routing cases for the installed skills')
    folder=outroot/('routing-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    frozen={}
    for i,plugin in enumerate(plugins):
        dest=folder/f'plugin-{i}';shutil.copytree(plugin,dest);frozen[dest.name]=files_digest(dest)
    write(folder/'manifest.json',{'schema':1,'created':datetime.now(timezone.utc).isoformat(),'requested_model':args.model,
        'cli_version':subprocess.check_output(['claude','--version'],text=True).strip(),'cases':[c['id'] for c in runnable],
        'skipped':skipped,'reps':args.reps,'stop_at_skill':args.stop_at_skill,'prompt_suffix':args.prompt_suffix,'frozen':frozen,'cases_sha256':sha(args.cases.read_bytes())})
    jobs=[(c,n) for c in runnable for n in range(args.reps)]
    random.Random(args.seed).shuffle(jobs)
    def one(job):
        case,rep=job
        verify_frozen(folder)
        with tempfile.TemporaryDirectory(prefix='pm-toolkit-route-') as cwd:
            result=invoke(case['prompt']+args.prompt_suffix,args.model,cwd,[folder/f'plugin-{i}' for i in range(len(plugins))],tools=ANSWER_TOOLS,stop_at_skill=args.stop_at_skill)
        result.update(case=case['id'],rep=rep,expected=case.get('expected'),routing=score(case,result['calls']))
        result['routing_valid']=routing_valid(result)
        write(folder/'runs'/f'{case["id"]}__{rep}.json',result)
        print(case['id'],rep,result['routing']['outcome'] if result['routing_valid'] else 'invalid',flush=True)
    run_jobs(jobs,one,args.jobs)
    print(json.dumps(summarize(folder),indent=2))


if __name__=='__main__':main()
