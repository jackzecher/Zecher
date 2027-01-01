"""Compact existing runs, or verify the deterministic outputs against that record."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def identity(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(root, seed):
    from experiment import CONTROLS
    path = root / str(seed)
    load = lambda name: json.loads((path/(name+'.json')).read_text())
    primary = load('primary')
    replay = load('replay')
    verify = load('verify')
    tag = {k: primary[k] for k in ('input_sha256', 'source_sha256', 'seed')}
    if replay['input_sha256'] != tag['input_sha256'] or replay['seed'] != seed:
        raise ValueError('replay identity')
    if primary['cover_sha256'] != verify['cover_sha256'] or (
            primary['cover_sha256'] != identity(path/'cover.npz')):
        raise ValueError('repeatability check')
    for name, digest in tag['source_sha256'].items():
        if digest != identity(HERE/name):
            raise ValueError(f'code changed: {name}')
    def check(data):
        if any(data[k] != v for k, v in tag.items()):
            raise ValueError('mixed runs')
        return {k: v for k, v in data.items() if k not in tag}
    record = dict(primary, replay=replay, repeat=check(verify))
    record['clocks'] = load('clocks')
    if (record['clocks']['cover_sha256'] != primary['cover_sha256'] or
            record['clocks']['observer_sha256'] != identity(HERE/'clocks.py')):
        raise ValueError('stale clock audit')
    pattern = record['pattern'] = load('pattern')
    if (pattern['cover_sha256'] != primary['cover_sha256'] or
            pattern['input_sha256'] != primary['input_sha256'] or
            pattern['seed'] != seed or pattern['code_sha256'] != identity(HERE/'pattern.py')):
        raise ValueError('stale mesh audit')
    controls = {}
    for name, settings in CONTROLS.items():
        data = check(load(name))
        if data['case'] != name or data['settings'] != vars(settings):
            raise ValueError('wrong sensitivity case')
        controls[name] = data
    record['controls'] = controls
    return record


def rows(record):
    variants = {k: record[k] for k in ('legacy', 'annual', 'primary')}
    variants.update({k: v['screens'] for k, v in record['controls'].items()})
    for key, result in variants.items():
        for dx in (20, 60):
            patch = result[f'grass{dx}']
            row = dict(seed=record['seed'], treatment=key, spacing_m=dx,
                       eligible_km2=result[f'eligible{dx}_km2'], grass_eq_km2=result[f'equivalent{dx}_km2'],
                       **{k: patch[k] for k in ('patches', 'km2', 'largest_km2', 'largest_four_neighbor_km2')})
            row.update({f'{k}_60': v for k, v in result['fractions'].items()})
            yield {k: f'{v:.8f}' if isinstance(v, float) else v for k, v in row.items()}


def assemble(root, dest, verify):
    table = []
    for seed in (281115, 321492):
        report = read(root, seed)
        table.extend(rows(report))
        file = dest/f'V1-{seed}.json'
        if verify:
            existing = json.loads(file.read_text())
            if existing['input_sha256'] != report['input_sha256'] or list(rows(existing)) != list(rows(report)):
                raise ValueError('regression comparison')
            for key in ('groups', 'history', 'controls', 'inclusive_b1'):
                if existing['clocks'][key] != report['clocks'][key]:
                    raise ValueError('clock comparison')
            if existing['pattern']['bands'] != report['pattern']['bands']:
                raise ValueError('mesh comparison')
        else:
            content = json.dumps(report, indent=1, allow_nan=False)+'\n'
            if len(content.encode()) > 184000:
                content = json.dumps(report, separators=(',', ':'), allow_nan=False)+'\n'
            if len(content.encode()) > 184000:
                raise ValueError('report exceeds its compact evidence budget')
            file.write_text(content)
    file = dest/'development.csv'
    if verify:
        with file.open(newline='') as f:
            real = list(csv.DictReader(f))
        check = [{k: str(v) for k, v in row.items()} for row in table]
        if real != check:
            raise ValueError('CSV regression')
    else:
        with file.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=table[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
    print(len(table), 'scale and treatment rows', 'verified' if verify else 'written')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('--verify', action='store_true')
    assemble(**vars(p.parse_args()))
