"""Score and rank backlog items with RICE, CD3 or ICE from a CSV. Standard library only.

    python3 prioritize.py items.csv --method rice [--json]

Columns: rice -> name,reach,impact,confidence,effort; cd3 -> name,cost_of_delay,duration;
ice -> name,impact,confidence,ease. Rows with missing or non-positive divisors are reported, not scored.
"""
import argparse
import csv
import json
import sys

METHODS = {
    'rice': (['reach', 'impact', 'confidence', 'effort'], lambda r: r['reach'] * r['impact'] * r['confidence'] / r['effort'], 'effort'),
    'cd3': (['cost_of_delay', 'duration'], lambda r: r['cost_of_delay'] / r['duration'], 'duration'),
    'ice': (['impact', 'confidence', 'ease'], lambda r: r['impact'] * r['confidence'] * r['ease'], None),
}


def score(rows, method):
    fields, formula, divisor = METHODS[method]
    scored, rejected = [], []
    for row in rows:
        name = (row.get('name') or '').strip()
        try:
            values = {f: float(row[f]) for f in fields}
        except (KeyError, TypeError, ValueError):
            rejected.append({'name': name, 'reason': f'needs numeric {", ".join(fields)}'})
            continue
        if divisor and values[divisor] <= 0:
            rejected.append({'name': name, 'reason': f'{divisor} must be positive'})
            continue
        scored.append({'name': name, **values, 'score': round(formula(values), 4)})
    scored.sort(key=lambda r: (-r['score'], r['name']))
    for rank, row in enumerate(scored, 1):
        row['rank'] = rank
    return scored, rejected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('csv')
    parser.add_argument('--method', choices=sorted(METHODS), default='rice')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    with open(args.csv, newline='') as f:
        scored, rejected = score(list(csv.DictReader(f)), args.method)
    if args.json:
        print(json.dumps({'method': args.method, 'ranked': scored, 'rejected': rejected}, indent=2))
    else:
        fields = METHODS[args.method][0]
        print('rank | name | ' + ' | '.join(fields) + ' | score')
        for r in scored:
            print(f"{r['rank']} | {r['name']} | " + ' | '.join(f'{r[f]:g}' for f in fields) + f" | {r['score']:g}")
        for r in rejected:
            print(f"not scored: {r['name']}: {r['reason']}", file=sys.stderr)
    return 1 if rejected and not scored else 0


if __name__ == '__main__':
    sys.exit(main())
