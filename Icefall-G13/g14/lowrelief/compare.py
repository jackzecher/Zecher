#!/usr/bin/env python3
"""L1 matched estimates. Input reports from survey.py. No simulation or acceptance tests."""
from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import csv
import json
import re

import numpy as np

import survey as s

HERE = Path(__file__).resolve().parent
REFS = ('Haast', 'Milford', 'Doubtful', 'Clinton')
GROUPS = (('G13', 'F1'), ('standard', 'water'))
BANDS = ('d0_2','d2_4','d4_6','d6_8','d8_12','d12_20','d20_90')
PITCH = {'native':60, 'plateau_out':60, 'coarse':120}


def count(x):
    return type(x) is int and 0 <= x <= 384**2


def read(path, role, seed=None):
    data = json.loads(path.read_text())
    s.verify(data['name']==role and data['meta'].get('seed')==seed and data['protocol']=='L1',
             f'run identity {path}')
    s.verify(data['meta']['survey_sha256']==s.digest(Path(s.__file__)), f'observer changed {path}')
    for case in s.LABELS:
        for name,row in data[case].items():
            s.verify(re.fullmatch('[0-3][0-3][0-2]',name), 'context key')
            s.verify(len(row['n'])==7 and all(map(count,row['n'])), 'bad counts')
            n = sum(row['n'])
            m = int(row['blocks'],16)
            s.verify(0 < m < 2**256 and m.bit_count() <= n, 'block count')
            if case=='native':
                for b,(number,total,blocks) in row['plane'].items():
                    s.verify(b in ('2','3','4') and count(number) and 0<number<=row['n'][int(b)],
                             'plane sample size')
                    s.verify(np.isfinite(total) and total>=0 and int(blocks,16)>0
                             and not (int(blocks,16)&~m), 'bad plane data')
        s.verify(total_cells(data,case) <= (20160//PITCH[case])**2, 'too many cells')
    s.verify(total_cells(data,'plateau_out')<=total_cells(data,'native')<=sum(data['context']['counts']),
             'inconsistent sample sizes')
    return data


def total_cells(data, case):
    return sum(sum(v['n']) for v in data[case].values())


def write(path, rows):
    keys = dict.fromkeys(k for row in rows for k in row)
    with path.open('x',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,keys,lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v
                             for k,v in row.items()})


def summary(label, data):
    for sample in ('context','dry'):
        if sample not in data:
            continue
        row = data[sample]
        n = row['counts']
        gentle = sum(n[:4])
        yield dict(field=label, sample=sample, cells=sum(n), area_km2=sum(n)*.0036,
                   **dict(zip(BANDS,n)), gentle_km2=gentle*.0036, largest_km2=row['largest']*.0036,
                   wide_km2=row['wide']*.0036, wide_share=row['wide']/gentle if gentle else None,
                   inset_gentle_km2=row['inset']*.0036, inset_wide_km2=row['inset_wide']*.0036,
                   matching_pool=total_cells(data,'native') if sample=='context' else None,
                   plateau_excluded=(total_cells(data,'native')-total_cells(data,'plateau_out'))
                   if sample=='context' else None)


@dataclass
class Sector:
    n:int = 0
    total:object = 0.
    bits:int = 0

    def add(self, n, total, bits):
        self.n += n
        self.total = self.total + total
        self.bits |= int(bits,16)


def sectors(data, case, mode):
    groups = defaultdict(Sector)
    for key,row in data[case].items():
        if mode=='plane':
            for band, (n,total,blocks) in row['plane'].items():
                groups[key+band].add(n, total, blocks)
        else:
            k = key if mode=='parent' else key[:1] if mode=='elevation' else 'pool'
            groups[k].add(sum(row['n']), np.asarray(row['n'],float), row['blocks'])
    return groups


def overlap(inputs, minimum):
    """Share one weight vector over every field including the reference."""
    totals={name:sum(v.n for v in strata.values()) for name,strata in inputs.items()}
    same = set.intersection(*(set(r) for r in inputs.values()))
    kept = sorted(k for k in same if all(r[k].n>=minimum for r in inputs.values()))
    w = np.array([min(r[k].n/totals[name] for name,r in inputs.items()) for k in kept])
    return totals, kept, w


def rates(hist):
    return dict(zip(BANDS,hist), gentle=sum(hist[:4]), ramps=sum(hist[2:5]))


def distance(x,y):
    return np.abs(x-y).sum(axis=-1)/2


def match(seed, fields, ref, case, mode, minimum):
    strata = {key:sectors(v,case,mode) for key,v in fields.items()}
    totals, ids, w = overlap(strata,minimum)
    source = dict(seed=seed, reference=ref, case=case, mode=mode, minimum=minimum,
                  strata=len(ids), overlap=w.sum())
    if len(w):
        w /= w.sum()
        local = {key:np.array([v[j].total/v[j].n for j in ids]) for key,v in strata.items()}
        result = {key:w @ values for key,values in local.items()}
    for key,v in strata.items():
        bits = 0
        for j in ids:
            bits |= v[j].bits
        n = sum(v[j].n for j in ids)
        line = dict(**source,field=key,pool=totals[key],cells=n,area_km2=n*(PITCH[case]*.001)**2,
                    blocks=bits.bit_count(),fraction=n/totals[key] if totals[key] else None)
        if len(w):
            out = result[key]
            if mode=='plane':
                line.update(mean_rms_m=out)
            else:
                s.verify(abs(out.sum()-1)<1e-10, 'bad weights')
                line.update(rates(out))
                if key!=ref:
                    line.update(tv=distance(out,result[ref]),
                                mean_tv=w @ distance(local[key],local[ref]))
        yield line


def paired(seed, reports):
    opp = []
    for ref in REFS:
        fields = {ref:reports[ref]}
        fields.update({role:v for role,v in reports.items() if role not in REFS})
        for case in s.LABELS:
            modes = ('pool','elevation','parent','plane') if case=='native' else ('parent',)
            for mode in modes:
                for minimum in ((1,50) if mode in ('parent','plane') else (1,)):
                    opp.extend(match(seed,fields,ref,case,mode,minimum))
    return opp


def main(base, out, trial=None):
    out.mkdir(parents=True, exist_ok=True)
    controls = {r:read(base/f'{r}.json',r) for r in REFS}
    full = [r for key,data in controls.items() for r in summary(key,data)]
    for folder,roles in zip((base,trial),GROUPS):
        if not folder:
            continue
        rows = []
        for seed in s.SEEDS:
            fields = dict(controls)
            labels = roles
            if folder==trial and (folder/f'rounding-{seed}.json').exists():
                labels=roles+('rounding',)
            for label in labels:
                key = f'{label}-{seed}'
                fields[label]=read(folder/f'{key}.json', label, seed)
                full.extend(summary(key, fields[label]))
            rows.extend(paired(seed,fields))
        write(out/(roles[1]+'-slopes.csv'),[r for r in rows if r['mode']!='plane'])
        write(out/(roles[1]+'-plane.csv'),[r for r in rows if r['mode']=='plane'])
    write(out/'area.csv',full)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('summaries',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--trial',type=Path)
    args=cli.parse_args()
    main(args.summaries,args.out,args.trial)
