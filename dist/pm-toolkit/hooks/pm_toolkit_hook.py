#!/usr/bin/env python3
"""The single entry point for the pm-toolkit plugin's Claude Code hooks.

  python3 pm_toolkit_hook.py start|prompt|post|stop  < hook event JSON
  python3 pm_toolkit_hook.py waive <item id> --reason "<why>"   # a contract item that doesn't apply to this run

Each hook event is read once and handed to every enabled handler for that event, in order. Their outputs are combined
into one reply to Claude Code, so Claude gets at most one block per event, naming everything that is missing, rather
than separate hooks each blocking in turn. With one handler answering, its output is passed through unchanged.

Handlers today: the start-of-session checks in a client repository (start_hook.py; off with PM_TOOLKIT_START=off), routing (routing.py; off with PM_TOOLKIT_ROUTING=off), which names the skill a prompt needs from the
installed skills' contract.json triggers, and the house writing check (writing_hook.py; off with
PM_TOOLKIT_WRITING_CHECK=off), and skill contracts (contract_stop.py; off with PM_TOOLKIT_CONTRACTS=off), which block a
skill's run once when steps its SKILL.md asks for are missing. Later handlers join HANDLERS with their own off switch. A handler that raises is skipped
with a note on stderr; a hook must never break the session.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contract_stop  # noqa: E402
import routing  # noqa: E402
import start_hook  # noqa: E402
import writing_hook  # noqa: E402

PLUGIN_ROOT = HERE.parent


def enabled(env, default='on'):
    return lambda: os.environ.get(env, default) != 'off'


# event -> [(name, is_enabled, handler)]
HANDLERS = {
    'start': [('start', enabled('PM_TOOLKIT_START'), lambda e: start_hook.handle(e, PLUGIN_ROOT))],
    'prompt': [('routing', enabled('PM_TOOLKIT_ROUTING'),
                lambda e: routing.handle(e, PLUGIN_ROOT, writing_hook.wc.state_dir())),
               ('writing', enabled('PM_TOOLKIT_WRITING_CHECK'), writing_hook.prompt)],
    'post': [('writing', enabled('PM_TOOLKIT_WRITING_CHECK'), writing_hook.post)],
    'stop': [('contracts', enabled('PM_TOOLKIT_CONTRACTS'),
              lambda e: contract_stop.handle(e, PLUGIN_ROOT, writing_hook.wc.state_dir(), routing.plugin_name(PLUGIN_ROOT))),
             ('writing', enabled('PM_TOOLKIT_WRITING_CHECK'), writing_hook.stop)],
}

EVENT_NAMES = {'start': 'SessionStart', 'prompt': 'UserPromptSubmit', 'post': 'PostToolUse', 'stop': 'Stop'}


def combine(outputs, event):
    """One reply from several handler outputs. Blocks merge into one reason; added context is joined."""
    outputs = [o for o in outputs if o]
    if len(outputs) <= 1:
        return outputs[0] if outputs else None
    reasons = [o['reason'] for o in outputs if o.get('decision') == 'block' and o.get('reason')]
    contexts = [(o.get('hookSpecificOutput') or {}).get('additionalContext') for o in outputs]
    contexts = [c for c in contexts if c]
    if reasons:
        # Claude sees a block's reason; context from the other handlers rides along in it.
        return {'decision': 'block', 'reason': '\n\n'.join(reasons + contexts)}
    if contexts:
        return {'hookSpecificOutput': {'hookEventName': EVENT_NAMES[event], 'additionalContext': '\n\n'.join(contexts)}}
    return None


def run(event_kind, event):
    outputs = []
    for name, is_enabled, handler in HANDLERS.get(event_kind, []):
        if not is_enabled():
            continue
        try:
            outputs.append(handler(event))
        except Exception as exc:  # never break the session over a handler bug
            print(f'pm-toolkit {name} hook skipped: {exc}', file=sys.stderr)
    return combine(outputs, event_kind)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == 'waive':
        return contract_stop.waive_cli(argv[1:])
    if not argv or argv[0] not in HANDLERS:
        return 0
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    out = run(argv[0], event)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
