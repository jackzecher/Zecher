"""Test the timing of groundwater fluxes independently from the weather and the terrain."""
from pathlib import Path
from types import SimpleNamespace as NS
import json, argparse
import numpy as np
from audit import digest,write,SEEDS
import year
from year import implicit,model

class Observed(implicit.Network):
    def integrate(self,dt,reverse,water,slow,returns):
        # Keep the actual argument to fluxes. Do not modify the underlying solver.
        m=self.m
        initial=water+slow
        v,visits,n=implicit.solve(dt,self.orders[int(reverse)],*self.graph,
                m.cap,m.ci,m.decay,m.fixed,initial,self.tol,self.limit)
        self.assembled=v
        self.old=water.copy()
        w,r,g,c=implicit.fluxes(dt,m.i,m.j,m.g,m.cap,m.ci,m.decay,m.fixed,v,initial,m.mouth)
        err=abs(w-v).max()
        if not np.isfinite(err) or err>1.e-8:raise ArithmeticError(('storage',err))
        water[:]=w
        returns[:]=r
        d=(w-self.old).sum()
        out=r.sum()
        self.stats.append((visits,n,err,abs(slow.sum()-d-out)))
        return d,out,g,c

def flows(m,b,x,reverse=False):
    # Recover the sign and donor from a second formulation. Integrator uses
    # an edge loop. Aggregate oriented one-way transfers in separate arrays.
    order=slice(None,None,-1 if reverse else 1)
    i,j=b.i[order],b.j[order]
    dh=(m.cap[i]-m.cap[j])+(x[i]*m.ci[i]-x[j]*m.ci[j])
    source=np.where(dh>0.,i,j)
    dest=np.where(dh>0.,j,i)
    volume=np.where(m.fixed[source],0.,np.exp((x[source]*m.ci[source])/m.decay[source])*abs(dh)*(b.g[order]/365.))
    return tuple(np.bincount(b.basin[idx],volume,minlength=len(b.terminal)) for idx in (source,dest))

def status(ins,out,ds,quant=0.):
    net=(ins-out)-ds
    g=np.maximum(np.maximum(ins,out),abs(ds))
    if not (np.isfinite(net).all() and np.isfinite(g).all()):raise ValueError('invalid budget')
    bad=abs(net)>.001*g
    q=np.flatnonzero(bad)
    k=int(np.argmax(abs(net)-.001*g))
    return dict(max_abs=float(np.max(abs(net))),count=int(len(q)),
                above_control=int((abs(net)>.001*g+quant).sum()),
                flagged_largest_throughput=float(np.max(g[bad],initial=0.)),
                flagged_largest_m3=float(np.max(abs(net[bad]),initial=0.)),
                worst_excess=[k,float(net[k]),float(g[k])])

def blank(k,rng):
    x,y=np.indices((12,12)).reshape(2,-1)
    n=144
    left=np.r_[np.where(x<11)[0],np.where(y<11)[0]].astype('i4')
    right=left+np.r_[np.full(132,12),np.ones(132)].astype('i4')
    basin=(x//3+4*(y//3)).astype('i4')
    sed=rng.lognormal(-.3,1.6,n)
    coef,decay=model.material(sed)
    g=2./(1./coef[left]+1./coef[right])
    ci=1./(rng.uniform(.02,.2,n)*rng.uniform(80.,800.,n))
    h=(1100.-1.8*x+.8*y+rng.uniform(-.2,.2,n))
    depth=(rng.uniform(0.,3.,n))
    if k%4==1:
        depth=rng.uniform(.1,.8,n)
        h=depth+850.+rng.uniform(-1.e-10,1.e-10,n)
    if k%4==2:
        h+=np.where(y>=6,-15.,0.)
        depth=np.where(x<5,.001,depth)
    if k%4==3:
        depth=5.+x+rng.uniform(0.,2.,n)
    m=NS(i=left,j=right,g=g,decay=decay,ci=ci,cap=h,mouth=basin,fixed=np.zeros(n,bool),
         order=np.arange(n,dtype='i4'))
    face=basin[left]!=basin[right]
    b=NS(basin=basin,terminal=np.arange(16),i=left[face],j=right[face],g=g[face])
    return m,b,-depth/ci

def control(out):
    rng=np.random.default_rng(20270102)
    err=np.zeros(2)
    raw=np.zeros(2,int)
    drift=0.
    balance=0.
    worst_delta=0.
    for k in range(64):
        m,b,start=blank(k,rng)
        net=Observed(m)
        for reverse in (False,True):
            water=start.copy()
            ret=np.zeros_like(water)
            zero=ret.copy()
            net.integrate(1.,reverse,water,zero,ret)
            x=start.copy()
            r=zero.copy()
            implicit.Network(m).integrate(1.,reverse,x,zero,r)
            np.testing.assert_array_equal(water,x)
            np.testing.assert_array_equal(ret,r)
            balance=max(balance,abs(float((water-start).sum()+ret.sum())))
            if balance>1.e-8:raise ArithmeticError('closed grid')
            worst_delta=max(worst_delta,float(abs(net.assembled-water).max()))
            for j,z in enumerate((net.assembled,water)):
                give,take=flows(m,b,z)
                one,two=flows(m,b,z,True)
                drift=max(drift,float(abs(one-give).max()),float(abs(two-take).max()))
                stats=status(take,give+np.bincount(b.basin,weights=ret),np.bincount(b.basin,weights=water-start))
                err[j]=max(err[j],stats['max_abs'])
                raw[j]+=stats['count']
    probe=status(np.zeros(2),np.zeros(2),np.array([.001,-.001]),err[0])
    if probe['above_control']!=2:raise ArithmeticError('masked imbalance')
    result=dict(grids=64,accounts=16,orders=2,order=['assembly','end'],max_m3=err,
        assembly_floor_m3=err[0],count_before_floor=raw,reversed_m3=drift,grid_residual_m3=balance,
        storage_defect_m3=worst_delta,detected=probe['above_control'],source=digest(Path(__file__)))
    write(out,result)
    print(result,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    control(p.parse_args().output)
