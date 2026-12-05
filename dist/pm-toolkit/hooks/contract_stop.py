"""Stop hook for skill contracts: before Claude finishes, check the most recently loaded pm-toolkit skill's contract.

A run is the stretch of transcript from the skill's last load (a Skill tool call, or a typed /<plugin>:<skill>) to now.
Each contract item that applies to the run (see contracts.py for `when` and `if_written`) is checked from what tools
returned, never from what Claude wrote in prose:

  check_passed     the latest Bash call running the script exited without error
  artifact_valid   the hook itself runs validate_artifacts.py on each matching file in the repository
  reviewer_ran     a subagent (Agent or Task tool) whose input matches the pattern was started and returned
  run_logged       a Bash call running `log_run.py record` succeeded
  lessons_reviewed a Bash call running `lessons.py log` or `lessons.py none` succeeded

Most items are checked once per run. `lessons_reviewed` is checked per turn instead, because corrections arrive after
the first draft: a turn that saved a deliverable needs its own lessons review (`lessons.py log` or `lessons.py none`)
after the latest prompt. A turn starts at a prompt the user typed; hook feedback (marked isMeta) and tool results don't
start one. A run that ends on a question to the user is not checked. The first stop with an item missing is blocked once, naming
what is missing and how to waive it; the next stop is allowed and recorded as a miss. A waiver is a successful Bash call
`python3 <hooks>/pm_toolkit_hook.py waive <item> --reason "<why>"` within the run. Outcomes (met, met_after_block, waived,
miss) go to contracts.jsonl in the hook state folder. PM_TOOLKIT_CONTRACTS=off turns this off.
"""
import fnmatch
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import contracts

DOC_SUFFIXES = {'.md', '.markdown', '.html', '.htm', '.pdf', '.docx', '.pptx', '.xlsx', '.csv', '.txt', '.json'}
NOT_DELIVERABLES = ('/notes/', '/.claude/', '/node_modules/', '/.git/')
WAIVE = re.compile(r'pm_toolkit_hook\.py["\']?\s+waive\s+([a-z0-9._-]+)')


def read_rows(transcript):
    rows = []
    try:
        for line in Path(transcript).read_text(encoding='utf-8').splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    except (OSError, TypeError):
        pass
    return rows


def tool_uses(row):
    content = (row.get('message') or {}).get('content')
    return [c for c in content if isinstance(c, dict) and c.get('type') == 'tool_use'] if isinstance(content, list) else []


def tool_results(row):
    content = (row.get('message') or {}).get('content')
    return [c for c in content if isinstance(c, dict) and c.get('type') == 'tool_result'] if isinstance(content, list) else []


