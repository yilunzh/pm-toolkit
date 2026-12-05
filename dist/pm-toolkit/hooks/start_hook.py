"""SessionStart: in a client repository, run the start-of-session checks the client CLAUDE.md asks for and hand Claude
only what needs saying.

A client repository is the working directory, or a folder directly under it (cloud sessions start one level above
their repositories), that holds workspace/record.json. For each one:

  - version_check.py: skills changed since the engagement's artifacts were made, and the stages they affect;
  - next_action from the record;
  - a weekly review offer when the newest dated entry in notes/weekly.md is seven or more days old;
  - a follow-up re-run offer when a test-send authorization has expired and 01-audit/findings.json still lists
    follow-up under not_assessed.

Nothing is printed when no client repository is found or none has anything to report. The hook reads only; it never
changes files. PM_TOOLKIT_START=off turns it off.
"""
import importlib.util
import json
import re
from datetime import date
from pathlib import Path

DATE = re.compile(r'(\d{4})-(\d{2})-(\d{2})')


def client_repos(cwd):
    cwd = Path(cwd or '.')
    found = [cwd] if (cwd / 'workspace/record.json').is_file() else []
    try:
        children = sorted(p for p in cwd.iterdir() if p.is_dir() and not p.name.startswith('.'))
    except OSError:
        children = []
    found += [p for p in children if (p / 'workspace/record.json').is_file()]
    return found


def load_version_check(plugin_root):
    for script in sorted(Path(plugin_root).glob('skills/*/shared/scripts/version_check.py')):
        spec = importlib.util.spec_from_file_location('pm_toolkit_version_check', script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return None


def newest_weekly(repo):
    try:
        text = (repo / 'notes/weekly.md').read_text()
    except OSError:
        return None
    dates = []
    for m in DATE.finditer(text):
        try:
            dates.append(date(*map(int, m.groups())))
        except ValueError:
            continue
    return max(dates) if dates else None


def expired_test_send(record, today):
    for a in record.get('authorizations') or []:
        action = str(a.get('action', '')).lower()
        expires = a.get('expires')
        if 'test' in action and 'send' in action and isinstance(expires, str):
            m = DATE.search(expires)
            if m and date(*map(int, m.groups())) < today:
                return a
    return None


def follow_up_pending(repo):
    try:
        findings = json.loads((repo / '01-audit/findings.json').read_text())
    except (OSError, ValueError):
        return False
    return 'follow-up' in json.dumps(findings.get('not_assessed', [])).lower()


def report(repo, plugin_root, today, version_check=None):
    """Lines worth telling Claude about one client repository."""
    lines = []
    try:
        record = json.loads((repo / 'workspace/record.json').read_text())
    except (OSError, ValueError):
        return [f'workspace/record.json could not be read; check it before continuing.']
    if version_check is not None:
        try:
            vc = version_check.check(repo, plugin_root)
        except Exception:
            vc = {}
        changes = vc.get('changes') or []
        if changes:
            stages = sorted({c['artifact'] for c in changes})
            skills = sorted({c['skill'] for c in changes})
            lines.append(f'Skills changed since this engagement\'s artifacts were made ({", ".join(skills)}), '
                         f'affecting {", ".join(stages)}. Tell the owner in two or three lines and offer to re-run '
                         'only those stages; never redo work without being asked.')
    weekly = newest_weekly(repo)
    if weekly and (today - weekly).days >= 7:
        lines.append(f'The newest weekly review is from {weekly.isoformat()}, {(today - weekly).days} days ago. '
                     'Offer a weekly review in one line.')
    auth = expired_test_send(record, today)
    if auth and follow_up_pending(repo):
        lines.append(f'The test-send authorization expired on {auth.get("expires")} and the audit still lists '
                     'follow-up as not assessed. Offer the digital-audit follow-up re-run in one line.')
    if lines and record.get('next_action'):
        lines.append(f'Next action in the record: {record["next_action"]}')
    elif record.get('next_action'):
        lines = [f'Next action in the record: {record["next_action"]}']
    return lines


def handle(event, plugin_root, today=None):
    today = today or date.today()
    repos = client_repos(event.get('cwd'))
    if not repos:
        return None
    version_check = load_version_check(plugin_root)
    blocks = []
    for repo in repos:
        lines = report(repo, plugin_root, today, version_check)
        if lines:
            blocks.append(f'Client repository {repo.name} (start-of-session checks):\n' + '\n'.join(f'- {l}' for l in lines))
    if not blocks:
        return None
    return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': '\n\n'.join(blocks)}}
