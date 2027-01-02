"""L1d. Apply the fixed common-support lowland comparison to the three-repair histories."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import compare as c
import island_match as im
import islands
import records
import replay
import survey as s

# Pin role and input only on receipt. Empty or omitted roles are recorded explicitly.
ARMS=('triple','triple05','triple02','triplehalf','tripleround')
ALL=records.TRIAL+ARMS
CAUSE={
    'standard':'original', 'water':'lake transport', 'rounding':'original alternate build',
    'triple':'three repairs', 'triple05':'three repairs at 0.5', 'triple02':'three repairs at 0.2',
    'triplehalf':'three repairs at half step', 'tripleround':'three repairs alternate build'}
FILES=('roles.csv','area.csv','slopes.csv','plane.csv','contrasts.csv')


def schedules(root,seed):
    jobs=[]
    missing=[]
    for arm in ALL:
        folder='L1' if arm in records.TRIAL else 'L1d'
        path=root/folder/f'{arm}-{seed}.json'
        if path.exists():
            jobs.append((arm,folder,1730 if arm=='triplehalf' else 865))
        else:
            s.verify(folder=='L1d',f'baseline missing {arm}')
            missing.append(arm)
    replay.models(root,seed,[jobs])
    histories={}
    roster=[]
    for arm,folder,_ in jobs:
        data=histories[arm]=c.read(root/folder/f'{arm}-{seed}.json',arm,seed)
        m=data['meta']
        roster.append(dict(seed=seed,arm=arm,change=CAUSE[arm],available=True,steps=m['step'],
                           stage_sha256=m['stage_sha256'],surface_sha256=data['surface_sha256']))
    for arm in missing:
        roster.append(dict(seed=seed,arm=arm,change=CAUSE[arm],available=False))
    return histories,roster


def changes(values):
    """For one matched statistic, retain exact differences and detect a strict interior extremum."""
    top=values.get('triple')
    out={}
    for arm in ALL:
        if arm=='triple':
            continue
        v=values.get(arm)
        out[arm+'_minus_triple']=v-top if v is not None and top is not None else None
    middle=values.get('triple05')
    last=values.get('triple02')
    if None not in (top,middle,last):
        out['nonmonotone']=bool(middle<min(top,last) or middle>max(top,last))
    else:
        out['nonmonotone']=None
    return out


def contrasts(rows):
    first=rows[0]
    for key in ('gentle','d20_90','ramps','tv','mean_tv'):
        sample={r['field']:r[key] for r in rows if key in r}
        head={k:first[k] for k in ('seed','reference','minimum','overlap')}
        yield dict(**head,measure=key,ref=first.get(key),triple=sample.get('triple'),
                   **changes(sample))


def compare(raw,out):
    out.mkdir(parents=True,exist_ok=True)
    old=json.loads((raw/'real-islands.json').read_bytes())['real']
    reference={}
    for name in islands.AREAS:
        source=raw/'L1c'/(name.replace(' ','')+'.json')
        r,_=im.island(source,name,old[name])
        s.verify(not r.get('error') and r['near_gap']==0 and not r['border_occupied'],
                 f'reference missing, truncated or uncertain {name}')
        reference[name]=r
    roster,full,slopes,plane,delta=[],[],[],[],[]
    for seed in s.SEEDS:
        histories,rows=schedules(raw,seed)
        roster.extend(rows)
        for arm,data in histories.items():
            full.extend(c.summary(f'{arm}-{seed}',data))
        for name,data in reference.items():
            fields={name:data,**histories}
            for k in (1,50):
                entries=list(c.match(seed,fields,name,'native','parent',k))
                slopes.extend(entries)
                delta.extend(contrasts(entries))
                plane.extend(c.match(seed,fields,name,'native','plane',k))
    for name,rows in zip(FILES,(roster,full,slopes,plane,delta),strict=True):
        c.write(out/name,rows)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('inputs',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    compare(args.inputs,args.out)
