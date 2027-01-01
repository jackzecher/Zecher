"""Daily conservative free-boundary groundwater. Storage m³, head m, time days."""
from pathlib import Path
import sys
import numpy as np
from numba import njit
from scipy.sparse import csr_matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'seasons'))
import daily, model

@njit(cache=True)
def solve(dt,order,ptr,nb,g,cap,ci,decay,fixed,initial,tol,limit):
    """Active queue of scalar projected Newton solves. No transfers during iteration."""
    n=len(cap)
    if dt<=0. or tol<=0.: raise ValueError('step')
    v=np.minimum(0.,initial)
    queued=np.zeros(n,np.bool_)
    q=np.empty(n,np.int32)
    length=0
    for i in order:
        if fixed[i]:
            if initial[i]!=0.:raise ValueError('fixed storage')
            continue
        q[length]=i;length+=1;queued[i]=True
    m=length
    rate=dt/365.
    mult=np.exp(v*ci/decay)
    pos=0
    updates=0
    visits=0
    while length:
        i=q[pos];pos=(pos+1)%n;length-=1
        queued[i]=False
        visits+=1
        if visits>limit*m:raise ArithmeticError('implicit iteration exhausted')
        dv=v[i]-initial[i]
        grad=1.
        for e in range(ptr[i],ptr[i+1]):
            j=nb[e]
            diff=(cap[i]-cap[j])+(v[i]*ci[i]-v[j]*ci[j])
            if diff>=0.:
                c=g[e]*rate*mult[i]
                grad+=ci[i]*c*(1.+diff/decay[i])
            elif not fixed[j]:
                c=g[e]*rate*mult[j]
                grad+=ci[i]*c
            else:continue
            dv+=c*diff
        if v[i]==0. and dv<=0.:continue
        if abs(dv)<=tol+1.e-14*abs(v[i]):continue
        x=min(0.,v[i]-dv/grad)
        if x==v[i]:
            if abs(dv)>1.e-8:raise ArithmeticError('volume precision')
            continue
        v[i]=x
        mult[i]=np.exp(x*ci[i]/decay[i])
        updates+=1
        # A node may switch donor, so revisit both itself and its neighbors.
        q[(pos+length)%n]=i;length+=1;queued[i]=True
        for e in range(ptr[i],ptr[i+1]):
            j=nb[e]
            if not fixed[j] and not queued[j]:
                queued[j]=True;q[(pos+length)%n]=j;length+=1
    return v,visits,updates

@njit(cache=True)
def fluxes(dt,i,j,conduct,cap,ci,decay,fixed,v,initial,mouth):
    # Reassemble every face from the solution once. The two endpoints receive
    # identical flux with opposite sign. A fixed recipient discharges at once.
    delta=np.zeros_like(initial)
    gross=0.;cross=0.
    for k in range(len(i)):
        u=i[k];t=j[k]
        dh=(cap[u]-cap[t])+(v[u]*ci[u]-v[t]*ci[t])
        if dh<0:
            u,t=t,u;dh=-dh
        if fixed[u]:continue
        f=conduct[k]*(dt/365.)*np.exp(v[u]*ci[u]/decay[u])*dh
        delta[u]-=f;delta[t]+=f;gross+=f
        if mouth[u]!=mouth[t]:cross+=f
    raw=initial+delta
    return np.minimum(0.,raw),np.maximum(0.,raw),gross,cross

class Network:
    def __init__(self,m,tol=1.e-11,limit=900):
        self.m=m
        if not (np.all(m.g>0) and np.all(m.decay>0) and np.all(m.ci[~m.fixed]>0)
                and np.all(m.ci[m.fixed]==0) and np.all(m.i<m.j)):raise ValueError('mesh')
        n=len(m.ci)
        f=csr_matrix((m.g,(m.i,m.j)),shape=(n,n))
        if f.nnz!=len(m.i):raise ValueError('duplicate edge')
        f=f+f.T
        self.graph=(f.indptr,f.indices,f.data)
        seq=m.order[~m.fixed[m.order]].astype(np.int32)
        if not np.array_equal(np.sort(seq),np.flatnonzero(~m.fixed)):raise ValueError('coverage')
        self.orders=(seq,seq[::-1].copy())
        self.tol=tol;self.limit=limit
        self.stats=[]
    def integrate(self,dt,reverse,water,slow,returns):
        m=self.m
        initial=water+slow
        v,visits,n=solve(dt,self.orders[int(reverse)],*self.graph,m.cap,m.ci,m.decay,m.fixed,
                       initial,self.tol,self.limit)
        old=water.copy()
        w,r,g,c=fluxes(dt,m.i,m.j,m.g,m.cap,m.ci,m.decay,m.fixed,v,initial,m.mouth)
        error=abs(v-w).max()
        if not np.isfinite(error) or error>1.e-8:raise ArithmeticError(('volume',error))
        water[:]=w
        returns[:]=r
        d=(w-old).sum();out=r.sum()
        self.stats.append((visits,n,error,abs(slow.sum()-d-out)))
        return d,out,g,c

def step(m,net,x,y,today,d,*,substeps=1,reverse=False,delay=True):
    """Same S1 components and complete ledger. Only groundwater is replaced."""
    month,direction,depth,temp=today
    a=.5*(model.weather.HI[int(month)-1]-model.weather.LO[int(month)-1])
    dt=1./substeps
    totals=np.zeros(len(model.KEYS))
    q=np.zeros_like(m.area)
    pet=model.WEIGHT[d%365]*m.pet
    for s in range(substeps):
        flux=daily.columns(depth*dt,temp,a,dt,m.rain[int(direction)],m.elev,m.area,
                           m.fc,pet,m.alpha,x.snow,x.ice,x.plant,y.quick,y.slow)
        aq=net.integrate(dt,reverse,x.water,y.slow,y.returns)
        flow=daily.route(m.order,m.rec,m.sea,y.quick,y.returns,y.q,m.root,m.footprint,
                         m.volume,m.sill,dt,pet,x.pond,delay)
        flux[10]*=dt
        totals+=np.r_[flux,aq,flow]
        q+=y.q
    return q/86400.,totals
