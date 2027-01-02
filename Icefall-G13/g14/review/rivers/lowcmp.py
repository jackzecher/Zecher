"""Slope and roughness by height of several saved islands beside real once glaciated islands with mountains over 600 m.  lowcmp.py LOW.json STATE.npz=label [...]   (LOW.json comes from low.py)"""
import sys,json,os,numpy as np
import whole;from low import low,BANDS
R=[r for r in json.load(open(sys.argv[1])) if r['coast']!='ours' and r['top']>=600];A=[a.split('=') for a in sys.argv[2:]];O=[]
for f,l in A:z,land,lake,sea=whole.ours(f);O.append(low(z,land,lake,sea))
for i,t in((1,'Slope, degrees'),(2,'Relief within 330 m, m'),(0,'Share of the land, %')):
    print(f'| {t} | '+' | '.join(l for _,l in A)+' | Real, middle (8 in 10) |\n|---|'+'---:|'*(len(A)+1))
    for a,b in BANDS:
        k=f'{a}-{b}';g=lambda q:None if q[k][i] is None else q[k][i]*(100/q['land_km2'] if i==0 else 1);v=[g(r) for r in R if g(r) is not None];s=lambda x:'–' if x is None else '%.3g'%x
        print(f'| {a} to {b} m | '+' | '.join(s(g(o)) for o in O)+f' | {s(np.median(v))} ({s(np.percentile(v,10))} to {s(np.percentile(v,90))}) |')
    print()
