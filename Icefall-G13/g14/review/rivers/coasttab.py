"""The coast square of COAST.md with and without the new rules, beside 20 real squares, all at 5 m.  coasttab.py RUN=label [...]"""
import json,re,os,sys,numpy as np
S=os.environ['COAST_WORK']+'/';R=[json.load(open(S+f'real/feat-4.615-{i}.json')) for i in(0,1)];R=[q for r in R for q in(r if isinstance(r,list) else r.values())]
K=(('shore_3m','Shore length at 3 m over straight length'),('points_20m','Points under 20 m wide, per km'),('inlets_20m','Inlets under 20 m wide, per km'),('gullies_10','Gullies through the 10 m contour, per km'),('pools','Hollows at tide level, per km'),('cliff_5_in_10','Shore with 5 m of height within 10 m'),('cliff_10_in_20','… 10 m within 20 m'),('cliff_20_in_20','… 20 m within 20 m'),('steep_45','Land near the shore over 45°'),('steep_60','… over 60°'),('flat_rim','Flat rim at tide level'),('rough2_10','Roughness over 2 m points, 10 to 20°, m'),('rough2_30','… 30 to 40°, m'))
g=lambda x:'–' if x is None else '%.3g'%x;A=[a.split('=') for a in sys.argv[1:]];F={n:json.load(open(S+f'runs/{n}/feat.json')) for n,_ in A};print('| Per km of shore |',' | '.join(l for _,l in A),'| Real: average (8 in 10) |\n|---|'+'---:|'*(len(A)+1))
def split(n):
    p=S+f'runs/{n}.settle.log'
    if not os.path.exists(p):return {}
    t=open(p).read().strip().splitlines()[-1];o={}
    for k in('islets','stacks','inlets_20m','points_20m'):
        m=re.search(k+r' ([\d.]+)\+([\d.]+)',t)
        if m:o[k]=f'{float(m[1]):g} + {float(m[2]):g}'
    return o
P={n:split(n) for n,_ in A}
for k,t in(('islets','Islets, rock + loose'),('stacks','Stacks, rock + loose'),('points_20m','Points under 20 m wide, rock + loose'),('inlets_20m','Inlets under 20 m wide, rock + loose')):v=[q[k] for q in R if q[k] is not None];print(f'| {t} |',' | '.join(P[n].get(k) or g(F[n].get(k)) for n,_ in A),f'| {g(np.mean(v))} ({g(np.percentile(v,10))} to {g(np.percentile(v,90))}) |')
for k,t in K:
    if k in('points_20m','inlets_20m'):continue
    v=[q[k] for q in R if q.get(k) is not None];print(f'| {t} |',' | '.join(g(F[n].get(k)) for n,_ in A),f'| {g(np.mean(v))} ({g(np.percentile(v,10))} to {g(np.percentile(v,90))}) |')
