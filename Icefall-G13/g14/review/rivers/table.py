"""Markdown tables from real.json and ours.json.  table.py FOLDER [ladder]"""
import json,sys,numpy as np
from pathlib import Path
P=Path(sys.argv[1]);R=json.load(open(P/'real.json'))['squares'];O=json.load(open(P/'ours.json'));CELL={20:18.5,5:4.6,2:1.8,1:1}
def get(q,k):
    if k.startswith('fall:'):                    # falls per km on streams of one steepness class, pooled
        _,h,c=k.split(':');c=q.get('reach_'+c,{});return (c.get('falls'+h,0.),c.get('km',0.))
    return q.get(k)
def real(kind,k,m=1):
    X=[q for q in R if q['kind']==kind and q['cell_m']==CELL[m]]
    if k.startswith('rough:'):return None if m!=1 else spread([q['rough_m'][k[6:]+' m'] for q in X if 'rough_m' in q])
    if k.startswith('fall:'):a=[get(q,k) for q in X];return (sum(x[0] for x in a)/max(1e-9,sum(x[1] for x in a)),None,None)
    return spread([q[k] for q in X if q.get(k) is not None])
spread=lambda v:spread_([x for x in v if x==x])
spread_=lambda v:(float(np.mean(v)),float(np.percentile(v,10)),float(np.percentile(v,90))) if len(v)>=3 else None
def ours(kind,k,**want):
    out=[]
    for n,r in O.items():
        if r['kind']!=kind or any(r[a]!=b for a,b in want.items()):continue
        if k.startswith('rough:'):out.append(r['rough_m'][k[6:]+' m']);continue
        v=get(r['counts'],k)
        if k.startswith('fall:'):
            if v[1]>0:out.append(v[0]/v[1])
        elif v is not None:out.append(v)
    return out
g=lambda v:'0' if abs(v)<5e-4 else ('%.2g'%v if abs(v)<10 else '%.0f'%v)
def rng(v):return '–' if not v else g(v[0]) if len(v)==1 or g(min(v))==g(max(v)) else g(min(v))+' to '+g(max(v))
rl=lambda r:'–' if r is None else g(r[0])+('' if r[1] is None else f' ({g(r[1])} to {g(r[2])})')
Y=dict(years=22000);OLD=dict(rules='old',rock='today',**Y);NEW=dict(rules='wgfsrdlhbkctm',rock='cracks,layers,mass',**Y);F=dict(rock='cracks,layers,mass',**Y)
CH=[('Cut channels, km per km²','cut_km_per_km2'),('Cut channels, number per km²','cut_channels_per_km2')]
ROWS=dict(
 steep=CH+[('… km per km² on land over 30°','cut_dens_30'),('… on land of 15 to 30°','cut_dens_15'),('Falls of 5 m or more per km, streams over 31°','fall:5:sheer'),('Falls of 10 m or more per km, same streams','fall:10:sheer'),('Highest fall, m','highest_fall'),('Steps of 0.5 m or more per km of larger stream','steps0.5_stream'),('Narrows per km','narrows'),('Junctions per km²','junctions_per_km2'),('Roughness over 20 m, m','rough:20'),('Roughness over 80 m, m','rough:80')],
 mountain=CH+[('… km per km² on land over 30°','cut_dens_30'),('… on land of 15 to 30°','cut_dens_15'),('… on land of 6 to 15°','cut_dens_6'),('… on land under 6°','cut_dens_0'),('Junctions per km²','junctions_per_km2'),('River winding','winding'),('Bends per km','bends'),('River floor width, m','floor_width_river'),('Terraces per km','terraces'),('Side channels per km','side_channels'),('River islands per km','river_islands'),('Bends with a steeper outer bank','bank_out_steeper'),('Steps of 0.5 m or more per km of larger stream','steps0.5_stream'),('Ground under still water','still_share'),('Roughness over 20 m, m','rough:20')],
 lowland=CH+[('… km per km² on land of 6 to 15°','cut_dens_6'),('… on land under 6°','cut_dens_0'),('Junctions per km²','junctions_per_km2'),('River winding','winding'),('Bends per km','bends'),('River floor width, m','floor_width_river'),('Flooded ground per m of river, m','flood_width'),('Terraces per km','terraces'),('Side channels per km','side_channels'),('River islands per km','river_islands'),('Ground under still water','still_share'),('Roughness over 20 m, m','rough:20')])
