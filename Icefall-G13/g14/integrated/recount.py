"""Second pass over the frozen survey packets without importing the observers or scorer.

Check peak heights, area in whole cells, precipitation-sector densities, and
individual col records. This does not independently validate detection on real
terrain. Derive all uncertainty envelopes from finite binomial sums.
"""
import argparse,json,hashlib,math
from pathlib import Path
from functools import lru_cache

ids=(67522974,987628098,479094126,443250569,926909753,339434402)
questions=('4','167','5','19','10','11','16','25','166','166+167')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def close(a,b):
    assert math.isclose(a,b,abs_tol=2.e-12,rel_tol=2.e-12),(a,b)

def records(r):
    # 0 no setting, 1 absent within a setting, 2 present
    values={q:[0,1,2] for q in questions}
    def add(q,setting,event):
        assert setting or not event
        values[q]=[int(setting)+int(event)]
    if 'summits' in r:
        m=r['summits']
        heights=sorted(m['results']['central']['heights_m'])
        assert len(heights)==m['results']['central']['n']
        add('4',m['max_m']>=150,len(heights)>1 and heights[-1]-heights[0]>=50)
    if ('grid' in r and 'pair' in r and not r['grid']['land_nodes_outside_b1']
            and not r['pair']['survey']['clipped']):
        m=r['grid']['mixed']
        assert m==r['pair']['survey']['original']
        g=m['gentle'];t=m['steep']
        for band in (g,t):
            close(band['largest_km2'],band['largest_cells']*36/10000)
        good=g['largest_cells']>=278
        steep=t['largest_cells']>=3
        add('5',g['cells']>0,good)
        add('19',t['cells']>0,steep)
        add('167',steep,good and steep)
        if 'cover' in r:
            c=r['cover']
            area=c['experiments']['mobile_wind']['grass60']['largest_km2']
            count=round(area/.0036)
            close(area,.0036*count)
            add('166',c['lowland_km2']>=.01,count>=3)
    if values['167']==[2]:
        values['166+167']=sorted(set(max(1,j) for j in values['166']))
    elif 2 not in values['167']:values['166+167']=[0]
    elif 2 not in values['166']:values['166+167']=[0,1]
    v=r.get('valleys')
    b=v or r.get('state')
    if b:
        exits=b['basins']['marine_exits']['1.0']['n']
        add('10',exits>0,exits>1)
        scars=b['scars']
        ages=sum(s['exposed_m2']>0 for s in (scars['zero'],scars['older']['2000']))
        add('25',ages>0,ages==2)
    if v:
        chosen=set()
        twins=set()
        for s in v['saddles']['records']:
            if not (s['exposed'] and s['visible_ring'] and s['kind']=='saddle'):continue
            chosen.add(s['col'])
            assert len(s['arms'])==2
            if all('8_50' in a['first'] for a in s['arms']):
                for a in s['arms']:
                    part=a['first']['8_50']
                    assert part['drop_m']>=50 and part['q_ls']>=8
                twins.add(s['col'])
        assert len(chosen)==v['saddles']['eligible']
        assert len(twins)==v['saddles']['counts']['8_50']['distinct']
        add('16',bool(chosen),bool(twins))
        areas=[v['climate'][k]['all'] for k in ('wetter','drier')]
        if all(areas):
            wet,dry=[p['channels']['8']['length_km'] for p in areas]
            for p,length in zip(areas,(wet,dry),strict=True):
                close(length/p['area_km2'],p['channels']['8']['km_per_km2'])
            add('11',wet+dry>0,wet*areas[1]['area_km2']>dry*areas[0]['area_km2'])
    assert values==r['classification'],(r['seed'],values,r['classification'])
    return values

@lru_cache(None)
def lower(k,n,family):
    if k==0:return 0.
    lo,hi=0.,1.
    for _ in range(70):
        p=(lo+hi)*.5
        if sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))<.025/family:
            lo=p
        else:hi=p
    return (lo+hi)*.5

def verify(calls,mode,ref):
    transform={'whole':[(0,1),(0,1),(1,1)],'setting':[(0,1),(1,1),(1,1)],
               'given_setting':[(0,0),(0,1),(1,1)]}[mode]
    k=n=missing=excluded=0
    states={(0,0)}
    for x in calls:
        changes={transform[j] for j in x}
        states={(a+c,b+d) for a,b in states for c,d in changes}
        if len(changes)>1:
            missing+=1
        else:
            (a,b),=changes
            k+=a;n+=b;excluded+=1-b
    assert [k,n,missing,excluded]==[ref[x] for x in ('positive','observed','unknown','excluded')]
    assert ref['empty_possible']==((0,0) in states)
    if n:close(ref['known_rate'],k/n)
    else:assert ref['known_rate'] is None
    possible=[(i,j) for i,j in states if j]
    pairs=[(i/j,i/j) for i,j in possible]
    for key,m in [('bounds',0),('marginal95',1),('simultaneous95',30)]:
        if not possible:
            assert ref[key] is None
            continue
        if m:pairs=[(lower(i,j,m),1-lower(j-i,j,m)) for i,j in possible]
        close(ref[key][0],min(a for a,b in pairs))
        close(ref[key][1],max(b for a,b in pairs))

def recount(root,summary):
    read=lambda p:json.loads(p.read_text())
    a=read(summary)
    assert a['roster']==list(ids) and a['tests']==30
    calls={}
    files={}
    for s in ids:
        f=root/f'{s}.json'
        if f.exists():
            r=read(f)
            assert r['seed']==s
            calls[str(s)]=records(r)
            files[str(s)]=sha(f)
        else:
            calls[str(s)]={q:[0,1,2] for q in questions}
    assert calls==a['calls'] and files==a['files']
    for q in questions:
        for mode in ('whole','setting','given_setting'):
            verify([v[q] for v in calls.values()],mode,a['results'][q][mode])
    print('Recount agrees',len(files),'available packets, 30 sets of limits',sha(summary))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('summary',type=Path)
    args=parser.parse_args()
    recount(**vars(args))
