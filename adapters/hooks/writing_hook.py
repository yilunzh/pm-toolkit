#!/usr/bin/env python3
"""Claude Code hooks that put every piece of prose through the house writing check.

  prompt (UserPromptSubmit): add a short reminder of the reply rules to Claude's context, so the first reply follows
        them. A Stop hook runs after the reply is already on screen, so blocking a reply there only makes Claude write
        it a second time.
  post  (PostToolUse on Write|Edit|MultiEdit): check the prose file just written; on a failure, tell Claude what
        to fix. When a file first needs the house review, ask for it then, so it happens before the final reply.
        Remember the file for this session.
  stop  (Stop): before Claude finishes, re-check every prose file written this session and require a recorded
        fresh-eyes review for each one over the review threshold. The final reply is checked and the result logged to
        replies.jsonl in the state directory, without blocking.

Prose files are .md, .markdown, .mdx, .txt, .rst and .adoc. Skipped: skill and agent instruction files, changelogs,
dependency and build folders, design working files (brand.md, qa.md), and any glob listed in a `.writing-check-ignore` file at the
project root (one per line). Turn the check off with PM_TOOLKIT_WRITING_CHECK=off, or the reply reminder and reply log
with PM_TOOLKIT_WRITING_REPLIES=off. The stop hook blocks at most twice per turn, so it can't trap a session.
"""
import fnmatch
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import writing_check as wc  # noqa: E402

DEFAULT_IGNORE = ['**/SKILL.md', '**/skills/**', '**/agents/*.md', '**/CHANGELOG*', '**/CLAUDE.md', '**/AGENTS.md',
                  '**/LICENSE*', '**/node_modules/**', '**/vendor/**', '**/dist/**', '**/.git/**', '**/.claude/**',
                  '**/site-packages/**', '**/.venv/**',
                  # Design working files: a brand-token sheet and a pass/fail QA checklist, read by the skill, not as prose.
                  '**/brand.md', '**/qa.md']


def ignored(path, cwd):
    path = Path(path).resolve()
    if path.suffix.lower() not in wc.PROSE_SUFFIXES:
        return True
    patterns = list(DEFAULT_IGNORE)
    root = Path(cwd or '.').resolve()
    ignore_file = root / '.writing-check-ignore'
    if ignore_file.is_file():
        patterns += [l.strip() for l in ignore_file.read_text().splitlines() if l.strip() and not l.startswith('#')]
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    full = path.as_posix()
    for pat in patterns:
        bare = pat[3:] if pat.startswith('**/') else pat
        if any(fnmatch.fnmatch(x, p) for x in (rel, full) for p in (pat, bare)):
            return True
    return False


def session_file(session):
    return wc.state_dir() / f"session-{''.join(c for c in session if c.isalnum() or c in '-_')[:80]}.json"


def touched(session):
    try:
        return json.loads(session_file(session).read_text())
    except (OSError, ValueError):
        return {}


def remember(session, path):
    data = touched(session)
    data.setdefault(str(Path(path).resolve()), time.time())
    session_file(session).write_text(json.dumps(data))


def command(path):
    # The hook runs with CLAUDE_PLUGIN_DATA set; a shell running this command doesn't, so name the ledger folder
    # explicitly or the review is recorded where the hook never reads it.
    return f'PM_TOOLKIT_WRITING_STATE="{wc.state_dir()}" python3 "{HERE / "writing_check.py"}"'


def review_instructions(path, recorded):
    status = ('A review is recorded but doesn\'t count yet: it needs reviewer copy-reviewer and correctness and voice '
              f'of at least {wc.PASS_SCORE}, or a second round with the open issues recorded. ') if recorded else ''
    return (f'It is over {wc.REVIEW_WORDS} words, so it needs the house review before you finish. {status}First run the humanizer skill on it if it is installed. Then start a fresh '
            'subagent in the foreground and have it use the copy-reviewer skill in review-only mode, following its '
            'references/review.md: give it the brief, the facts and this file, without your reasoning. Fix what it finds, '
            'then record the scores (round 2 only if the first fell short; list anything still open):\n'
            f'{command(path)} record "{path}" --reviewer copy-reviewer --scores C,C,C,C --voice V --round N --open "..."')


