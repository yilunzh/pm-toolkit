"""Fill an empty client repository from templates/client/. Standard library only.

Usage: python3 templates/apply_client_template.py DEST --client-id acme-tools [--business-name "Acme Tools"]
       [--industry motorsport] [--tracks consumer internal] [--consent no-client-information]
       [--review-page-url https://claude.ai/artifact/...]

Refuses to overwrite existing files, so it is safe to run on a repo that already has a README or license.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / 'client'


def apply(dest, client_id, business_name=None, industry=None, tracks=('consumer',), consent='no-client-information', review_page_url=None):
    if not re.fullmatch(r'[a-z0-9-]{1,64}', client_id):
        raise ValueError('client id must be lowercase letters, digits and hyphens')
    if consent not in ('anonymized-learnings', 'no-client-information', 'none'):
        raise ValueError('unknown consent value')
    if not tracks or any(t not in ('consumer', 'internal') for t in tracks):
        raise ValueError('tracks must be consumer and/or internal')
    dest = Path(dest)
    planned = [(p, dest / p.relative_to(TEMPLATE)) for p in sorted(TEMPLATE.rglob('*')) if p.is_file()]
    clashes = [str(t) for _, t in planned if t.exists()]
    if clashes:
        raise ValueError('refusing to overwrite: ' + ', '.join(clashes))
    for src, target in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
    record_path = dest / 'workspace/record.json'
    record = json.loads(record_path.read_text())
    record.update(client_id=client_id, business_name=business_name, industry=industry,
                  tracks=list(dict.fromkeys(tracks)), learning_consent=consent,
                  review_page_url=review_page_url)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    return [str(t.relative_to(dest)) for _, t in planned]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('dest')
    p.add_argument('--client-id', required=True)
    p.add_argument('--business-name')
    p.add_argument('--industry')
    p.add_argument('--tracks', nargs='+', default=['consumer'])
    p.add_argument('--consent', default='no-client-information')
    p.add_argument('--review-page-url')
    a = p.parse_args(argv)
    try:
        written = apply(a.dest, a.client_id, a.business_name, a.industry, a.tracks, a.consent, a.review_page_url)
    except ValueError as e:
        p.exit(2, f'{e}\n')
    print(json.dumps({'written': written}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
