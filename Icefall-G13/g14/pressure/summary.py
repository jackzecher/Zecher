"""Reconstruct both ice-sediment screens, retaining each original step and location."""
import csv,gzip,json,sys
from pathlib import Path
import numpy as np


def stats(key,d):
    model,terrain,seed,option=key.split('-')
    r=d['trace']
    assert len(r)==51 and r[-1]['t']==-22000 and sum(a['dt_yr'] for a in r)==38000
    assert d['seed']==int(seed) and d['variant']==option
    assert option!='original' or d['verified_arrays']==41
    def add(k):return sum(a[k] for a in r)
    moved=add('fresh_waterborne_m3')
    low=min(r,key=lambda a:a['lowest_excavated']['rock_m'])
    most=max(r,key=lambda a:a['most_wear']['wear_m'])
    a=dict(model=model,terrain=terrain,seed=seed,option=option,arrays=d.get('verified_arrays',''),
           demand_Mm3=add('demand_m3')/1.e6,legacy_allowed_Mm3=add('allowed_m3')/1.e6,
           removed_Mm3=sum(x['all']['ice_bedrock_m3']+x['all']['ice_cover_m3'] for x in r)/1.e6,
           fresh_Mm3=moved/1.e6,export_Mm3=add('export_m3')/1.e6,
           min_excavated_m=low['lowest_excavated']['rock_m'],year_at_min=low['t'],id_at_min=low['lowest_excavated']['id'],
           max_wear_m=most['most_wear']['wear_m'],year_at_max=most['t'],id_at_max=most['most_wear']['id'],
           final_500m_floor_m=d['floor_m'],max_solid_error_m3=max(abs(b['solid_error_m3']) for b in r),
           ice_max_km2=max(b['ice_km2'] for b in r),maximum_m3s=max(b['max_runoff_m3s'] for b in r))
    for region in ('all','circle'):
        for k in r[0][region]:
            if k.endswith('_m3'):a[region+'_'+k]=sum(b[region][k] for b in r)
    tests={}
    for k in r[0]['audit']:
        v=np.sum([b['audit'][k] for b in r],axis=0)
        if k.startswith('free_'):
            tests[k]=float(v/moved)
        else:
            tests[k+'_adverse']=v[0]/moved
            tests[k+'_adverse_or_work']=v[1]/moved
            tests[k+'_lift_J']=v[2]
            tests[k+'_unfunded_J']=v[3]
    a.update(tests)
    return a


def build(case,where,out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for terrain in ['G13','F1']:
        for seed in ['281115','321492']:
            for option in ['original','hydraulic','pure','air']:
                key=f'{terrain}-{seed}-{option}'
                p=where/key/'stage5.json'
                d=json.loads(p.read_bytes())
                rows.append(stats(case+'-'+key,d))
                (out/(key+'.json.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
    with (out/'table.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def verify(b1,b2):
    for d in ['G13-281115','G13-321492','F1-281115','F1-321492']:
        p=d+'-original/stage5.json'
        left,right=[json.loads((s/p).read_bytes()) for s in [b1,b2]]
        for r in right['trace']:
            for k in list(r['audit']):
                if k.startswith('free_'):del r['audit'][k]
        for a in (left,right):del a['seconds']
        if left!=right:raise ValueError(d+' control divergence')


if __name__=='__main__':
    b1,b2,d1,d2=map(Path,sys.argv[1:])
    verify(b1,b2)
    build('B1',b1,d1)
    build('B2',b2,d2)
