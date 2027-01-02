"""Assemble one compact archive. Files stay separate from the original reports."""
from argparse import ArgumentParser
import csv
import json
import math
from pathlib import Path

from verify import ARMS, SEEDS, TABLES, check, validate


def scalar(v):
    if type(v) is float:
        check(math.isfinite(v), 'nonfinite output')
        return f'{v:.11g}'
    check(v is None or type(v) in (int,str), 'invalid cell')
    return v


def main(raw, out):
    tables = {k: [] for k in TABLES}
    proof = {}
    for seed in SEEDS:
        for arm in ARMS:
            key = f'{arm}-{seed}'
            record = json.loads((raw/(key+'.json')).read_bytes())
            check(record['seed'] == seed and record['arm'] == arm, 'identity')
            extras = json.loads((raw/(key+'-sensitivity.json')).read_bytes())
            check(extras['seed'] == seed and extras['arm'] == arm, 'sensitivity identity')
            check(record['tables'].keys().isdisjoint(extras['tables']), 'duplicate table')
            record['tables'].update(extras['tables'])
            check(record['tables'].keys() == tables.keys(), 'missing table')
            for name, rows in record['tables'].items():
                for row in rows:
                    tables[name].append(dict(seed=seed, arm=arm, **{k:scalar(v) for k,v in row.items()}))
            proof[key] = record['proof']
    out.mkdir(parents=True,exist_ok=False)
    with (out/'archive.json').open('x') as f:
        json.dump(proof,f,indent=1,allow_nan=False)
        f.write('\n')
    for name, rows in tables.items():
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with (out/(name+'.csv')).open('x', newline='') as f:
            writer = csv.DictWriter(f,fieldnames=keys,lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    validate(out)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('raw',type=Path)
    cli.add_argument('out',type=Path)
    main(**vars(cli.parse_args()))
