"""Log what a skill run taught us, or that it taught nothing new. Called at the end of a substantial skill run.

  python3 lessons.py log '{"skill": "digital-audit", "key": "price-before-card", "kind": "correction",
                           "scope": "client", "insight": "...", "evidence": "the owner said: ...",
                           "source": "owner-correction", "confidence": 8}'
  python3 lessons.py none --skill digital-audit --reason "routine audit; no corrections or failures"
  python3 lessons.py list [--inbox PATH]          # inbox lessons, latest entry per key
  Add --project <working directory> when running from anywhere else, such as the skill's own folder.

Fields: key (kebab-case; a later entry with the same key replaces the earlier one), skill, kind (correction,
failure, pattern or tool), scope (client or general), insight (one sentence), evidence (the owner's words quoted, or a
file path), source (owner-correction or observed), confidence (1 to 10).

Where a lesson goes:
  - In a client repository (a folder above the working directory holds workspace/record.json): appended to its
    notes/lessons.md, general ones included. Nothing leaves the repository; the weekly review anonymizes general
    lessons and turns them into cards only if learning_consent allows.
  - Anywhere else: appended to notes/lessons-inbox.jsonl in the pm-toolkit-ops checkout (PM_TOOLKIT_OPS, or an
    pm-toolkit-ops folder beside or above the working directory). Without one, the lesson is kept in the hook state
    folder and the command says to ask the owner to attach pm-toolkit-ops; a container's state is lost when it ends.

Every call also goes to lessons.jsonl in the hook state folder, so the weekly review can count runs reviewed.
Standard library only.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import date
from pathlib import Path

KINDS = {'correction', 'failure', 'pattern', 'tool'}
SCOPES = {'client', 'general'}
SOURCES = {'owner-correction', 'observed'}
KEY = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def state_dir():
    root = os.environ.get('PM_TOOLKIT_WRITING_STATE') or os.environ.get('CLAUDE_PLUGIN_DATA')
    path = Path(root) if root else Path.home() / '.cache' / 'pm-toolkit-writing'
    path.mkdir(parents=True, exist_ok=True)
    return path


def validate(lesson):
    problems = []
    if not isinstance(lesson, dict):
        return ['the lesson must be a JSON object']
    for field in ('key', 'skill', 'kind', 'scope', 'insight', 'evidence', 'source'):
        if not isinstance(lesson.get(field), str) or not lesson[field].strip():
            problems.append(f'{field} is required')
    if isinstance(lesson.get('key'), str) and not KEY.match(lesson['key']):
        problems.append('key must be kebab-case')
    for field, allowed in (('kind', KINDS), ('scope', SCOPES), ('source', SOURCES)):
        if lesson.get(field) is not None and lesson.get(field) not in allowed:
            problems.append(f'{field} must be one of {sorted(allowed)}')
    c = lesson.get('confidence')
    if not isinstance(c, int) or not 1 <= c <= 10:
        problems.append('confidence must be a whole number from 1 to 10')
    if isinstance(lesson.get('insight'), str) and len(lesson['insight']) > 400:
        problems.append('insight must be one sentence (400 characters at most)')
    return problems


def client_repo(cwd):
    for folder in [Path(cwd), *Path(cwd).parents]:
        if (folder / 'workspace/record.json').is_file():
            return folder
    return None


def ops_checkout(cwd):
    env = os.environ.get('PM_TOOLKIT_OPS')
    candidates = [Path(env)] if env else []
    for folder in [Path(cwd), *Path(cwd).parents]:
        candidates += [folder / 'pm-toolkit-ops', folder]
    for c in candidates:
        if (c / 'ROUTINE.md').is_file() and (c / 'notes').is_dir():
            return c
    return None


def append_jsonl(path, entry):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')


def log(lesson, cwd):
    """Store one lesson; return (where it went, a message for Claude)."""
    entry = {**lesson, 'date': date.today().isoformat(), 'time': time.time()}
    append_jsonl(state_dir() / 'lessons.jsonl', {'event': 'log', **entry})
    repo = client_repo(cwd)
    if repo:
        path = repo / 'notes/lessons.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        line = (f'- {entry["date"]} · {lesson["skill"]} · {lesson["scope"]} · {lesson["key"]}: {lesson["insight"]} '
                f'Evidence: {lesson["evidence"]} (source: {lesson["source"]}, confidence {lesson["confidence"]}/10)\n')
        existing = path.read_text(encoding='utf-8') if path.exists() else '# Client-specific lessons\n\n'
        path.write_text(existing.rstrip('\n') + '\n' + line, encoding='utf-8')
        return 'client', f'Logged to {path}. It stays in this repository; the weekly review decides on any card.'
    ops = ops_checkout(cwd)
    if ops:
        path = ops / 'notes/lessons-inbox.jsonl'
        append_jsonl(path, entry)
        return 'inbox', f'Logged to {path}. Commit it with the session\'s other pm-toolkit-ops changes.'
    append_jsonl(state_dir() / 'lessons-pending.jsonl', entry)
    return 'pending', ('pm-toolkit-ops is not attached to this session, so the lesson is kept only in this machine\'s hook '
                       'state and is lost when a cloud container ends. Ask the owner to attach pm-toolkit-ops (they '
                       'confirm it in this session), then log it again.')


def none(skill, reason):
    append_jsonl(state_dir() / 'lessons.jsonl', {'event': 'none', 'skill': skill, 'reason': reason,
                                                  'date': date.today().isoformat(), 'time': time.time()})


def latest(path):
    """Inbox lessons, the latest entry per key."""
    out = {}
    try:
        for line in Path(path).read_text(encoding='utf-8').splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict) and e.get('key'):
                out[e['key']] = e
    except OSError:
        pass
    return list(out.values())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    a_log = sub.add_parser('log')
    a_log.add_argument('lesson', help='The lesson as JSON')
    a_log.add_argument('--project', type=Path, help='The working directory the lesson came from (default: here)')
    a_none = sub.add_parser('none')
    a_none.add_argument('--skill', required=True)
    a_none.add_argument('--reason', required=True)
    a_list = sub.add_parser('list')
    a_list.add_argument('--inbox', type=Path)
    for sp in (a_none, a_list):
        sp.add_argument('--project', type=Path, help='The working directory (default: here)')
    a = p.parse_args(argv)
    if a.cmd == 'log':
        try:
            lesson = json.loads(a.lesson)
        except ValueError as exc:
            sys.exit(f'Not valid JSON: {exc}')
        problems = validate(lesson)
        if problems:
            sys.exit('Lesson not logged: ' + '; '.join(problems))
        project = a.project or Path.cwd()
        home = next((d for d in Path(__file__).resolve().parents
                     if (d / 'SKILL.md').is_file() or (d / '.claude-plugin').is_dir()), None)
        if not a.project and home and (project.resolve() == home or home in project.resolve().parents):
            sys.exit('Lesson not logged: this is the skill\'s own folder, not the work. Run it again with '
                     '--project <the working directory>.')
        _, message = log(lesson, project)
        print(message)
    elif a.cmd == 'none':
        if not a.reason.strip():
            sys.exit('--reason is required')
        none(a.skill, a.reason.strip())
        print(f'Recorded: no new lessons from this {a.skill} run.')
    else:
        inbox = a.inbox or ((ops_checkout(a.project or Path.cwd()) or Path('.')) / 'notes/lessons-inbox.jsonl')
        print(json.dumps(latest(inbox), indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
