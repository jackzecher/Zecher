"""Independent tabulation of an external survey. Accept data tables, never code."""
from pathlib import Path
import argparse,csv,json
from collections import Counter
import numpy as np
from audit import write,digest

def read(path):
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    d={x['id']:x for x in rows}
    if len(rows)!=len(d) or len(d)!=249:raise ValueError('duplicate or incomplete frame')
    return d

def yes(x):
    if x not in ('0','1'):raise ValueError('flag')
    return x=='1'

def quantile(vals):
    a=np.array(list(vals),float)
    if not a.size:return None
    if not np.isfinite(a).all():raise ValueError('invalid data')
    return np.quantile(a,[.1,.5,.9])

def mixed(r,prefix=''):
    g=float(r[prefix+'gentle_km2'])
    s=int(r[prefix+'steep_cells'])
    if min(g,s)<0:raise ValueError('negative')
    return g>=1 and s>=3

def lidar(tiles):
    if len(set(r['tile'] for r in tiles))!=40 or len(tiles)!=40:raise ValueError('tile list')
    keep=[r for r in tiles if r['km2']>=5]
    pieces=[p for r in keep for p in r['pieces']]
    def confusion(i,t):
        a,b=np.array(pieces)[:,i:i+2].T>=t
        return dict(both=(a&b).sum(),only_lidar=(a&~b).sum(),only_surface=(~a&b).sum(),
                    neither=(~a&~b).sum(),tile_errors=sum(any((p[i]>=t)!=(p[i+1]>=t)
                    for p in r['pieces']) for r in keep))
    def size(key):
        ratio=[r['glo'][key]/r['lidar'][key] for r in keep if r['lidar'][key]>0]
        return dict(eligible=len(ratio),ratio=quantile(ratio))
    cells=np.array([r['cells'] for r in keep])
    if cells.shape!=(len(keep),6) or cells.min()<0:raise ValueError('cell table')
    def agreement(i):
        a,b,c=cells[:,i:i+3].sum(0)
        return dict(both=a,only_lidar=b,only_surface=c,iou=a/(a+b+c))
    return dict(tiles=len(tiles),usable=len(keep),median_height_residual_m=quantile(r['canopy'] for r in keep),
                gentle_cells=agreement(0),steep_cells=agreement(3),
                with_pieces=sum(bool(r['pieces']) for r in keep),pieces=len(pieces),
                gentle=confusion(0,1.),steep=confusion(2,3),gentle_size=size('gentle'),steep_size=size('steep'))

def record(d,h,geo):
    for k in ('coast','lat','lon','area','state'):
        if d[k]!=h[k]:raise ValueError((d['id'],k))
    if (d['coast']!=geo['coast'] or float(d['lat'])!=geo['lat'] or float(d['lon'])!=geo['lon']
        or float(d['area'])!=round(geo['area'],1) or not 75<=geo['area']<=500):
        raise ValueError('roster mismatch '+d['id'])
    g=float(d['gentle_km2'])
    cells=round(g/.0036)
    if abs(g-cells*.0036)>.0005001 or (g>=1)!=(cells>=278):raise ValueError('rounded patch')
    gentle=g>=1
    steep=int(d['steep_cells'])>=3
    top=float(h['top_60m'])
    if float(d['top'])!=top:raise ValueError('inconsistent height')
    n=int(h['peaks_150_60m'])
    span=float(h['spread_60m']) if h['spread_60m'] else None
    if (n>=2)!=(span is not None):raise ValueError('peak range')
    different=n>=2 and span>=50
    if different!=yes(h['yes_150_50']):raise ValueError('flag mismatch')
    high=yes(h['yes_160_70'])
    low=yes(h['yes_140_30'])
    if high>different or different>low:raise ValueError('nested thresholds')
    # A rounded drop of 150 can be on either side of the true threshold.
    table=[tuple(map(int,x.split('/'))) for x in h['height/prominence_60m_ge100'].split()]
    if not sum(p>150 for z,p in table)<=n<=sum(p>=150 for z,p in table):raise ValueError('count')
    land=float(d['land_km2'])
    dry=land-float(d['lake_km2'])
    if dry<=0 or g>float(d['gentle_all'])+.006:raise ValueError('area')
    return dict(region=d['coast'],state=d['state'],area=geo['area'],land=land,top=top,
           exposed=top>=150,peaks=n,paired=different,strict=high,loose=low,span=span,
           four=yes(h['yes_four']),fine=yes(h['yes_30m']),gentle=gentle,steep=steep,both=gentle and steep,
           joint=gentle and steep and different,g_km2=g,g_share=float(d['gentle_all'])/dry,
           steep_cells=int(d['steep_cells']),density=100*n/land,
           near_threshold=any(p==150 for z,p in table))

