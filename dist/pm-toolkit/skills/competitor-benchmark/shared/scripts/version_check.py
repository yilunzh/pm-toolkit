"""Start-of-session check: did any pm-toolkit skill change since this engagement's artifacts were produced?

Compares the `pm-toolkit@<version>` stamps in an engagement's artifacts with the installed plugin version,
and lists CHANGELOG entries released since each artifact whose `affects:` line names that artifact
(or `all`). Read-only. Standard library only.

Usage: python3 version_check.py --engagement PATH [--plugin PLUGIN_ROOT]
When this script runs from an installed skill (skills/<name>/shared/scripts/), the plugin root is found
automatically; elsewhere pass --plugin (a folder with .claude-plugin/plugin.json and skills/*/CHANGELOG.md).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ARTIFACT_NAMES = {'record.json': 'record', 'kpi-tree.json': 'kpi-tree', 'findings.json': 'findings',
                  'benchmark.json': 'benchmark', 'vendors.json': 'vendors',
                  'opportunities.json': 'opportunities', 'results.json': 'results'}


def parse_version(text):
    m = re.fullmatch(r'(?:pm-toolkit@)?(\d+)\.(\d+)\.(\d+)', text.strip())
    if not m:
        raise ValueError(f'Not a version: {text!r}')
    return tuple(int(x) for x in m.groups())


def parse_changelog(text):
    """Entries: '## X.Y.Z - date' heading, an '- affects: a, b' line, then summary bullets."""
    entries, current = [], None
    for line in text.splitlines():
        h = re.match(r'^##\s+(\d+\.\d+\.\d+)\b(.*)$', line)
        if h:
            current = {'version': h.group(1), 'heading': line[3:].strip(), 'affects': set(), 'notes': []}
            entries.append(current)
        elif current is not None:
            a = re.match(r'^-\s*affects:\s*(.+)$', line.strip(), re.I)
            if a:
                current['affects'] |= {x.strip().lower() for x in a.group(1).split(',') if x.strip()}
            elif line.strip().startswith('- '):
                current['notes'].append(line.strip()[2:])
    return entries


def default_plugin_root():
    here = Path(__file__).resolve()
    skill = here.parents[2]
    root = skill.parent.parent
    return root if (root / '.claude-plugin/plugin.json').is_file() else None


def stamps_in(engagement):
    found = []
    for path in sorted(Path(engagement).rglob('*.json')):
        name = ARTIFACT_NAMES.get(path.name)
        if not name or any(p.startswith('.') for p in path.relative_to(engagement).parts):
            continue
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            found.append({'artifact': name, 'path': str(path), 'error': 'unreadable JSON'})
            continue
        stamps = data.get('stamps') if name == 'record' else [data.get('stamp')]
        for s in stamps or []:
            if isinstance(s, dict) and s.get('plugin_version'):
                found.append({'artifact': name, 'path': str(path), 'skill': s.get('skill'),
                              'version': s['plugin_version'].split('@')[-1]})
    return found


def check(engagement, plugin_root):
    report = {'engagement': str(engagement), 'installed_version': None, 'artifacts': [], 'changes': [],
              'status': 'unknown', 'note': 'Read-only. Offer to re-run only affected stages; never redo work silently.'}
    stamps = stamps_in(engagement)
    report['artifacts'] = stamps
    if not plugin_root or not (Path(plugin_root) / '.claude-plugin/plugin.json').is_file():
        report['note'] = 'Installed plugin not found; cannot compare versions. ' + report['note']
        return report
    plugin_root = Path(plugin_root)
    installed = json.loads((plugin_root / '.claude-plugin/plugin.json').read_text())['version']
    report['installed_version'] = installed
    entries = []
    for log in sorted((plugin_root / 'skills').glob('*/CHANGELOG.md')):
        for e in parse_changelog(log.read_text()):
            e['skill'] = log.parent.name
            entries.append(e)
    for s in stamps:
        if 'error' in s:
            continue
        try:
            produced = parse_version(s['version'])
        except ValueError:
            s['error'] = 'unparseable version'
            continue
        for e in entries:
            if produced < parse_version(e['version']) <= parse_version(installed) and (
                    s['artifact'] in e['affects'] or 'all' in e['affects']):
                report['changes'].append({'artifact': s['artifact'], 'path': s['path'],
                                          'produced_with': s['version'], 'skill': e['skill'],
                                          'change': e['heading'], 'notes': e['notes']})
    report['status'] = 'changes_affect_artifacts' if report['changes'] else 'current'
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--engagement', required=True)
    parser.add_argument('--plugin')
    args = parser.parse_args(argv)
    report = check(Path(args.engagement), Path(args.plugin) if args.plugin else default_plugin_root())
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
