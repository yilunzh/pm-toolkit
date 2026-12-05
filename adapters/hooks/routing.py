"""Routing: name the pm-toolkit skill a prompt needs, from each skill's `triggers` in contract.json. No model call.

A trigger scores 1 when its whole phrase appears in the prompt; otherwise it scores the share of its content words
(stopwords dropped, light stemming) that the prompt holds. A skill is named at 0.66 or more (two of three words, or
both of two). The best skill is named; a second only when it ties. Code in backticks and fenced blocks is left out, a
prompt over 5,000 characters is scored on its first 4,000 and last 1,000, and prompts that start with "/" or come
from another agent or session are never routed. A skill already loaded in this session is not named again.

Claude gets one line naming the skill, asking it to load the skill unless the request is a quick question the skill
excludes, and to tell the user in one line that the request was routed. Every decision goes to routing.jsonl in the
hook state folder. PM_TOOLKIT_ROUTING=off turns routing off.
"""
import json
import re
import time
from pathlib import Path

import contracts

THRESHOLD = 0.66
FENCE = re.compile(r'```.*?(```|$)', re.S)
INLINE = re.compile(r'`[^`\n]*`')
AGENT_WRAPPERS = ('<task-notification', '<cross-session-message', '<agent-message',
                  'Another Claude session sent a message:', '<system-reminder')


def stem(word):
    for suffix, repl in (('ies', 'y'), ('ing', ''), ('ed', ''), ('es', ''), ('s', '')):
        if len(word) > len(suffix) + 3 and word.endswith(suffix) and not word.endswith('ss'):
            return word[:-len(suffix)] + repl
    return word


def words(text):
    return [stem(w) for w in contracts.content_words(text)]


def prose(prompt):
    text = INLINE.sub(' ', FENCE.sub(' ', prompt))
    if len(text) > 5000:
        text = text[:4000] + ' ' + text[-1000:]
    return text


def normalize(text):
    return ' ' + ' '.join(contracts.WORD.findall(text.lower())) + ' '


def score_trigger(trigger, prompt_norm, prompt_words):
    if normalize(trigger) in prompt_norm:
        return 1.0, len(words(trigger))
    tw = words(trigger)
    hit = sum(1 for w in set(tw) if w in prompt_words)
    return (hit / len(set(tw)) if tw else 0.0), hit


def load_triggers(skills_dir):
    """{skill folder name: [triggers]} from installed contract.json files; invalid contracts are skipped."""
    out = {}
    for f in sorted(Path(skills_dir).glob('*/contract.json')):
        try:
            data = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if contracts.validate(data, f.parent.name):
            continue
        if data.get('triggers'):
            out[f.parent.name] = data['triggers']
    return out


def match(prompt, triggers):
    """Ranked [(skill, score, matched words, trigger)] for skills at or over the threshold."""
    text = prose(prompt)
    norm, pw = normalize(text), set(words(text))
    best = {}
    for skill, ts in triggers.items():
        for t in ts:
            s, n = score_trigger(t, norm, pw)
            if s >= THRESHOLD and (s, n) > best.get(skill, (0, 0, ''))[:2]:
                best[skill] = (s, n, t)
    ranked = sorted(((k, s, n, t) for k, (s, n, t) in best.items()), key=lambda r: (-r[1], -r[2], r[0]))
    return ranked


def pick(ranked):
    """The skill to name, plus a second only when it ties the first on score and matched words."""
    if not ranked:
        return []
    top = ranked[0]
    return [top] + [r for r in ranked[1:2] if (r[1], r[2]) == (top[1], top[2])]


def skip_reason(prompt):
    stripped = prompt.lstrip()
    if stripped.startswith('/'):
        return 'slash-command'
    if stripped.startswith(AGENT_WRAPPERS):
        return 'agent-message'
    return None


def loaded_skills(transcript):
    """Skills invoked with the Skill tool earlier in this session."""
    found = set()
    try:
        lines = Path(transcript).read_text(encoding='utf-8').splitlines()
    except (OSError, TypeError):
        return found
    for line in lines:
        if '"Skill"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for c in (row.get('message') or {}).get('content') or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use' and c.get('name') == 'Skill':
                found.add(str((c.get('input') or {}).get('skill', '')).split(':')[-1])
    return found


def plugin_name(root):
    try:
        return json.loads((Path(root) / '.claude-plugin/plugin.json').read_text())['name']
    except (OSError, ValueError, KeyError):
        return 'pm-toolkit'


def line(names):
    fits = ' or '.join(names)
    return (f'Routing: this request fits {fits}. Load {"the one that fits better" if len(names) > 1 else "it"} '
            'with the Skill tool before you start, unless it is a quick question the skill excludes. If you load it, '
            'tell the user in one short line that the routing hook pointed you to it. (PM_TOOLKIT_ROUTING=off turns '
            'this off.)')


def log(state_dir, entry):
    try:
        with open(Path(state_dir) / 'routing.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry) + '\n')
    except OSError:
        pass


def handle(event, plugin_root, state_dir):
    prompt = event.get('prompt') or ''
    entry = {'time': time.time(), 'session': event.get('session_id'), 'chars': len(prompt)}
    reason = skip_reason(prompt)
    if reason:
        log(state_dir, {**entry, 'routed': [], 'reason': reason})
        return None
    ranked = match(prompt, load_triggers(Path(plugin_root) / 'skills'))
    chosen = pick(ranked)
    already = loaded_skills(event.get('transcript_path')) if chosen else set()
    chosen = [r for r in chosen if r[0] not in already]
    entry.update(candidates=[{'skill': k, 'score': round(s, 2), 'trigger': t} for k, s, _, t in ranked[:3]])
    if not chosen:
        log(state_dir, {**entry, 'routed': [], 'reason': 'already-loaded' if ranked else 'no-match'})
        return None
    name = plugin_name(plugin_root)
    names = [f'{name}:{k}' for k, *_ in chosen]
    log(state_dir, {**entry, 'routed': names})
    return {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': line(names)}}
