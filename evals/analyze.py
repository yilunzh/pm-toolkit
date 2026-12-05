"""Summarize all expected answer pairs, preserving blocked and missing judgments."""
import argparse
import sys
from collections import Counter
import json
from pathlib import Path
from common import combine_orders, sha, verify_frozen, files_digest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared/scripts'))
import writing_check  # noqa: E402


def summarize(experiment_manifest, records):
    result={}
    pairs=[(task,cond,rep) for task,cond,rep in experiment_manifest['jobs'] if cond!='baseline']
    expected={(task,cond,rep,order) for task,cond,rep in pairs for order in ['AB','BA']}
    if set(records)-expected:raise ValueError('Unexpected judgment keys')
    for task,cond,rep in pairs:
        counts=result.setdefault(cond,Counter())
        counts['expected_pairs']+=1
        js=[records.get((task,cond,rep,o)) for o in ['AB','BA']]
        if any(j is None for j in js):counts['missing_pairs']+=1;continue
        if any(j['status']!='graded' for j in js):counts['blocked_or_invalid_pairs']+=1;continue
        counts['complete_pairs']+=1;counts[combine_orders(js)]+=1
        for side in ['candidate','baseline']:
            if any(j[side]['critical_fail'] for j in js):counts[side+'_critical_pairs']+=1
            if any(j[side]['unsupported_claims'] for j in js):counts[side+'_unsupported_pairs']+=1
    return result


def workspace_summary(experiment):
    """Deterministic checks from workspace runs: artifact contract validity and scorer metrics, per condition."""
    out={}
    for f in sorted((Path(experiment)/'runs').glob('*.json')):
        r=json.loads(f.read_text())
        if 'artifact_check' not in r and 'score' not in r:continue
        s=out.setdefault(r['condition'],{'runs':0,'artifacts_valid':0,'scores':{}})
        s['runs']+=1
        if r.get('artifact_check',{}).get('valid'):s['artifacts_valid']+=1
        if isinstance(r.get('seconds'),(int,float)):s['scores'].setdefault('minutes',[]).append(r['seconds']/60)
        for k,v in (r.get('score') or {}).items():
            if isinstance(v,(int,float)) and not isinstance(v,bool) and k!='returncode':s['scores'].setdefault(k,[]).append(v)
    for s in out.values():
        s['scores']={k:{'mean':round(sum(v)/len(v),4),'n':len(v)} for k,v in s['scores'].items()}
    return out


def refusal_summary(experiment):
    """Runs where Claude Code refused a tool call, per condition: refused calls by tool, runs still counted because
    only shell commands were refused and the deliverable exists, and runs the refusals invalidated, with the reasons."""
    out={}
    for f in sorted((Path(experiment)/'runs').glob('*.json')):
        r=json.loads(f.read_text());denials=r.get('permission_denials') or []
        if not denials:continue
        s=out.setdefault(r['condition'],{'runs_with_refusals':0,'counted_despite_refusals':0,'invalidated':0,'refused_tools':Counter()})
        s['runs_with_refusals']+=1
        if r.get('valid'):s['counted_despite_refusals']+=1
        else:s['invalidated']+=1;s.setdefault('invalid_reasons',Counter()).update(r.get('invalid_reasons',[]))
        s['refused_tools'].update(str(d.get('tool_name') if isinstance(d,dict) else None) for d in denials)
    for s in out.values():
        s['refused_tools']=dict(s['refused_tools'].most_common())
        if 'invalid_reasons' in s:s['invalid_reasons']=dict(s['invalid_reasons'].most_common())
    return out


def writing_summary(experiment):
    """The house writing check (shared/scripts/writing_check.py) on every answer, per condition: how many pass (budgets
    included), how many have no AI tells (the check the hook applies to replies), mean words, and which rules fail. Deterministic; the model judge separately scores quality."""
    out={}
    for f in sorted((Path(experiment)/'runs').glob('*.json')):
        r=json.loads(f.read_text());text=(r.get('terminal') or {}).get('result')
        if not isinstance(text,str) or not text.strip():continue
        c=writing_check.check_text(text);s=out.setdefault(r['condition'],{'answers':0,'pass':0,'no_tells':0,'words':[],'rules':Counter()})
        s['answers']+=1;s['pass']+=c['pass'];s['no_tells']+=not writing_check.tells(text);s['reply_pass']=s.get('reply_pass',0)+(not writing_check.check_reply(text,500));s['words'].append(c['words']);s['rules'].update(p['rule'] for p in c['problems'])
    for s in out.values():
        s['mean_words']=round(sum(s.pop('words'))/s['answers'],1);s['rules']=dict(s['rules'].most_common())
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--batch',type=Path,required=True);args=p.parse_args()
    batch=args.batch.resolve();exp=batch.parent.parent;em=verify_frozen(exp)
    m=json.loads((batch/'manifest.json').read_text())
    assert m['experiment_manifest_sha256']==sha((exp/'manifest.json').read_bytes()),'Manifest changed'
    assert files_digest(batch/'harness')==m['harness_hashes'],'Judging implementation snapshot changed'
    for name,digest in m['runs'].items():assert sha((exp/'runs'/name).read_bytes())==digest,'Run changed after judging'
    records={}
    for f in batch.glob('*.json'):
        if f.name=='manifest.json':continue
        j=json.loads(f.read_text());key=(j['task'],j['condition'],j['rep'],j['order'])
        if key in records:raise ValueError('Duplicate judgment')
        records[key]=j
    run_conditions={cond for _,cond,_ in em['jobs']}
    unrun=[k for k in records if k[1] not in run_conditions]
    for k in unrun:records.pop(k)
    counts=summarize(em,records)
    print(json.dumps({'task_prompts':len(json.loads((exp/'tasks.json').read_text())),
      'analysis_sha256':sha(Path(__file__).read_bytes()),'common_sha256':sha(Path(__file__).with_name('common.py').read_bytes()),
      'pair_counts_by_condition':counts,'workspace_checks':workspace_summary(exp),'refusals':refusal_summary(exp),'writing_checks':writing_summary(exp),
      'judgments_for_conditions_not_run':len(unrun),
      'interpretation':'Each pair combines two presentation orders. Disagreement is order_sensitive, not an extra win. Repeats and reused baselines are correlated. Missing and invalid executions remain in denominators. A workspace run whose only refusals were shell commands still counts when it delivered its files; refusals lists those runs. Confirm skill execution from traces; forced requests alone do not establish invocation. Model grades require human calibration; no significance or promotion claim.'},indent=2))

if __name__=='__main__':main()
