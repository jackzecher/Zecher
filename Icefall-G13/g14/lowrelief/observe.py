"""Rebuild local L1 aggregates from development records. Never runs formation."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np
import compare as c
import survey as s

ROOT=c.HERE.parents[1]
CONTROLS=ROOT/'validation/reference/benchmark/controls.npz'
LAB=c.GROUPS[0]


def names():
    return [*c.REFS,*(f'{label}-{seed}' for seed in s.SEEDS for label in LAB)]


def controls():
    with np.load(CONTROLS,allow_pickle=False) as ref:
        for key in c.REFS:
            meta=dict(stage_sha256=None,controls_sha256=s.digest(CONTROLS),
                      survey_sha256=s.digest(Path(s.__file__)))
            yield key,s.summarize(ref[key].astype(float),None,key,meta)


def validate(out):
    # Independent overlap with the first terrain survey, including empty lowlands.
    with (c.HERE.parent/'terraincheck/evidence/interiors.csv').open() as f:
        earlier={r['field']:r for r in csv.DictReader(f) if r['pitch_m']=='60' and r['blur_m']=='0'}
    for name in names():
        role,_,suffix=name.partition('-')
        data=c.read(out/(name+'.json'),role,int(suffix) if suffix else None)
        row=earlier[name]
        s.verify(data['context']['inset']==int(row['lowland_cells']) and
                 data['context']['inset_wide']==int(row['cells_240']),f'inset disagreement {name}')
        if role in LAB:
            prior=json.loads((c.HERE.parent/'fabric/evidence'/(name+'.json')).read_text())
            s.verify(data['meta']['stage_sha256']==prior['stages'][-1]['sha256'] and
                     data['surface_sha256']==prior['final']['elevation_sha256'],
                     f'wrong upstream island {name}')
    for key,recomputed in controls():
        s.verify(recomputed==c.read(out/f'{key}.json',key),f'B1 changed {key}')


def build(out,g13,f1):
    for key,row in controls():
        s.save(out/f'{key}.json',row)
    for seed in s.SEEDS:
        for label,folder in zip(LAB,(g13,f1)):
            z,wet,meta=s.sample(ROOT,seed,folder/str(seed)/'stage6.npz')
            meta['survey_sha256']=s.digest(Path(s.__file__))
            s.save(out/f'{label}-{seed}.json',s.summarize(z,wet,label,meta))
    validate(out)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('g13',type=Path)
    cli.add_argument('f1',type=Path)
    args=cli.parse_args()
    build(args.out,args.g13,args.f1)
    print('Validated',len(names()),'local reports')
