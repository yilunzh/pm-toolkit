"""Check that an audit worksheet's competitive benchmark (pass 6) was actually done.

  python3 scripts/worksheet_check.py audit-worksheet.md --client example.com [--client other.example.com]

Passes when the benchmark section cites at least --min (default 3) competitor sites by domain or URL, other than the
client's own hosts, search engines and local addresses. A missing capture date (2026-11-23 or 23 Nov 2026) is a warning. A section that says
"not done" without trying fails. When fetching really failed, a line starting "Web access failed:" that names the URL
tried and the error it returned makes the result "blocked" instead: the audit can finish, and the owner summary states
the limit once.

Prints JSON: {"pass", "status": "pass|blocked|fail", "competitors", "problems"}. Exit code 0 for pass or blocked, 1 for fail.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HEADING = re.compile(r'^(#{1,6})\s+(.*)$', re.M)
SECTION = re.compile(r'benchmark|competit|comparable|pass\s*6\b', re.I)
URL_HOST = re.compile(r'https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})')
# Bare domains as worksheets usually cite them, "(urbankayaks.com)"; file names such as findings.json don't match these endings.
DOMAIN = re.compile(r'(?<![\w@/.-])((?:[a-z0-9-]+\.)+(?:com|net|org|co|io|us|uk|ca|au|nz|ie|de|fr|es|it|nl|eu|travel|tours|'
                    r'app|biz|info))(?![\w-])', re.I)
DATE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{4}\b'
                  r'|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}\b', re.I)
FAILED = re.compile(r'^\W*web access failed\W*:?(.*)$', re.I | re.M)
IGNORED = ('google.', 'bing.', 'duckduckgo.', 'googleapis.', 'gstatic.', 'schema.org', 'w3.org', 'localhost', '127.0.0.1',
           'example.com', 'example.org')


def benchmark_section(text):
    """The text under the first heading that names the benchmark, up to the next heading of the same or higher level."""
    heads = list(HEADING.finditer(text))
    for i, h in enumerate(heads):
        if SECTION.search(h.group(2)):
            level = len(h.group(1))
            end = next((n.start() for n in heads[i + 1:] if len(n.group(1)) <= level), len(text))
            return text[h.end():end]
    return None


def host_matches(host, names):
    return any(host == n or host.endswith('.' + n) for n in names)


def check(text, clients, minimum=3):
    clients = [c.lower().removeprefix('www.') for c in clients]
    section = benchmark_section(text)
    if section is None:
        return {'pass': False, 'status': 'fail', 'competitors': [],
                'problems': ['no benchmark section: add a pass 6 heading with the stage x business table']}
    hosts = sorted({h.lower().removeprefix('www.') for h in URL_HOST.findall(section) + DOMAIN.findall(section)})
    competitors = [h for h in hosts if not host_matches(h, clients) and not any(s in h for s in IGNORED)]
    problems = []
    if len(competitors) < minimum:
        problems.append(f'{len(competitors)} competitor site(s) cited; need at least {minimum}. Fetch the comparables '
                        'and cite each site you used by its domain or URL.')
    warnings = [] if DATE.search(section) else ['no capture date in the benchmark section; record when pages were captured']
    if not problems:
        return {'pass': True, 'status': 'pass', 'competitors': competitors, 'problems': [], 'warnings': warnings}
    failed = [m.group(1).strip() for m in FAILED.finditer(section)]
    evidence = [f for f in failed if URL_HOST.search(f) and len(f.split()) >= 4]
    if evidence:
        return {'pass': True, 'status': 'blocked', 'competitors': competitors, 'problems': problems,
                'web_access_failed': evidence}
    if failed:
        problems.append('a "Web access failed:" line must name the URL tried and the error it returned')
    return {'pass': False, 'status': 'fail', 'competitors': competitors, 'problems': problems}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('worksheet', type=Path)
    p.add_argument('--client', action='append', default=[], help="The client's own host; repeat for each")
    p.add_argument('--min', type=int, default=3, help='Fewest competitor sites the benchmark must cite')
    a = p.parse_args(argv)
    result = check(a.worksheet.read_text(encoding='utf-8'), a.client, a.min)
    print(json.dumps(result, indent=1))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
