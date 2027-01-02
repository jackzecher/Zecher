"""Falls, steps and river shapes beside real ones at equal steepness.  equal.py FOLDER SPACING [RULES]
Steep streams have more falls and gentle rivers wind more, so a valley with other slopes has other numbers everywhere. Here the real rate in each narrow class of steepness, pooled over all 36 real squares, is applied to the streams and rivers of one square. The number given is counted / expected: 1 is the real rate. Each real square is held beside the other 35 in the same way: that gives the range."""
import json,sys,numpy as np
from pathlib import Path
CELL={20:18.5,10:None,5:4.6,2:1.8,1:1};GRADE=(-1,.002,.004,.008,.015,.03,.06,9)
#         name                                       list            amount count least expected
FALLS=dict(falls5=('falls of 5 m or more','falls_by_slope',0,1,2),falls10=('falls of 10 m or more','falls_by_slope',0,2,2),falls20=('falls of 20 m or more','falls_by_slope',0,5,2),falls30=('falls of 30 m or more','falls_by_slope',0,6,2),drop=('metres dropped in falls','falls_by_slope',4,3,10),steps=('steps of 0.5 m or more, larger streams','steps_by_slope',0,1,2),tiny=('wet-weather falls of 5 m or more','tiny_by_land',0,1,2))
RIVERS=dict(wind=('length over straight length','river',0,1,1),wind15=('km winding 1.5 times or more','river',0,2,.1),calm=('km gentler than 0.2%','river',0,3,.1),isle=('river islands','river',0,4,2),side=('side channels','river',0,5,2),terr=('terraces','river',0,6,2),flood=('floodplain area','river',0,7,10))
KINDS={**FALLS,**RIVERS}
def rows(q,l):
    """One row per class of steepness. Rivers come as reaches of 500 m: gradient, km, winding, calm share, islands, side channels, terraces, floodplain width."""
    if l!='river':return q[l]
    o=np.zeros((len(GRADE)-1,8))
    for g,km,w,c,i,s,t,f in q.get('river_reaches') or []:o[np.searchsorted(GRADE,g)-1]+=[km,w*km,km*(w>=1.5),c*km,i,s,t,f*km]
    return o
def table(R,M):
    """Pooled real rates, and the spread of single real squares around them."""
    sq=[q for q in R if q['cell_m']==CELL[M] and 'falls_by_slope' in q];out={}
    for k,(_,l,i,j,least) in KINDS.items():
        X=np.array([[(r[i],r[j]) for r in rows(q,l)] for q in sq],float);tot=X.sum(0);v=[]
        for x in X:
            o=tot-x;e=(x[:,0]*np.where(o[:,0]>0,o[:,1]/np.maximum(o[:,0],1e-12),0)).sum()
            if e>=least:v.append(x[:,1].sum()/e)
        out[k]=(tot,np.array(v))
    return out
def ratio(q,T,k):
    """Counted over expected, the count expected and the count."""
    _,l,i,j,_=KINDS[k];x=np.array([(r[i],r[j]) for r in rows(q,l)],float);tot=T[k][0];e=(x[:,0]*np.where(tot[:,0]>0,tot[:,1]/np.maximum(tot[:,0],1e-12),0)).sum();return (x[:,1].sum()/e if e>0 else float('nan')),e,x[:,1].sum()
if __name__=='__main__':
    P=Path(sys.argv[1]);M=int(sys.argv[2]);R=json.load(open(P/'real.json'))['squares'];O=json.load(open(P/'ours.json'));T=table(R,M);RU=sys.argv[3].split(',') if len(sys.argv)>3 else None;f=lambda v:'%.0f'%v if v>=10 else '%.2g'%v
    for KS in(FALLS,RIVERS):
        print('\n| At equal steepness, counted ÷ expected from real ground | '+' | '.join(v[0] for v in KS.values())+' |\n|---|'+'---:|'*len(KS))
        for n,r in O.items():
            if r['spacing_m']!=M or 'falls_by_slope' not in r['counts'] or (RU and r['rules'] not in RU):continue
            c=[ratio(r['counts'],T,k) for k in KS]
            if any(e>=KS[k][4] for k,(a,e,o) in zip(KS,c)):print(f"| {n} {r['kind']}, {r['rules']}, {r['rock']} | "+' | '.join('–' if e<KS[k][4] else '%.2f (%s of %s)'%(a,f(o),f(e)) for k,(a,e,o) in zip(KS,c))+' |')
        print('| single real squares, 8 in 10 | '+' | '.join('%.2f to %.2f, n=%d'%(*np.percentile(T[k][1],[10,90]),len(T[k][1])) if len(T[k][1]) else '–' for k in KS)+' |')
