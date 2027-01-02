"""Whole islands grown from their first day with one thing changed, beside real islands.  histtab.py LOW.json NAME=label [...]   (folders under riv/hist, or PATH.npz=label)"""
import sys,os,json,numpy as np
import whole,wholetab as wt,gentle,more;from low import low,BANDS
S=os.environ['COAST_WORK']+'/riv/';LR=[r for r in json.load(open(sys.argv[1])) if r['coast']!='ours' and r['top']>=600];A=[a.split('=') for a in sys.argv[2:]];RI=wt.real('real',600);G=[json.loads(l) for l in open(S+'whole/gentle-real.jsonl')];ids={str(r['id']) for r in RI};G=[g for g in G if g['id'] in ids];O=[]
for n,l in A:
    f=n if n.endswith('.npz') else S+f'hist/{n}/small6.npz';c=S+'whole/hist-'+os.path.basename(n).replace('.npz','')+'.json'
    if not os.path.exists(c):q=whole.ours(f);json.dump(dict(whole={**whole.measure(*q),**more.measure(*q)},low=low(*q),gentle=gentle.measure(*q)),open(c,'w'),default=float)
    O.append(json.load(open(c)))
s=lambda x:'–' if x is None else '%.3g'%x if abs(x)<1000 else '%.0f'%x;B=lambda v:f'{s(np.median(v))} ({s(np.percentile(v,10))} to {s(np.percentile(v,90))})'
print('| | '+' | '.join(l for _,l in A)+' | Real: middle (8 in 10) |\n|---|'+'---:|'*(len(A)+1))
W=lambda k,t:print(f'| {t} | '+' | '.join(s(o['whole'][k]*(1 if k in wt.SAME else wt.per/o['whole']['land_km2'])) for o in O)+f' | {B(wt.values(RI,k))} |')
W('top_m','Highest point, m');W('median_slope','Middle slope of the land, °')
for a,b in BANDS:k=f'{a}-{b}';print(f'| … at {a} to {b} m | '+' | '.join(s(o['low'][k][1]) for o in O)+f' | {B([r[k][1] for r in LR if r[k][1] is not None])} |')
for a,b in((30,60),(60,100)):k=f'{a}-{b}';print(f'| Relief within 330 m at {a} to {b} m, m | '+' | '.join(s(o['low'][k][2]) for o in O)+f' | {B([r[k][2] for r in LR if r[k][2] is not None])} |')
for k,t in(('steep50_ha','Ground over 50°, ha'),('faces_300m','Rock faces of 300 m or more'),('peaks_150','Peaks'),('passes','Passes'),('bowls','Bowls'),('shoulder_ha','Mountain shoulders, ha'),('lakes_1ha','Lakes of 1 ha or more'),('lake_km2','Lake area, km²'),('tarns','Mountain tarns'),('islets','Islets'),('shore_km','Shore, km')):W(k,t)
print('| Gentle low ground, share of the land | '+' | '.join(s(o['gentle']['gentle_share']) for o in O)+f" | {B([g['gentle_share'] for g in G])} |");print('| Rolling foothills, share of the land | '+' | '.join(s(o['gentle']['rolling_share']) for o in O)+f" | {B([g['rolling_share'] for g in G])} |")