def describe(result):
    lines = [f"- {p['rule']}" + (f" (line {p['line']})" if p['line'] else '') + f": {p['text']}" for p in result['problems']]
    return '\n'.join(lines)


def reminded(session, path=None):
    """Files whose review request was already sent this session; with a path, mark it sent."""
    f = wc.state_dir() / f"reminded-{''.join(c for c in session if c.isalnum() or c in '-_')[:80]}.json"
    try:
        data = json.loads(f.read_text())
    except (OSError, ValueError):
        data = []
    if path is not None and path not in data:
        data.append(path)
        f.write_text(json.dumps(data))
    return data


def post(event):
    path = (event.get('tool_input') or {}).get('file_path')
    if not path or not Path(path).is_file() or ignored(path, event.get('cwd')):
        return None
    session = event.get('session_id', 'unknown')
    remember(session, path)
    result = wc.check_text(Path(path).read_text(encoding='utf-8', errors='replace'))
    if not result['pass']:
        return {'decision': 'block', 'reason': f'Writing check failed for {path} ({result["words"]} words). Fix these, '
                f'keeping every fact, per the house writing standard ({HERE / "writing-standard.md"}):\n{describe(result)}'}
    key = str(Path(path).resolve())
    first_seen = touched(session).get(key, 0.0)
    if result['needs_review'] and key not in reminded(session) and not wc.accepted_review(path, first_seen):
        reminded(session, key)
        return {'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext':
                f'{path}: {review_instructions(path, bool(wc.review_since(path, first_seen)))} '
                'Do this once the draft is complete and before your final reply.'}}
    return None


REPLY_REMINDER = (
    'House writing rules for your reply to the user (shared/writing-standard.md): no dashes as punctuation; '
    'no not-X-but-Y contrasts ("a trust issue, not a price issue"); no stock phrases, hedged openers ("I think") '
    'or sentences about the reply itself; no lists of bold labels; don\'t narrate checks or review rounds; keep '
    'it under {limit} words and put a longer document in a file.')


def prompt(event):
    if os.environ.get('PM_TOOLKIT_WRITING_REPLIES', 'on') == 'off':
        return None
    return {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit',
                                   'additionalContext': REPLY_REMINDER.format(limit=wc.REPLY_WORDS)}}


def last_reply(transcript):
    """Text of the assistant's messages since the last real user message."""
    try:
        rows = [json.loads(l) for l in Path(transcript).read_text(encoding='utf-8').splitlines() if l.strip()]
    except (OSError, ValueError):
        return ''
    texts = []
    for row in rows:
        msg = row.get('message') or {}
        content = msg.get('content')
        if row.get('type') == 'user' and not row.get('isMeta'):
            if isinstance(content, str) or any(isinstance(c, dict) and c.get('type') == 'text' for c in content or []):
                texts = []
        elif row.get('type') == 'assistant' and isinstance(content, list):
            texts += [c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text']
    return '\n\n'.join(t for t in texts if t)


def review_evidence(transcript):
    """What the session actually did, read from its transcript: whether the humanizer skill is available and was
    invoked, and whether a subagent was asked to review with copy-reviewer. Recorded scores are only trusted when the
    transcript shows the steps behind them."""
    try:
        raw = Path(transcript).read_text(encoding='utf-8')
    except (OSError, TypeError):
        return {'readable': False}
    ev = {'readable': True, 'humanizer_available': 'humanizer' in raw, 'humanizer_ran': False, 'copy_review_ran': False}
    for line in raw.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get('message') or {}).get('content')
        if row.get('type') != 'assistant' or not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            inp = c.get('input') or {}
            if c.get('name') == 'Skill' and 'humanizer' in str(inp.get('skill', '')):
                ev['humanizer_ran'] = True
            if c.get('name') in ('Agent', 'Task') and 'copy-reviewer' in json.dumps(inp):
                ev['copy_review_ran'] = True
    return ev


