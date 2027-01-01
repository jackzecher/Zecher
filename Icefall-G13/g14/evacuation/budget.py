"""B1 bottleneck experiment. Volumes in m3 over a step. All heads in metres of water."""
import numpy as np
from numba import njit

RHO=.917
K={'original':0.,'hydraulic':RHO,'pure':RHO*(1-1000*4210*7.4e-8),
   'air':RHO*(1-1000*4210*9.8e-8)}

@njit(cache=True)
def paths(order,r,live,source):
    mass=source.copy()
    for j in range(len(order)-1,-1,-1):
        i=order[j]
        if live[r[i]]: mass[r[i]]+=mass[i]
    return mass

@njit(cache=True)
def restrict(order,r,live,b,H,stage,liquid,flux,initial,k):
    # Start with a known topological order. Every carrier ends at the first
    # non-active node. Each edge sees a conservative upper bound on its load.
    y=np.zeros_like(b)
    open_=np.zeros(len(b),np.bool_)
    done=np.zeros(len(b),np.bool_)
    for i in order:
        j=r[i]
        if live[j] and not done[j]:raise ValueError('unordered or cyclic drainage')
        done[i]=True
        if live[j] and not open_[j]:continue
        if liquid[i]<=0:continue
        b2=b[j] if live[j] else stage[j]
        h2=H[j] if live[j] else 0.
        dh=H[i]-h2
        # Both hydraulic and thermal inequalities must be satisfied. When
        # pressure increases, the former always binds before the latter.
        m=k if dh>0 else .917
        room=b[i]-b2+m*dh/(1.+1.65*flux[i]/liquid[i] if dh>0 else 1.)
        # Do not count a path which the proposed erosion would first have to open.
        if room<=0:continue
        open_[i]=True
        y[i]=min(initial[i],room+y[j])
    return y

@njit(cache=True)
def inspect(order,r,live,b,H,stage,liquid,flux,y,k,thicken):
    # Independent audit of *actual* loads. Work is buoyancy reduced.
    # Use physical bed elevation (rather than water elevation) for terminal
    # gravitational work, so as to test a lower limit on the effort.
    bad=np.zeros(len(b),np.bool_)
    badwork=np.zeros(len(b),np.bool_)
    deficit=0.; cost=0.; rejected=0.;length=0.
    for i in order:
        j=r[i]
        dz=b[i]-y[i]-(b[j]-y[j] if live[j] else stage[j])
        dh=H[i]-(H[j] if live[j] else 0.)
        if thicken:dh+=y[i]-(y[j] if live[j] else 0.)
        head=dz+k*dh
        rise=max(0.,b[j]-y[j]-b[i]+y[i])
        work=1.65*flux[i]*rise
        supply=head*liquid[i]
        if flux[i]>0:
            cost+=work
            deficit+=max(0.,work-max(0.,supply))
            if head< -1.e-9:rejected+=flux[i]
            length+=flux[i]
        bad[i]=head< -1.e-9 or (live[j] and bad[j])
        badwork[i]=bad[i] or work>max(0.,supply)+1.e-8*max(1.,work) or (live[j] and badwork[j])
    return bad,badwork,9810*cost,9810*deficit,rejected,length

def solve(order,r,live,b,H,stage,liquid,area,initial,fm,mode):
    order=order[live[order]]
    if len(order)!=live.sum() or (initial[~live]!=0.).any() or (initial<0).any():
        raise ArithmeticError('source outside active domain')
    upper=paths(order,r,live,initial*area*(1.-fm))
    y=initial if mode=='original' else restrict(order,r,live,b,H,stage,liquid,upper,initial,K[mode])
    src=y*area*(1.-fm)
    actual=paths(order,r,live,src)
    exiting=live & ~live[r]
    if not np.isclose(actual[exiting].sum(),src.sum(),rtol=1e-11,atol=1e-7):
        raise ArithmeticError('tracer closure')
    rows={}
    for model,k in K.items():
        if model=='original':continue
        for state,z,t in [('pre',np.zeros_like(y),False),('post',y,False),('fixed',y,True)]:
            bad,work,cost,deficit,failed,v=inspect(order,r,live,b,H,stage,liquid,actual,z,k,t)
            rows[model+'_'+state]=[float(x) for x in
                (src[bad].sum(),src[work].sum(),cost,deficit,failed,v)]
            if (mode==model or (model=='hydraulic' and mode!='original')) and state!='fixed' and src[work].sum()>1e-6:
                raise ArithmeticError(f'failed imposed gate {mode} {model} {state}')
    return y,rows
