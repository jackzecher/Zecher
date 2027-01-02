"""W3. Along-path wave-energy balance on stepped mean depths."""
import csv, gzip, json, sys
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from numba import njit
from breaking import Storm, TIDE, group, q_alt

SAMPLE=2.5
STEPS=(1,2,6,12,24,48,96)
DH=.001
DB=1.e-5
MIN_B=.025
STORM=Storm()


def tables():
    # For B<1 tabulate the distance integral dP = -dB/Qb.
    b=1.-np.arange(97501)*DB
    lo=np.zeros_like(b)
    hi=2./b
    for _ in range(54):
        a=(lo+hi)/2.
        right=-np.expm1(-a)>a*b
        lo=np.where(right,a,lo)
        hi=np.where(right,hi,a)
    invq=np.exp((lo+hi)*.5)
    potential=np.r_[0.,np.cumsum((invq[:-1]+invq[1:])*(DB*.5))]
    speed=np.array([group(TIDE+i*DH,STORM.period) for i in range(60002)])
    return potential,speed


@njit(cache=True)
def advance(b,cost,pot):
    if cost<=0.:return b
    if b>1.:
        if b-cost>=1.:return b-cost
        cost-=b-1.
        b=1.
    if b<=MIN_B:return b
    fi=(1.-b)/DB
    i=min(len(pot)-2,int(fi))
    target=pot[i]+(fi-i)*(pot[i+1]-pot[i])+cost
    j=np.searchsorted(pot,target)
    if j>=len(pot):return MIN_B
    if j==0:return b
    return min(b,1.-DB*(j-1+(target-pot[j-1])/(pot[j]-pot[j-1])))


@njit(cache=True)
def march(depth,step,saturate,pot,speed,flux,gamma,period):
    # depth is indexed shore to offshore. Partial last cell is on shore.
    n=len(depth)-1
    if n<=0 or step<1 or flux<0:raise ValueError('invalid path')
    if flux==0:return 0.,0.,0.
    e=1.
    loss=0.
    excess=0.
    while n>0:
        m=max(0,n-step)
        d=(depth[m]+depth[n])*.5
        for j in range(m+1,n):d+=depth[j]
        d/=n-m
        h=d+TIDE
        if not (0.<h and 0.<=d<=60.):raise ValueError('depth outside lookup range')
        k=int(d/DH)
        cg=speed[k]+(speed[k+1]-speed[k])*(d/DH-k)
        threshold=cg*(gamma*h)**2/(8.*flux)
        if saturate and e>threshold:
            excess+=e-threshold
            e=threshold
        e2=threshold*advance(e/threshold,(n-m)*SAMPLE*2./(period*cg),pot)
        if not (0.<=e2<=e+1.e-10):raise ArithmeticError('energy gain')
        loss+=e-e2
        e=e2
        n=m
    return e,excess,loss


def reference(depth,saturate,storm):
    e=1.
    excess=0.
    loss=0.
    for x,y in zip(depth[:0:-1],depth[-2::-1]):
        limit,rate=storm.kernel(TIDE+(x+y)/2.)
        if saturate and e>limit:
            excess+=e-limit
            e=limit
        def fun(t,v):
            q=rate*q_alt(v[0]/limit)
            return [-q,q]
        sol=solve_ivp(fun,(0.,SAMPLE),[e,0.],rtol=2.e-11,atol=1.e-13,method='DOP853',
                      first_step=SAMPLE)
        if not sol.success:raise ArithmeticError(sol.message)
        e=sol.y[0,-1]
        loss+=sol.y[1,-1]
    return np.array([e,excess,loss])


def summarize(v,base):
    diff=v-base
    return dict(q10_q50_q90=np.quantile(v,[.1,.5,.9]).tolist(),
                median_change=float(np.median(diff)),median_abs=float(np.median(abs(diff))),
                largest_abs=float(max(abs(diff))),more=int(sum(diff>1.e-10)),less=int(sum(diff< -1.e-10)))


def run(path,out,lookup):
    z=np.load(path)
    nd=z['nd']
    valid=np.flatnonzero(nd>0)
    ids=z['link']
    values=z['values']
    counts={'empty':int(sum(nd==0))}
    counts.update({key:int(sum(nd==-i)) for i,key in enumerate(['bracket','exit','obstruction','shallow'],1)})
    assert sum(counts.values())+len(valid)==len(nd)
    stats=dict(total=len(nd),valid=len(valid),excluded=counts,
               median_length_m=float(np.median(nd[valid])*SAMPLE),reference=[],runs={})
    args=(*lookup,STORM.flux(),STORM.gamma,STORM.period)
    with gzip.open(out/f'{path.stem}-rays.csv.gz','wt',newline='') as f:
        w=csv.writer(f)
        w.writerow(['land','sea','segments_2p5m','x','y'])
        w.writerows([*pair,n,*xy] for pair,n,xy in zip(ids,nd,z['datum']))
    fine={}
    for sat,code in [(True,'saturated'),(False,'surplus')]:
        stats['runs'][code]={}
        for step in STEPS:
            pitch=step*SAMPLE
            vals=np.empty((len(valid),3))
            for i,r in enumerate(valid):
                prof=values[r,:nd[r]+1]
                vals[i]=march(prof,step,sat,*args)
                if step==1 and i<5:
                    ref=reference(prof,sat,STORM)
                    difference=abs(ref-vals[i])
                    stats['reference'].append(dict(ray=int(r),rule=code,exact=ref.tolist(),err=difference.tolist()))
                    if difference[0]>1.e-5:raise ArithmeticError(difference)
            if step==1:fine[code]=vals[:,0]
            err=float(max(abs(vals.sum(1)-1.)))
            if not (err<=1.e-8 and np.isfinite(vals).all() and vals.min()>=-1.e-10):
                raise ArithmeticError(err)
            stats['runs'][code][pitch]=dict(**summarize(vals[:,0],fine[code]),budget=err,
                                             median_entry=float(np.median(vals[:,1])))
            with gzip.open(out/f'{path.stem}-{code}-{pitch:g}.csv.gz','wt',newline='') as f:
                w=csv.writer(f)
                w.writerow(['ray','fraction','entry_excess','distributed_loss'])
                w.writerows([r,*v] for r,v in zip(valid,vals))
    stats['entry']=summarize(fine['surplus'],fine['saturated'])
    print(path.stem,len(valid),stats['entry'],flush=True)
    return stats


if __name__=='__main__':
    root,out=map(Path,sys.argv[1:])
    out.mkdir(exist_ok=True,parents=True)
    lut=tables()
    stats={}
    for name in ('G13','F1'):
        for seed in (281115,321492):
            key=f'{name}-{seed}'
            stats[key]=run(root/(key+'.npz'),out,lut)
    (out/'summary.json').write_text(json.dumps(stats,indent=1,allow_nan=False)+'\n')
