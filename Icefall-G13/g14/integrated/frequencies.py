"""Counts, logical missing-data bounds and exact intervals for the P1 roster."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import argparse,json
from scipy.stats import beta
from audit import digest,write
from observe_draw import ROSTER
from gauge import read

TITLES={'4':'Prominent peaks of different heights','167':'Gentle and steep patches',
        '5':'Gentle patch','19':'Steep patch','10':'Distinct catchments',
        '11':'Denser streams in wetter terrain','16':'Col reaching two streams',
        '25':'Recent and earlier failure areas','166':'Hectare of modeled grass',
        '166+167':'Modeled grass and mixed terrain'}
QUESTIONS=('whole','setting','given_setting')
MULTIPLE=len(TITLES)*len(QUESTIONS)

def observation(event=None,setting=None):
    # Legal states (setting, event): 00 10 11. An observed event implies
    # exposure. A known lack of exposure precludes a conditional event.
    options=[x for x in range(3) if (event is None or (x==2)==event) and
             (setting is None or (x>=1)==setting)]
    if not options:raise ValueError('event without exposure')
    return options

def present(x):
    return None if 2 in x and len(x)>1 else 2 in x

def both(a,b):
    if False in (a,b):return False
    if None in (a,b):return None
    return True

def classify(row):
    out={name:observation() for name in TITLES}
    x=row.get('summits')
    if x:
        q=x['results']['central']
        event=q['n']>=2 and q['range_m']>=50.
        if event!=q['different']:raise ArithmeticError('summit definition')
        out['4']=observation(event,x['max_m']>=150.)
    m=row.get('pair')
    grid=row.get('grid')
    if m and grid and m['survey']['clipped']==0 and grid['land_nodes_outside_b1']==0:
        p=m['survey']['original']
        if p!=grid['mixed']:raise ArithmeticError('raster identity')
        g=p['gentle']['largest_km2']>=1.
        t=p['steep']['largest_cells']>=3
        if (p['gentle_screen']=='PASS')!=g or (p['steep_screen']=='PASS')!=t:raise ValueError('cutoffs')
        out['5']=observation(g,p['gentle']['cells']>0)
        out['19']=observation(t,p['steep']['cells']>0)
        out['167']=observation(g and t,t)
    b=row.get('state')
    v=row.get('valleys')
    if b and v:
        if b['basins']['marine_exits']!=v['basins']['marine_exits'] or b['scars']!=v['scars']:
            raise ArithmeticError('state discrepancy')
    if b or v:
        n=(b or v)['basins']['marine_exits']['1.0']['n']
        out['10']=observation(n>=2,n>=1)
        h=(b or v)['scars']
        now=h['zero']['exposed_m2']>0
        prior=h['older']['2000']['exposed_m2']>0
        out['25']=observation(now and prior,now or prior)
    if v:
        t=v['saddles']
        out['16']=observation(t['counts']['8_50']['distinct']>0,t['eligible']>0)
        a,b=(v['climate'][k]['all'] for k in ['wetter','drier'])
        if a and b:
            wet,dry=a['channels']['8'],b['channels']['8']
            out['11']=observation(wet['km_per_km2']>dry['km_per_km2'],wet['edges']+dry['edges']>0)
    cover=row.get('cover')
    if cover and grid and grid['land_nodes_outside_b1']==0 and m and not m['survey']['clipped']:
        patch=cover['experiments']['mobile_wind']['grass60']
        out['166']=observation(patch['largest_km2']>=.01,cover['lowland_km2']>=.01)
    mix=present(out['167'])
    out['166+167']=observation(both(present(out['166']),mix),mix)
    return out

@lru_cache(None)
def exact(k,n,number=1):
    if n==0:return None
    if not 0<=k<=n:raise ValueError('count')
    tail=.025/number
    return (0. if not k else float(beta.ppf(tail,k,n-k+1)),
            1. if k==n else float(beta.isf(tail,k+1,n-k)))

def one(options,question):
    if question not in QUESTIONS:raise ValueError(question)
    def unit(x):
        return (int(x>=1) if question=='setting' else int(x==2),
                int(x>=1) if question=='given_setting' else 1)
    known=[next(iter(c)) for c in (set(map(unit,o)) for o in options) if len(c)==1]
    resolved=sum(v[1] for v in known)
    positives=sum(v[0] for v in known)
    pairs={tuple(map(sum,zip(*(unit(x) for x in states)))) for states in product(*options)}
    possible=[(k,n) for k,n in sorted(pairs) if n]
    result=dict(positive=positives,observed=resolved,unknown=len(options)-len(known),
                excluded=len(known)-resolved,empty_possible=(0,0) in pairs,
                known_rate=positives/resolved if resolved else None,
                bounds=None,marginal95=None,simultaneous95=None)
    if possible:
        def limits(number):
            intervals=[exact(k,n,number) for k,n in possible]
            return min(v[0] for v in intervals),max(v[1] for v in intervals)
        rates=[k/n for k,n in possible]
        result.update(bounds=(min(rates),max(rates)),marginal95=limits(1),simultaneous95=limits(MULTIPLE))
    return result

def summarize(rows):
    if set(rows)-set(ROSTER):raise ValueError('off roster')
    calls={}
    for s in ROSTER:
        r=rows.get(s,{})
        if r and r.get('seed')!=s:raise ValueError('seed mismatch')
        calls[s]=classify(r)
    scores={k:{q:one([c[k] for c in calls.values()],q) for q in QUESTIONS} for k in TITLES}
    return dict(roster=list(ROSTER),tests=MULTIPLE,labels=TITLES,calls=calls,results=scores)

def run(folder,out):
    rows={}
    sources={}
    for s in ROSTER:
        file=folder/f'{s}.json'
        if file.exists():
            rows[s]=read(file)
            sources[s]=digest(file)
    summary=summarize(rows)
    summary.update(files=sources,code=digest(Path(__file__)))
    write(out,summary)
    for k,r in summary['results'].items():
        def show(q):
            v=r[q]
            return (v['positive'],v['observed'],v['unknown'])
        print(k,TITLES[k],*(show(q) for q in QUESTIONS))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
