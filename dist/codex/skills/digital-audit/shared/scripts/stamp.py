"""Print the stamp a pm-toolkit skill puts on every artifact it writes.

  python3 <skill>/shared/scripts/stamp.py [--skill-dir PATH] [--date YYYY-MM-DD] [--host NAME]

The stamp records the plugin version, the SHA-256 of the skill's installed SKILL.md and the host
that ran the skill, so the start-of-session version check can tell which skill content produced
an artifact, and a bad result can be traced to the environment it came from. Run it from an
installed skill; it finds the skill folder (two levels up from this script) and the plugin's
.claude-plugin/plugin.json automatically. Claude Code and Codex are detected from the environment;
in Claude chat or Cowork pass --host claude-chat or --host cowork. Read-only. Standard library only.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HOSTS = ('claude-code', 'claude-code-cloud', 'claude-chat', 'cowork', 'codex', 'chatgpt', 'unknown')


def detect_host(env=None):
    """Best guess at the host from its environment variables; 'unknown' when there is no signal."""
    env = os.environ if env is None else env
    if env.get('CLAUDE_CODE_REMOTE') == 'true':
        return 'claude-code-cloud'
    if env.get('CLAUDECODE') == '1':
        return 'claude-code'
    if any(k.startswith('CODEX_') for k in env):
        return 'codex'
    return 'unknown'


def clean_host(host):
    host = (host or '').strip().lower()
    return host if re.fullmatch(r'[a-z0-9-]{1,40}', host) else detect_host()


def make_stamp(skill_dir, date=None, host=None):
    skill_dir = Path(skill_dir)
    skill_md = skill_dir / 'SKILL.md'
    name, digest, version = skill_dir.name, 'unknown', 'unknown'
    if skill_md.is_file():
        text = skill_md.read_text()
        digest = hashlib.sha256(skill_md.read_bytes()).hexdigest()
        for line in text.splitlines()[1:10]:
            if line.startswith('name:'):
                name = line.split(':', 1)[1].strip()
                break
    for root in [skill_dir.parent.parent, skill_dir.parent]:
        manifest = root / '.claude-plugin' / 'plugin.json'
        if manifest.is_file():
            try:
                version = json.loads(manifest.read_text()).get('version') or 'unknown'
            except ValueError:
                pass
            break
    return {'plugin_version': f'pm-toolkit@{version}', 'skill': name, 'skill_sha256': digest,
            'produced_at': date or datetime.date.today().isoformat(), 'host': clean_host(host)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--skill-dir', default=str(Path(__file__).resolve().parents[2]))
    p.add_argument('--date')
    p.add_argument('--host', help='Host that ran the skill, e.g. ' + ', '.join(HOSTS[:-1]) + '; detected when omitted')
    a = p.parse_args(argv)
    print(json.dumps(make_stamp(a.skill_dir, a.date, a.host)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