if 'ladder' in sys.argv:
    STEP=[('20 m, old rules',dict(spacing_m=20,**OLD)),('5 m, old rules',dict(spacing_m=5,**OLD)),('+ bed as wide as its flood, falls, loads, debris flows (w f s d)',dict(spacing_m=5,rules='wfsd')),('+ same uptake per metre of stream (l)',dict(spacing_m=5,rules='wfsdl')),('+ streams clear their bed all the time (h)',dict(spacing_m=5,rules='wfsdlh')),('+ bends felt over 20 m (b)',dict(spacing_m=5,rules='wfsdlhb',rock='today')),('+ weathering of bumps judged over 20 m (k)',dict(spacing_m=5,rules='wfsdlhbk',rock='today')),('+ finer cracks and layers in the rock',dict(spacing_m=5,rules='wfsdlhbk',rock='cracks,layers,mass')),('+ soil creep as measured (c)',dict(spacing_m=5,rules='wfsdlhbkc',**F)),('+ the bed moves as one strip with one load (g)',dict(spacing_m=5,rules='wgfsdlhbkc',**F)),('+ bends as in real rivers (t m)',dict(spacing_m=5,rules='wgfsdlhbkctm',**F)),('+ landslides run out as far as at 20 m (r): the final set',dict(spacing_m=5,**NEW))]
    LONG=[('old rules, finer points for 60,000 years instead of 22,000',dict(spacing_m=5,rules='old',years=60000)),('all rules but r, 60,000 years',dict(spacing_m=5,rules='wgfsdlhbkctm',years=60000)),('all rules but r, 200,000 years',dict(spacing_m=5,rules='wgfsdlhbkctm',years=200000))]
    print('| Cut channels, km per km² | Steep | Mountain | Lowland | Falls of 5 m or more per km, steep valley |\n|---|---:|---:|---:|---:|')
    for t,w in STEP+LONG:print('| '+t+' | '+' | '.join(rng(ours(k,'cut_km_per_km2',**w)) for k in ROWS)+' | '+rng(ours('steep','fall:5:sheer',**w))+' |')
    print('| **Real, held at 5 m** | '+' | '.join('**'+rl(real(k,'cut_km_per_km2',5))+'**' for k in ROWS)+' | **'+rl(real('steep','fall:5:sheer',5))+'** |')
    C=[('Flooded ground per m of river, m','flood_width'),('River winding','winding'),('River islands per km','river_islands'),('Side channels per km','side_channels'),('Bends with a steeper outer bank','bank_out_steeper'),('… with a steeper inner bank','bank_in_steeper')]
    print('\n| Lowland valley | '+' | '.join(c[0] for c in C)+' |\n|---|'+'---:|'*len(C))
    for t,w in STEP[:2]+STEP[-4:]+[('the final rules at 2 m',dict(spacing_m=2,**NEW))]:print('| '+t+' | '+' | '.join(rng(ours('lowland',k,**w)) for _,k in C)+' |')
    print('| **Real, held at 5 m** | '+' | '.join('**'+rl(real('lowland',k,5))+'**' for _,k in C)+' |');raise SystemExit
for kind,rows in ROWS.items():
    n=lambda **w:len([1 for r in O.values() if r['kind']==kind and all(r[a]==b for a,b in w.items())])
    W=(dict(spacing_m=20,**OLD),dict(spacing_m=5,**OLD),dict(spacing_m=5,**NEW),dict(spacing_m=2,**NEW))
    print(f'\n**{kind.capitalize()} valley** (runs: '+', '.join(str(n(**w)) for w in W)+')\n\n| | 20 m, old rules | 5 m, old rules | 5 m, new rules | Real, at 5 m | 2 m, new rules | Real, at 2 m |\n|---|---:|---:|---:|---:|---:|---:|')
    for lab,k in rows:
        a=[rng(ours(kind,k,**w)) for w in W];r5,r2=(real(kind,k,5),real(kind,k,2)) if not k.startswith('rough') else (None,real(kind,k,1));print('| '+' | '.join([lab,a[0],a[1],a[2],rl(r5),a[3],rl(r2)])+' |')
