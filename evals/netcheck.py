"""Network precheck before audit experiments: can this machine fetch ordinary public websites?

  python3 evals/netcheck.py            # prints {"ok", "failed", "results"}; exit 1 when the network is down

Audit runs benchmark real competitor sites. On 2026-11-23 about a third of kayak runs had their competitor fetches
refused by the network, which looks the same in a score as a skill that skipped the benchmark. This fetches five
stable public sites the way an audit run would (curl through the configured proxy). Two or more failures mean the
network is down: don't start the experiment.
"""
import json
import subprocess
import sys

SITES = ('https://www.wikipedia.org/', 'https://www.python.org/', 'https://www.iana.org/', 'https://www.w3.org/',
         'https://developer.mozilla.org/')
MAX_FAILURES = 1


def curl(url, timeout=20):
    """True when the page comes back with HTTP 2xx or 3xx."""
    r = subprocess.run(['curl', '-sS', '-o', '/dev/null', '-w', '%{http_code}', '-L', '--max-time', str(timeout), url],
                       capture_output=True, text=True)
    code = r.stdout.strip()
    return r.returncode == 0 and code[:1] in ('2', '3'), (code or r.stderr.strip()[:200])


def check(fetch=curl, sites=SITES):
    results = {}
    for url in sites:
        try:
            ok, detail = fetch(url)
        except Exception as e:  # a fetcher that raises counts as a failed fetch
            ok, detail = False, str(e)[:200]
        results[url] = {'ok': ok, 'detail': detail}
    failed = sum(not r['ok'] for r in results.values())
    return {'ok': failed <= MAX_FAILURES, 'failed': failed, 'results': results}


if __name__ == '__main__':
    out = check()
    print(json.dumps(out, indent=1))
    sys.exit(0 if out['ok'] else 1)