MAX_STOP_BLOCKS = 2  # per turn, for documents; enough for one fix and one retry, never a trap
NO_REPEAT = ('Your earlier reply is already on the user\'s screen. Don\'t repeat it: after fixing, reply with one line '
             'naming what changed.')


def stop_blocks(session, value=None):
    """Blocks used this turn: {'documents': n}."""
    path = wc.state_dir() / f"stops-{''.join(c for c in session if c.isalnum() or c in '-_')[:80]}.json"
    if value is None:
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError):
            return {}
    path.write_text(json.dumps(value))


def log_reply(session, reply):
    """Check the final reply and log the result. Never blocks: the reply is already on screen, and a block would only
    make Claude write it again. The log shows whether the prompt reminder is working."""
    found = wc.check_reply(reply)
    entry = {'time': time.time(), 'session': session, 'words': wc.words(wc.prose(reply)), 'pass': not found,
             'problems': [{'rule': p['rule'], 'text': p['text'][:100]} for p in found]}
    with open(wc.state_dir() / 'replies.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry) + '\n')
    return entry


def stop(event):
    """Block (at most MAX_STOP_BLOCKS times per turn) only for documents; log the reply."""
    session = event.get('session_id', 'unknown')
    used = stop_blocks(session) if event.get('stop_hook_active') else {}
    doc_issues = []
    ev = review_evidence(event.get('transcript_path')) if event.get('transcript_path') else {'readable': False}
    for path, first_seen in touched(session).items():
        p = Path(path)
        if not p.is_file():
            continue
        result = wc.check_text(p.read_text(encoding='utf-8', errors='replace'))
        if not result['pass']:
            doc_issues.append(f'{path} still fails the writing check:\n{describe(result)}')
        if result['needs_review'] and not wc.accepted_review(path, first_seen):
            doc_issues.append(f'{path}: {review_instructions(path, bool(wc.review_since(path, first_seen)))}')
        elif result['needs_review'] and ev.get('readable'):
            missing = []
            if ev['humanizer_available'] and not ev['humanizer_ran']:
                missing.append('the humanizer skill was never invoked (use the Skill tool with humanizer on the draft)')
            if not ev['copy_review_ran']:
                missing.append('no subagent was asked to review it with copy-reviewer (the recorded score has nothing behind it)')
            if missing:
                doc_issues.append(f'{path}: the house review is recorded, but ' + '; and '.join(missing) + '. Do those steps, '
                                  'fix what they find, and record the review again.')
    if os.environ.get('PM_TOOLKIT_WRITING_REPLIES', 'on') != 'off' and not event.get('stop_hook_active'):
        reply = event.get('last_assistant_message') or (last_reply(event['transcript_path']) if event.get('transcript_path') else '')
        if reply:
            log_reply(session, reply)
    blocked = bool(doc_issues) and used.get('documents', 0) < MAX_STOP_BLOCKS
    if blocked:
        used['documents'] = used.get('documents', 0) + 1
    stop_blocks(session, used)
    if not blocked:
        return None
    return {'decision': 'block', 'reason': 'House writing check (shared/writing-standard.md):\n\n'
            + '\n\n'.join(doc_issues) + '\n\n' + NO_REPEAT}


def main():
    if os.environ.get('PM_TOOLKIT_WRITING_CHECK', 'on') == 'off':
        return 0
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    try:
        out = {'post': post, 'stop': stop, 'prompt': prompt}[sys.argv[1]](event)
    except Exception as exc:  # never break the session over a checker bug
        print(f'writing check skipped: {exc}', file=sys.stderr)
        return 0
    if out:
        print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