def counts(rows):
    good=[x for x in rows if x['state']=='ok']
    n=len(good)
    missing=len(rows)-n
    q={k:sum(x[k] for x in good) for k in ('gentle','steep','both','exposed','paired','joint',
                                             'strict','loose','four','fine','near_threshold')}
    limits={k:[q[k]/len(rows),(q[k]+missing)/len(rows)] for k in ('gentle','steep','both','paired','joint')}
    abundance={k:quantile(x[k] for x in good if x[k] is not None) for k in
               ('land','top','peaks','density','span','g_km2','g_share','steep_cells')}
    return dict(total=len(rows),ok=n,missing=missing,reasons=Counter(x['state'] for x in rows),
                totals=q,all_case_bounds=limits,quantiles=abundance,
                changed_at_30=sum(x['paired']!=x['fine'] for x in good),
                changed_four=sum(x['paired']!=x['four'] for x in good))

def run(inputs,out):
    files=['roster_249.json','real_islands_249.csv','real_islands_249_v2.csv','peaks_249.csv','lidar_check_40.json']
    a,b,c,d,e=[inputs/q for q in files]
    ref=json.loads(a.read_text())
    roster={x['id']:x for x in ref}
    old,land,hills=map(read,(b,c,d))
    if not(len(ref)==249 and roster.keys()==old.keys()==land.keys()==hills.keys()):raise ValueError('frame')
    pairs={i:record(land[i],hills[i],roster[i]) for i in roster}
    ok=[i for i in pairs if pairs[i]['state']=='ok']
    whole=list(pairs.values())
    groups={k:counts([x for x in whole if x['region']==k]) for k in sorted({x['region'] for x in whole})}
    for i in roster:
        if any(land[i][k]!=old[i][k] for k in land[i] if k.startswith('first_')):
            raise ValueError('inconsistent first pass')
    earlier=dict(states=Counter((r['first_state']+' to '+r['state']) for r in land.values()),
        first_both_including_unknown=sum(mixed(r,'first_') for r in land.values()),
        first_both_on_current_ok=sum(mixed(land[i],'first_') for i in ok),
        first_to_last_changes_on_ok=sum(mixed(land[i],'first_')!=mixed(land[i]) for i in ok),
        previous_to_v2_changes=sum(mixed(land[i])!=mixed(old[i]) for i in roster),
        previous_to_v2_states=sum(land[i]['state']!=old[i]['state'] for i in roster),
        previous_to_v2_gentle=sum(land[i]['gentle_km2']!=old[i]['gentle_km2'] for i in roster))
    tall=[pairs[i] for i in ok if 1000<=pairs[i]['top']<=2000]
    group=[r for r in tall if 75<=r['area']<=250]
    result=dict(files={f:digest(inputs/f) for f in files},overall=counts(whole),regions=groups,
                tall_resolved=counts(tall),overlap_resolved=counts(group),earlier=earlier,
                detection=lidar(json.loads(e.read_text())))
    write(out,result)
    for k in ('overall','tall_resolved','overlap_resolved'):
        print(k,result[k]['ok'],result[k]['totals'])
    print(earlier,result['detection'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('inputs',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
