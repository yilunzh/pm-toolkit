"""Keep a run log for a client engagement or workspace: one line per skill run, plus the owner's review.

  python3 <skill>/shared/scripts/log_run.py record --engagement <client repo> --task-class "booking audit"
          --outcome success|partial|failed|blocked [--host NAME] [--model ID] [--artifact PATH ...] [--note TEXT]
  python3 <skill>/shared/scripts/log_run.py review --engagement <client repo> --run EVENT_ID
          [--rating ship|small-edits|redo] [--correction "what the owner changed, quoted"]
  python3 <skill>/shared/scripts/log_run.py summary --engagement <client repo>

`record` appends a run to notes/runs.jsonl and prints its event_id. The skill, version, SKILL.md hash
and host come from the same stamp as the artifacts (stamp.py). `review` appends the owner's rating of
that run (ship as is, small edits, redo) and any correction. `summary` reports runs, ratings and
corrections by skill, host, version and task class, and the share of stamped skill-days with a run record.

The log is append-only: never edit or delete a line; add a review instead. It is a production
observation record for reviewing how the skills perform. Outside a client repository there
is no log; `record` exits with code 2 and writes nothing. Standard library only.
"""
import argparse
import collections
import datetime
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stamp import make_stamp  # noqa: E402

LOG = Path('notes/runs.jsonl')
OUTCOMES = ('success', 'partial', 'failed', 'blocked')
RATINGS = ('ship', 'small-edits', 'redo')


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def engagement_root(path):
    root = Path(path)
    if not (root / 'workspace/record.json').is_file():
        raise ValueError(f'{root}: no workspace/record.json; run logs live in client repositories')
    return root


def read_log(root):
    path = root / LOG
    entries, problems = [], []
    if path.is_file():
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                problems.append(f'{LOG}:{n}: not JSON')
    return entries, problems


def append(root, entry):
    path = root / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as f:
        f.write(json.dumps(entry, sort_keys=True) + '\n')
    return entry


def record(root, task_class, outcome, skill_dir, host=None, model=None, artifacts=(), note=None, when=None):
    if outcome not in OUTCOMES:
        raise ValueError(f'outcome must be one of {OUTCOMES}')
    if not task_class or not task_class.strip():
        raise ValueError('task class is required, e.g. "booking audit"')
    stamp = make_stamp(skill_dir, host=host)
    at = when or now()
    entry = {'kind': 'run', 'event_id': f'run-{at[:10]}-{stamp["skill"]}-{secrets.token_hex(3)}',
             'observed_at': at, 'skill': stamp['skill'], 'plugin_version': stamp['plugin_version'],
             'skill_sha256': stamp['skill_sha256'], 'host': stamp['host'], 'model': model or 'unknown',
             'task_class': task_class.strip(), 'outcome': outcome, 'artifacts': list(artifacts)}
    if note:
        entry['note'] = note
    return append(root, entry)


def review(root, run_id, rating=None, correction=None, when=None):
    if rating is None and not correction:
        raise ValueError('give a --rating, a --correction or both')
    if rating is not None and rating not in RATINGS:
        raise ValueError(f'rating must be one of {RATINGS}')
    entries, _ = read_log(root)
    if not any(e.get('kind') == 'run' and e.get('event_id') == run_id for e in entries):
        raise ValueError(f'no run {run_id} in {LOG}')
    entry = {'kind': 'review', 'event_id': f'review-{secrets.token_hex(4)}', 'run': run_id, 'observed_at': when or now()}
    if rating:
        entry['rating'] = rating
    if correction:
        entry['correction'] = correction
    return append(root, entry)


def stamped_artifacts(root):
    """(skill, produced_at) for every stamp in the engagement's JSON artifacts and record."""
    found = set()
    for path in root.rglob('*.json'):
        if any(part.startswith('.') for part in path.relative_to(root).parts):
            continue
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        stamps = [data.get('stamp')] if isinstance(data, dict) else []
        if isinstance(data, dict) and isinstance(data.get('stamps'), list):
            stamps += data['stamps']
        for s in stamps:
            if isinstance(s, dict) and s.get('skill') and s.get('produced_at'):
                found.add((s['skill'], str(s['produced_at'])[:10]))
    return found


def summary(root):
    entries, problems = read_log(root)
    runs = {e['event_id']: e for e in entries if e.get('kind') == 'run' and e.get('event_id')}
    reviews = collections.defaultdict(list)
    for e in entries:
        if e.get('kind') == 'review' and e.get('run') in runs:
            reviews[e['run']].append(e)
        elif e.get('kind') == 'review':
            problems.append(f'review {e.get("event_id")} names unknown run {e.get("run")}')

    def group(key):
        out = {}
        for run_id, r in runs.items():
            g = out.setdefault(r.get(key, 'unknown'), collections.Counter())
            g['runs'] += 1
            g[f'outcome_{r.get("outcome")}'] += 1
            rs = reviews.get(run_id, [])
            ratings = [x['rating'] for x in rs if x.get('rating')]
            if ratings:
                g['reviewed'] += 1
                g[f'rating_{ratings[-1]}'] += 1
            g['corrections'] += sum(1 for x in rs if x.get('correction'))
        return {k: dict(v) for k, v in sorted(out.items())}

    logged = {(r.get('skill'), str(r.get('observed_at', ''))[:10]) for r in runs.values()}
    stamped = stamped_artifacts(root)
    unlogged = sorted(f'{s} {d}' for s, d in stamped - logged)
    coverage = round(1 - len(unlogged) / len(stamped), 3) if stamped else None
    return {'runs': len(runs), 'reviewed': sum(1 for r in runs if any(x.get('rating') for x in reviews.get(r, []))),
            'by_skill': group('skill'), 'by_host': group('host'), 'by_version': group('plugin_version'),
            'by_task_class': group('task_class'), 'stamped_skill_days': len(stamped),
            'run_record_coverage': coverage, 'stamped_without_run_record': unlogged, 'problems': problems}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('record')
    r.add_argument('--engagement', required=True)
    r.add_argument('--task-class', required=True)
    r.add_argument('--outcome', required=True, choices=OUTCOMES)
    r.add_argument('--skill-dir', default=str(Path(__file__).resolve().parents[2]))
    r.add_argument('--host')
    r.add_argument('--model')
    r.add_argument('--artifact', action='append', default=[])
    r.add_argument('--note')
    v = sub.add_parser('review')
    v.add_argument('--engagement', required=True)
    v.add_argument('--run', required=True)
    v.add_argument('--rating', choices=RATINGS)
    v.add_argument('--correction')
    s = sub.add_parser('summary')
    s.add_argument('--engagement', required=True)
    a = p.parse_args(argv)
    try:
        root = engagement_root(a.engagement)
        if a.cmd == 'record':
            out = record(root, a.task_class, a.outcome, a.skill_dir, a.host, a.model, a.artifact, a.note)
        elif a.cmd == 'review':
            out = review(root, a.run, a.rating, a.correction)
        else:
            out = summary(root)
    except ValueError as e:
        print(json.dumps({'error': str(e)}), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2 if a.cmd == 'summary' else None))
    return 0


if __name__ == '__main__':
    sys.exit(main())
