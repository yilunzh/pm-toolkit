"""Validate engagement and workspace artifacts against shared schemas and check cross-references.

Standard library only. Implements the JSON Schema subset the shared schemas use:
type, const, enum, required, properties, items, minItems, minLength, pattern, $ref.

Usage:
  python3 validate_artifacts.py FILE [FILE ...]      validate files (schema chosen by file name)
  python3 validate_artifacts.py --folder ENGAGEMENT  validate every known artifact under a client
                                                     repo or working folder, then cross-check IDs
Exit code 0 = valid, 1 = problems found, 2 = usage error. Read-only: never edits artifacts.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SCHEMAS = Path(__file__).resolve().parent.parent / 'schemas'
ARTIFACTS = {
    'record.json': 'record', 'kpi-tree.json': 'kpi-tree', 'findings.json': 'findings',
    'benchmark.json': 'benchmark', 'vendors.json': 'vendors',
    'opportunities.json': 'opportunities', 'results.json': 'results',
}
TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool, 'null': type(None)}


def load_schema(name, cache={}):
    if name not in cache:
        cache[name] = json.loads((SCHEMAS / f'{name}.schema.json').read_text())
    return cache[name]


def resolve(ref, current):
    doc, _, pointer = ref.partition('#')
    schema = load_schema(doc) if doc else current
    for part in [p for p in pointer.split('/') if p]:
        schema = schema[part]
    return schema, (load_schema(doc) if doc else current)


def type_ok(value, expected):
    for t in (expected if isinstance(expected, list) else [expected]):
        if t == 'integer' and isinstance(value, int) and not isinstance(value, bool):
            return True
        if t == 'number' and isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        if t in TYPES and isinstance(value, TYPES[t]) and not (t != 'boolean' and isinstance(value, bool)):
            return True
    return False


def check(value, schema, root, path, errors):
    if '$ref' in schema:
        target, new_root = resolve(schema['$ref'], root)
        return check(value, target, new_root, path, errors)
    if 'type' in schema and not type_ok(value, schema['type']):
        errors.append(f'{path}: expected {schema["type"]}, got {type(value).__name__}')
        return
    if 'const' in schema and value != schema['const']:
        errors.append(f'{path}: must equal {schema["const"]!r}')
    if 'enum' in schema and value not in schema['enum']:
        errors.append(f'{path}: {value!r} not in {schema["enum"]}')
    if isinstance(value, str):
        if len(value) < schema.get('minLength', 0):
            errors.append(f'{path}: shorter than {schema["minLength"]}')
        if 'pattern' in schema and not re.search(schema['pattern'], value):
            errors.append(f'{path}: {value!r} does not match {schema["pattern"]}')
    if isinstance(value, dict):
        for key in schema.get('required', []):
            if key not in value:
                errors.append(f'{path}: missing required {key!r}')
        for key, sub in schema.get('properties', {}).items():
            if key in value:
                check(value[key], sub, root, f'{path}.{key}', errors)
    if isinstance(value, list):
        if len(value) < schema.get('minItems', 0):
            errors.append(f'{path}: needs at least {schema["minItems"]} item(s)')
        if 'items' in schema:
            for i, item in enumerate(value):
                check(item, schema['items'], root, f'{path}[{i}]', errors)


def validate_file(path):
    path = Path(path)
    name = ARTIFACTS.get(path.name)
    if not name:
        return None, [f'{path}: unknown artifact name (expected one of {sorted(ARTIFACTS)})']
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        return None, [f'{path}: cannot read JSON: {e}']
    errors = []
    schema = load_schema(name)
    check(data, schema, schema, path.name, errors)
    return data, errors


def ids(items, key='id'):
    found = [i.get(key) for i in items if isinstance(i, dict)]
    return found, {x for x in found if x}


def cross_check(docs):
    """Referential integrity across artifacts present in one engagement."""
    errors = []
    known = {}
    for name, field in [('findings', 'findings'), ('benchmark', 'patterns'), ('benchmark', 'competitors'),
                        ('vendors', 'options'), ('opportunities', 'opportunities'), ('results', 'results'),
                        ('kpi-tree', 'metrics')]:
        if name in docs:
            listed, unique = ids(docs[name].get(field, []))
            if len(listed) != len(unique):
                errors.append(f'{name}.{field}: duplicate ids')
            known[field] = unique

    def refs_exist(source, values, field, label):
        if field not in known:
            return
        for v in values:
            if v not in known[field]:
                errors.append(f'{source}: {label} {v} not found in {field}')

    for p in docs.get('benchmark', {}).get('patterns', []):
        refs_exist(f'benchmark {p.get("id")}', p.get('competitor_ids', []), 'competitors', 'competitor')
        if p.get('client_gap'):
            refs_exist(f'benchmark {p.get("id")}', [p['client_gap']], 'findings', 'finding')
    rec = (docs.get('vendors') or {}).get('recommendation')
    if rec:
        refs_exist('vendors.recommendation', [rec.get('option_id')], 'options', 'option')
    for o in docs.get('opportunities', {}).get('opportunities', []):
        links = o.get('links', {})
        if not any(links.get(k) for k in ('findings', 'patterns', 'vendors')):
            errors.append(f'opportunities {o.get("id")}: no linked finding, pattern or vendor evidence')
        refs_exist(f'opportunities {o.get("id")}', links.get('findings', []), 'findings', 'finding')
        refs_exist(f'opportunities {o.get("id")}', links.get('patterns', []), 'patterns', 'pattern')
        refs_exist(f'opportunities {o.get("id")}', links.get('vendors', []), 'options', 'vendor')
        refs_exist(f'opportunities {o.get("id")}', o.get('depends_on', []), 'opportunities', 'opportunity')
    for r in docs.get('results', {}).get('results', []):
        refs_exist(f'results {r.get("id")}', [r.get('opportunity_id')], 'opportunities', 'opportunity')
    metric_refs = [(f'findings {f.get("id")}', f.get('affected_metric')) for f in docs.get('findings', {}).get('findings', [])]
    metric_refs += [(f'opportunities {o.get("id")}', o.get('metric')) for o in docs.get('opportunities', {}).get('opportunities', [])]
    metric_refs += [(f'results {r.get("id")}', r.get('metric')) for r in docs.get('results', {}).get('results', [])]
    for source, m in metric_refs:
        if isinstance(m, str) and re.fullmatch(r'K-\d{3,}', m):
            refs_exist(source, [m], 'metrics', 'metric')
    for m in docs.get('kpi-tree', {}).get('metrics', []):
        if m.get('parent'):
            refs_exist(f'kpi-tree {m.get("id")}', [m['parent']], 'metrics', 'parent metric')
    return errors


def validate_folder(folder):
    folder = Path(folder)
    docs, errors, seen = {}, [], {}
    for path in sorted(folder.rglob('*.json')):
        if path.name not in ARTIFACTS or any(part.startswith('.') for part in path.relative_to(folder).parts):
            continue
        name = ARTIFACTS[path.name]
        if name in seen:
            errors.append(f'{path}: second {path.name} (also {seen[name]}); one per engagement')
            continue
        seen[name] = path
        data, errs = validate_file(path)
        errors += errs
        if data is not None and not errs:
            docs[name] = data
    if not seen:
        errors.append(f'{folder}: no pm-toolkit artifacts found')
    errors += cross_check(docs)
    return sorted(seen), errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='*')
    parser.add_argument('--folder')
    args = parser.parse_args(argv)
    if bool(args.files) == bool(args.folder):
        parser.error('give files or --folder, not both')
    if args.folder:
        checked, errors = validate_folder(args.folder)
    else:
        checked, errors = [], []
        for f in args.files:
            _, errs = validate_file(f)
            checked.append(f)
            errors += errs
    print(json.dumps({'checked': [str(c) for c in checked], 'valid': not errors, 'errors': errors}, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
