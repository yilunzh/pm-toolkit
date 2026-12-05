"""Create a fresh frozen experiment and run paired tasks through Claude Code.

Answer tasks run with read-only tools. Workspace tasks run in a scratch folder seeded from a frozen fixture,
may write files, and are checked against the shared artifact schemas and an optional scorer.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import uuid
from common import (ROOT, ANSWER_TOOLS, WORKSPACE_TOOLS, files_digest, sha, write, invoke, verify_frozen, prompt_suffix,
                    load_tasks, snapshot_workspace, check_artifacts, run_jobs, workspace_validity)


def freeze_inputs(folder, tasks):
    """Copy fixtures and scorers into the experiment so later reruns and judging see identical inputs."""
    for t in tasks:
        if t.get('fixture'):
            src=Path(t['fixture'])
            dest=folder/'fixtures'/t['id']
            if src.is_dir():shutil.copytree(src,dest)
            else:dest.mkdir(parents=True);shutil.copy(src,dest/src.name)
            t['fixture']=f'fixtures/{t["id"]}'
        if t.get('scorer'):
            dest=folder/'scorers'/f'{t["id"]}.py';dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy(t['scorer'],dest);t['scorer']=f'scorers/{t["id"]}.py'
            # The answer key goes to the scorer only; the run's working folder never contains it.
            if t.get('scorer_key'):(folder/'scorers'/f'{t["id"]}.key.json').write_text(json.dumps(t['scorer_key'],indent=2))


def run_scorer(folder, task, cwd):
    cmd=[sys.executable,str(folder/task['scorer']),'--workspace',str(cwd)]
    if task.get('fixture'):cmd+=['--fixture',str(folder/task['fixture'])]
    key=folder/'scorers'/f'{task["id"]}.key.json'
    if task.get('scorer_key') and key.exists():cmd+=['--key',str(key)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=600)
    try:return {'returncode':p.returncode,**json.loads(p.stdout)}
    except ValueError:return {'returncode':p.returncode,'error':'scorer did not print JSON','stderr':p.stderr[-2000:]}


HUMANIZER=ROOT/'vendor'/'humanizer'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',required=True,help='Explicit Claude model; actual observed identity is also recorded')
    p.add_argument('--tasks',type=Path,nargs='+',default=[Path(__file__).with_name('tasks')],help='Task files or folders of task files')
    p.add_argument('--only-skill',action='append',help='Keep tasks for this skill (and non-trigger tasks near it); repeatable')
    p.add_argument('--plan',type=Path,help='Keep only the tasks a select_tasks.py --out plan lists')
    p.add_argument('--output-root',type=Path,required=True,help='Private output directory outside this repository')
    p.add_argument('--plugin',type=Path,default=ROOT/'dist/pm-toolkit')
    p.add_argument('--baseline-plugin',type=Path,help='Optional prior-version plugin; otherwise baseline has no plugin')
    p.add_argument('--extra-plugin',type=Path,action='append',default=[],help='Also install in every condition, e.g. vendor/frontend-design')
    p.add_argument('--no-humanizer',action='store_true',help='Leave out vendor/humanizer, which every condition installs by default because the writing hook asks for it')
    p.add_argument('--reps',type=int,default=2)
    p.add_argument('--seed',type=int,default=1)
    p.add_argument('--jobs',type=int,default=4,help='Calls to run at once (1 = sequential)')
    p.add_argument('--conditions',default='baseline,plugin,forced',help='Comma list of conditions to run (baseline, plugin, forced)')
    args=p.parse_args()
    if args.reps<1:p.error('--reps must be positive')
    if args.jobs<1:p.error('--jobs must be positive')
    outroot=args.output_root.expanduser().resolve()
    if outroot==ROOT or ROOT in outroot.parents:p.error('Store experiment outputs outside the reusable repository')
    try:tasks=load_tasks(args.tasks)
    except ValueError as e:p.error(str(e))
    if args.only_skill:
        keep=set(args.only_skill)
        tasks=[t for t in tasks if t.get('skill') in keep or keep&set(t.get('near',[]))]
        if not tasks:p.error('No tasks for the selected skill(s)')
    if args.plan:
        wanted=json.loads(args.plan.read_text()).get('tasks',[])
        missing=sorted(set(wanted)-{t['id'] for t in tasks})
        if missing:p.error('Plan names tasks not loaded: '+', '.join(missing))
        tasks=[t for t in tasks if t['id'] in set(wanted)]
        if not tasks:p.error('The plan selects no tasks')
    cli=subprocess.check_output(['claude','--version'],text=True).strip()
    folder=outroot/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:12])
    folder.mkdir(parents=True,exist_ok=False)
    shutil.copytree(args.plugin,folder/'plugin')
    frozen={'plugin':files_digest(folder/'plugin')}
    if args.baseline_plugin:
        shutil.copytree(args.baseline_plugin,folder/'baseline-plugin');frozen['baseline-plugin']=files_digest(folder/'baseline-plugin')
    extras=[]
    wanted=list(args.extra_plugin)
    if not args.no_humanizer and HUMANIZER.exists() and HUMANIZER.resolve() not in {e.resolve() for e in wanted}:wanted.append(HUMANIZER)
    for i,extra in enumerate(wanted):
        dest=folder/'extra-plugins'/f'{i}-{extra.resolve().name}';shutil.copytree(extra,dest);extras.append(dest)
    if extras:frozen['extra-plugins']=files_digest(folder/'extra-plugins')
    freeze_inputs(folder,tasks)
    for extra in ['fixtures','scorers']:
        if (folder/extra).exists():frozen[extra]=files_digest(folder/extra)
    write(folder/'tasks.json',tasks);frozen['tasks.json']=sha((folder/'tasks.json').read_bytes())
    shutil.copytree(Path(__file__).parent,folder/'harness',ignore=shutil.ignore_patterns('__pycache__','*.pyc','tasks','routing.json'))
    shutil.copytree(ROOT/'shared',folder/'harness-shared',ignore=shutil.ignore_patterns('__pycache__','*.pyc','tests'))
    frozen['harness']=files_digest(folder/'harness');frozen['harness-shared']=files_digest(folder/'harness-shared')
    conditions=[c for c in args.conditions.split(',') if c in ('baseline','plugin','forced')]
    if not conditions:p.error('--conditions must name baseline, plugin or forced')
    jobs=[(t,c,n) for t in tasks for c in conditions for n in range(args.reps) if c!='forced' or t.get('skill')]
    random.Random(args.seed).shuffle(jobs)
    write(folder/'manifest.json',{'schema':2,'created':datetime.now(timezone.utc).isoformat(),'requested_model':args.model,'cli_version':cli,'reps':args.reps,'seed':args.seed,'frozen':frozen,'harness_hashes':frozen['harness'],'jobs':[(t['id'],c,n) for t,c,n in jobs],
      'scope':'Answer tasks: read-only tools. Workspace tasks: scratch folder with write and shell tools, seeded from frozen fixtures. Not native production or protected-holdout evidence. Managed host policies may still apply.'})
    print(folder,flush=True)
    def one(job):
        task,condition,rep=job
        verify_frozen(folder)
        selected=(folder/'baseline-plugin' if args.baseline_plugin else None) if condition=='baseline' else folder/'plugin'
        selected=[x for x in [selected,*extras] if x]
        workspace=task['mode']=='workspace'
        prompt=task['prompt']+prompt_suffix(task)
        if condition=='forced':prompt='/pm-toolkit:'+task['skill']+' '+prompt
        with tempfile.TemporaryDirectory(prefix='pm-toolkit-case-') as cwd:
            if task.get('fixture'):shutil.copytree(folder/task['fixture'],cwd,dirs_exist_ok=True)
            seeded=files_digest(cwd)
            result=invoke(prompt,args.model,cwd,selected,tools=WORKSPACE_TOOLS if workspace else ANSWER_TOOLS,timeout=int(task.get('timeout_seconds',900)))
            if workspace:
                after=files_digest(cwd)
                result['fixture_files']=sorted(rel for rel,h in seeded.items() if after.get(rel)==h)
                produced=sorted(rel for rel,h in after.items() if seeded.get(rel)!=h)
                result['workspace']=snapshot_workspace(cwd)
                if task['expect_artifacts']:result['artifact_check']=check_artifacts(cwd,task['expect_artifacts'])
                if task.get('scorer'):result['score']=run_scorer(folder,task,cwd)
                # Failed shell commands are normal while working; a refused shell command is tolerated once the deliverable exists.
                result.update(workspace_validity(result,produced,result.get('artifact_check'),result.get('score'),task.get('required_scores',())))
        calls=[c for c in result['calls'] if c.get('name')=='Skill']
        expected='pm-toolkit:'+str(task.get('skill'))
        result.update(task=task['id'],condition=condition,rep=rep,prompt_sha256=sha(prompt.encode()),
          invocation_requested=condition=='forced',skill_calls=calls,
          expected_skill_call_observed=any(isinstance(c.get('input'),dict) and c['input'].get('skill')==expected for c in calls),
          invocation_note='A slash-command request alone is not verified execution. Inspect raw events/read results; absence of a Skill event can be inconclusive for direct commands.')
        write(folder/'runs'/f'{task["id"]}__{condition}__{rep}.json',result)
        print(task['id'],condition,rep,'valid' if result['valid'] else 'blocked/invalid',flush=True)
    run_jobs(jobs,one,args.jobs)
    print('Use judge.py --experiment',folder,'--model <judge-model>',flush=True)

if __name__=='__main__':main()
