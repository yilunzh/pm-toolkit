"""The skill contract format: source/<skill>/contract.json, shipped only in the Claude Code plugin.

  {"version": 1,
   "triggers": ["audit our booking flow", ...],          # read by the routing hook
   "items": [{"id": "worksheet", "kind": "check_passed", "when": "always", "script": "worksheet_check.py",
              "fix": "run scripts/worksheet_check.py on the worksheet and fix what it reports"}, ...]}

Item kinds and the fields each needs (the Stop hook that reads them arrives in a later change):
  check_passed     script: a script file name; met when it ran and exited 0 after the last edit to its inputs
  artifact_valid   path: a path or glob in the repository; met when it exists and validate_artifacts.py passes on it
  reviewer_ran     match: a regular expression; met when a subagent whose type or prompt matches it was started and finished
  run_logged       met when log_run.py record ran this session
  lessons_reviewed met when lessons were logged or "no lessons" was said
Every item may carry `fix`, the action named when it is missing.

`when` says when an item applies: always, client_repo (the repository holds workspace/record.json), wrote_document
(the skill saved a deliverable) or several_outputs (it saved two or more). `if_written` (optional) narrows it to runs
that wrote a file matching that pattern, such as prototype/index.html or deliverables/*.

A hook enforces only what a skill already asks for: each item should match a line in that skill's SKILL.md.
validate() returns a list of problems; check.py fails on any. Standard library only.
"""
import json
import re
from pathlib import Path

VERSION = 1
MAX_TRIGGERS = 12
MAX_TRIGGER_CHARS = 200
MAX_ITEMS = 20
KINDS = {'check_passed': ['script'], 'artifact_valid': ['path'], 'reviewer_ran': ['match'], 'run_logged': [],
         'lessons_reviewed': []}
WHEN = {'always', 'client_repo', 'wrote_document', 'several_outputs'}
ITEM_KEYS = {'id', 'kind', 'when', 'fix', 'script', 'path', 'match', 'if_written'}
SLUG = re.compile(r'^[a-z0-9][a-z0-9._-]{0,63}$')
TRIGGER_CHARS = re.compile(r"^[A-Za-z0-9 .,'?!/-]+$")
SCRIPT = re.compile(r'^[A-Za-z0-9_.-]+\.py$')

# Words too common to identify a request. Shared with the routing hook so validation and matching agree.
STOPWORDS = set('''a an the and or but if then so of to in on at by for with from into onto about over under as is are
was were be been being do does did doing done have has had having i me my we our us you your it its this that these
those there their they them he she his her what which who whom how why when where can could should would will shall
may might must not no yes please help let lets just also very really some any all each every more most other such
own same than too up down out off again further once here both few only new old'''.split())
WORD = re.compile(r"[a-z0-9][a-z0-9'-]*")


def content_words(text):
    """Lowercased words of a phrase, without stopwords."""
    return [w for w in WORD.findall(text.lower()) if w not in STOPWORDS]


def validate(data, where='contract'):
    problems = []
    if not isinstance(data, dict):
        return [f'{where}: must be a JSON object']
    unknown = set(data) - {'version', 'triggers', 'items'}
    if unknown:
        problems.append(f'{where}: unknown keys {sorted(unknown)}')
    if data.get('version') != VERSION:
        problems.append(f'{where}: version must be {VERSION}')
    triggers = data.get('triggers', [])
    if not isinstance(triggers, list) or not all(isinstance(t, str) for t in triggers):
        problems.append(f'{where}: triggers must be a list of strings')
        triggers = []
    if len(triggers) > MAX_TRIGGERS:
        problems.append(f'{where}: {len(triggers)} triggers, at most {MAX_TRIGGERS}')
    seen = set()
    for t in triggers:
        if len(t) > MAX_TRIGGER_CHARS:
            problems.append(f'{where}: trigger over {MAX_TRIGGER_CHARS} characters: {t[:40]}...')
        if not TRIGGER_CHARS.match(t):
            problems.append(f"{where}: trigger may use only letters, digits, spaces and . , ' ? ! / -: {t!r}")
        if len(content_words(t)) < 2:
            problems.append(f'{where}: trigger needs at least two content words: {t!r}')
        if t.lower() in seen:
            problems.append(f'{where}: duplicate trigger {t!r}')
        seen.add(t.lower())
    items = data.get('items', [])
    if not isinstance(items, list):
        return problems + [f'{where}: items must be a list']
    if len(items) > MAX_ITEMS:
        problems.append(f'{where}: {len(items)} items, at most {MAX_ITEMS}')
    ids = set()
    for i, item in enumerate(items):
        at = f'{where}: item {i}'
        if not isinstance(item, dict):
            problems.append(f'{at}: must be an object')
            continue
        iid = item.get('id')
        if not isinstance(iid, str) or not SLUG.match(iid):
            problems.append(f'{at}: id must be a lowercase slug')
        elif iid in ids:
            problems.append(f'{at}: duplicate id {iid}')
        ids.add(iid)
        kind = item.get('kind')
        if kind not in KINDS:
            problems.append(f'{at}: kind must be one of {sorted(KINDS)}')
            continue
        if item.get('when', 'always') not in WHEN:
            problems.append(f'{at}: when must be one of {sorted(WHEN)}')
        extra = set(item) - ITEM_KEYS
        if extra:
            problems.append(f'{at}: unknown keys {sorted(extra)}')
        for field in KINDS[kind]:
            if not isinstance(item.get(field), str) or not item[field].strip():
                problems.append(f'{at}: {kind} needs {field}')
        for field in set(item) & {'script', 'path', 'match'} - set(KINDS[kind]):
            problems.append(f'{at}: {field} does not apply to {kind}')
        if kind == 'check_passed' and isinstance(item.get('script'), str) and not SCRIPT.match(item['script']):
            problems.append(f'{at}: script must be a file name ending in .py')
        if kind == 'reviewer_ran' and isinstance(item.get('match'), str):
            try:
                re.compile(item['match'])
            except re.error as exc:
                problems.append(f'{at}: match is not a valid regular expression: {exc}')
        if 'if_written' in item and (not isinstance(item['if_written'], str) or not item['if_written'].strip()):
            problems.append(f'{at}: if_written must be a file pattern')
        if 'fix' in item and not isinstance(item['fix'], str):
            problems.append(f'{at}: fix must be text')
    return problems


def load(path):
    """A contract file's data, or raise ValueError naming every problem."""
    path = Path(path)
    try:
        data = json.loads(path.read_text())
    except ValueError as exc:
        raise ValueError(f'{path}: not valid JSON: {exc}')
    problems = validate(data, str(path))
    if problems:
        raise ValueError('\n'.join(problems))
    return data


def check_source(root):
    """Problems across every source/<skill>/contract.json, including scripts a contract names but no skill ships."""
    root = Path(root)
    problems = []
    for f in sorted(root.glob('source/*/contract.json')):
        try:
            data = load(f)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        skill_dir = f.parent
        for item in data.get('items', []):
            if item.get('kind') == 'check_passed':
                name = item['script']
                if not (list(skill_dir.rglob(name)) or list((root / 'shared/scripts').glob(name))):
                    problems.append(f'{f}: item {item["id"]}: no script named {name} in the skill or shared/scripts')
    return problems