def user_text(row):
    content = (row.get('message') or {}).get('content')
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return ' '.join(c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text')
    return ''


def last_run(rows, plugin, keep=lambda skill: True):
    """(skill, index of the row that loaded it) for the most recent pm-toolkit skill load that `keep` accepts, or
    (None, None). Knowledge-only skills (no contract items) loaded alongside a working skill are passed over."""
    found = (None, None)
    typed = re.compile(rf'<command-name>/?{re.escape(plugin)}:([a-z0-9-]+)</command-name>')
    for i, row in enumerate(rows):
        if row.get('type') == 'assistant':
            for u in tool_uses(row):
                if u.get('name') == 'Skill':
                    skill = str((u.get('input') or {}).get('skill', ''))
                    if skill.startswith(plugin + ':') and keep(skill.split(':', 1)[1]):
                        found = (skill.split(':', 1)[1], i)
        elif row.get('type') == 'user':
            m = typed.search(user_text(row))
            if m and keep(m.group(1)):
                found = (m.group(1), i)
    return found


def is_prompt(row):
    """A message the user typed: not hook feedback (isMeta) and not a tool result."""
    if row.get('type') != 'user' or row.get('isMeta'):
        return False
    content = (row.get('message') or {}).get('content')
    if isinstance(content, str):
        return bool(content.strip())
    return isinstance(content, list) and any(isinstance(c, dict) and c.get('type') == 'text' for c in content)


def turn_start(rows, start):
    """Index where the current turn's rows begin: the latest typed prompt, but never before the skill's load."""
    for i in range(len(rows) - 1, -1, -1):
        if is_prompt(rows[i]):
            return max(i, start)
    return start


def summarize(rows):
    """What the run's tools did: Bash commands with success, subagent inputs that returned, files written."""
    results = {}
    for row in rows:
        for r in tool_results(row):
            results[r.get('tool_use_id')] = not r.get('is_error')
    bash, agents, written = [], [], []
    for row in rows:
        for u in tool_uses(row):
            inp = u.get('input') or {}
            ok = results.get(u.get('id'))
            if u.get('name') == 'Bash':
                bash.append((str(inp.get('command', '')), ok))
            elif u.get('name') in ('Agent', 'Task'):
                agents.append((json.dumps(inp), ok))
            elif u.get('name') in ('Write', 'Edit', 'MultiEdit', 'NotebookEdit') and ok:
                path = inp.get('file_path') or inp.get('notebook_path')
                if path and path not in written:
                    written.append(path)
    return bash, agents, written


def repo_root(cwd, written):
    """The client repository: the nearest folder holding workspace/record.json above cwd or a written file."""
    starts = [Path(cwd)] if cwd else []
    starts += [Path(p).parent for p in written]
    for start in starts:
        for folder in [start, *start.parents]:
            if (folder / 'workspace/record.json').is_file():
                return folder
    return None


def deliverables(written):
    out = []
    for p in written:
        full = '/' + str(Path(p)).lstrip('/')
        if Path(p).suffix.lower() in DOC_SUFFIXES and not any(x in full for x in NOT_DELIVERABLES):
            out.append(p)
    return out


def matches(pattern, path, root):
    candidates = [Path(path).name, str(path)]
    if root:
        try:
            candidates.append(Path(path).resolve().relative_to(root.resolve()).as_posix())
        except ValueError:
            pass
    return any(fnmatch.fnmatch(c, pattern) or fnmatch.fnmatch(c, '*/' + pattern) for c in candidates)


def applies(item, root, docs, written):
    when = item.get('when', 'always')
    if when == 'client_repo' and root is None:
        return False
    if when == 'wrote_document' and not docs:
        return False
    if when == 'several_outputs' and len(docs) < 2:
        return False
    pattern = item.get('if_written')
    return not pattern or any(matches(pattern, p, root) for p in written)


def last_result(bash, needle):
    """Success of the latest Bash call whose command contains needle, or None if it never ran."""
    found = None
    for cmd, ok in bash:
        if needle in cmd.replace('"', '').replace("'", ''):  # a quoted script path still counts
            found = bool(ok)
    return found


def validate_file(skills_dir, skill, path):
    script = Path(skills_dir) / skill / 'shared/scripts/validate_artifacts.py'
    if not script.is_file():
        return True  # nothing to validate with; don't block on a packaging gap
    try:
        r = subprocess.run([sys.executable, str(script), str(path)], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return True
    return r.returncode == 0


def missing_items(contract, skill, skills_dir, bash, agents, written, cwd):
    root = repo_root(cwd, written)
    docs = deliverables(written)
    waived = {m.group(1) for cmd, ok in bash if ok for m in [WAIVE.search(cmd)] if m}
    missing = []
    for item in contract.get('items', []):
        if item['id'] in waived or not applies(item, root, docs, written):
            continue
        kind = item['kind']
        if kind == 'check_passed':
            met = last_result(bash, item['script']) is True
        elif kind == 'run_logged':
            met = last_result(bash, 'log_run.py record') is True
        elif kind == 'lessons_reviewed':
            met = any(ok and re.search(r'lessons\.py["\']?\s+(log|none)', cmd) for cmd, ok in bash)
        elif kind == 'reviewer_ran':
            pattern = re.compile(item['match'], re.I)
            met = any(ok and pattern.search(inp) for inp, ok in agents)
        elif kind == 'artifact_valid':
            base = root or (Path(cwd) if cwd else None)
            files = sorted(base.glob(item['path'])) if base else []
            met = bool(files) and all(validate_file(skills_dir, skill, f) for f in files)
        else:
            met = True
        if not met:
            missing.append(item)
    return missing


def ends_on_question(event, rows):
    text = (event.get('last_assistant_message') or '').strip()
    if text.endswith('?'):
        return True
    for row in reversed(rows):
        if row.get('type') == 'assistant':
            return any(u.get('name') == 'AskUserQuestion' for u in tool_uses(row))
    return False


def state_file(state_dir, session):
    return Path(state_dir) / f"contracts-{''.join(c for c in session if c.isalnum() or c in '-_')[:80]}.json"


def record(state_dir, entry):
    try:
        with open(Path(state_dir) / 'contracts.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry) + '\n')
    except OSError:
        pass


def settle(seen, key, missing, waived, state_dir, entry):
    """Move one check (a run, or a turn) along: met, blocked once, then a recorded miss. True means block now."""
    status = seen.get(key)
    if status in ('met', 'met_after_block', 'waived', 'miss'):
        return False
    if not missing:
        outcome = 'met_after_block' if status == 'blocked' else ('waived' if waived else 'met')
    elif status == 'blocked':
        outcome = 'miss'
    else:
        outcome = 'blocked'
    seen[key] = outcome
    record(state_dir, {**entry, 'check': key, 'missing': [i['id'] for i in missing], 'outcome': outcome})
    return outcome == 'blocked'


def load_contract(skills_dir, skill):
    """A skill's valid contract with items, or None."""
    try:
        contract = json.loads((Path(skills_dir) / skill / 'contract.json').read_text())
    except (OSError, ValueError):
        return None
    return contract if contract.get('items') and not contracts.validate(contract) else None


def handle(event, plugin_root, state_dir, plugin='pm-toolkit'):
    rows = read_rows(event.get('transcript_path'))
    skills_dir = Path(plugin_root) / 'skills'
    skill, start = last_run(rows, plugin, keep=lambda s: bool(load_contract(skills_dir, s)))
    if skill is None or ends_on_question(event, rows):
        return None
    contract = load_contract(skills_dir, skill)
    run_items = [i for i in contract['items'] if i['kind'] != 'lessons_reviewed']
    turn_items = [i for i in contract['items'] if i['kind'] == 'lessons_reviewed']
    cwd = event.get('cwd')
    bash, agents, written = summarize(rows[start:])
    turn = turn_start(rows, start)
    t_bash, t_agents, t_written = summarize(rows[turn:])
    run_missing = missing_items({'items': run_items}, skill, skills_dir, bash, agents, written, cwd)
    turn_missing = missing_items({'items': turn_items}, skill, skills_dir, t_bash, t_agents, t_written, cwd)
    session = event.get('session_id', 'unknown')
    run_key = f'{skill}@{(rows[start].get("uuid") or start)}'
    turn_key = f'{run_key}#{(rows[turn].get("uuid") or turn)}'
    sf = state_file(state_dir, session)
    try:
        seen = json.loads(sf.read_text())
    except (OSError, ValueError):
        seen = {}
    entry = {'time': time.time(), 'session': session, 'skill': skill, 'run': run_key}
    waived = any(WAIVE.search(cmd) and ok for cmd, ok in bash)
    blocking = []
    if run_items and settle(seen, run_key, run_missing, waived, state_dir, entry):
        blocking += run_missing
    if turn_items and settle(seen, turn_key, turn_missing, waived, state_dir, entry):
        blocking += turn_missing
    sf.write_text(json.dumps(seen))
    if not blocking:
        return None
    hook = Path(plugin_root) / 'hooks/pm_toolkit_hook.py'
    lessons = Path(plugin_root) / 'hooks/lessons.py'
    lines = []
    for i in blocking:
        if i['kind'] == 'lessons_reviewed':
            lines.append(f'- {i["id"]}: review this turn for lessons: a correction the user made, a step that failed and how '
                         'it was fixed, or something that would save five minutes next time. Log each with '
                         f'python3 "{lessons}" log \'{{"skill": "{skill}", "key": "<kebab-case>", "kind": "correction|failure|pattern|tool", '
                         '"scope": "client|general", "insight": "<one sentence>", "evidence": "<the user\'s words quoted, or a path>", '
                         f'"source": "owner-correction|observed", "confidence": <1-10>}}\' --project "{cwd or "."}". If there is nothing new, record that with '
                         f'python3 "{lessons}" none --skill {skill} --reason "<why>". Keep each insight to what its evidence shows, without adding your own method. Don\'t invent lessons from routine work.')
        else:
            lines.append(f'- {i["id"]}: ' + (i.get('fix') or describe(i)))
    return {'decision': 'block', 'reason': (
        f'{plugin}:{skill} asks for these steps before it finishes, and this run doesn\'t show them yet:\n'
        + '\n'.join(lines)
        + f'\nDo them now, then finish. If one truly doesn\'t apply to this request, waive it with '
          f'python3 "{hook}" waive <id> --reason "<why>" and say so in your reply. This check blocks once.')}


def describe(item):
    kind = item['kind']
    if kind == 'check_passed':
        return f'run {item["script"]} and fix what it reports until it passes'
    if kind == 'artifact_valid':
        return f'write {item["path"]} and validate it with shared/scripts/validate_artifacts.py'
    if kind == 'reviewer_ran':
        return 'have a fresh reviewer (a foreground subagent) review it, as the skill asks'
    if kind == 'run_logged':
        return 'log the run with shared/scripts/log_run.py record, as the skill asks'
    if kind == 'lessons_reviewed':
        return 'review the session for lessons and log them, or record that there were none'
    return 'complete this step'


def waive_cli(argv):
    """`pm_toolkit_hook.py waive <item> --reason "<why>"`: the transcript records the call; this just validates it."""
    if len(argv) < 3 or argv[1] != '--reason' or not argv[2].strip():
        print('usage: pm_toolkit_hook.py waive <item id> --reason "<why it does not apply>"', file=sys.stderr)
        return 2
    print(f'Waived {argv[0]} for this skill run: {argv[2].strip()}')
    return 0
