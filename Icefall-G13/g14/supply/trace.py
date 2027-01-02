"""Passive origin accounting for steady head return. No physical fluxes change.

For the full matrix a block of labels advances together. A second, independent
adjoint traces a particular terrestrial receiver over the entire mesh.
"""
from pathlib import Path
from dataclasses import dataclass
from types import SimpleNamespace as NS
import hashlib, argparse, json
import numpy as np
from numba import njit
from route import assign, route, snapshot, network, replay, YR, DRAW
from aquifer import _faces

@dataclass
class Transfers:
    i: np.ndarray
    j: np.ndarray
    flux: np.ndarray
    land: np.ndarray
    released: np.ndarray
    returned: np.ndarray
    head: np.ndarray

    def validate(self):
        n=len(self.head)
        for x in (self.land,self.released,self.returned,self.head):
            if x.shape!=(n,) or not np.all(np.isfinite(x)):raise ValueError('incomplete cell')
        if self.land.dtype!=np.dtype(bool):raise ValueError('land mask')
        for x in (self.i,self.j):
            if x.shape!=self.flux.shape or not np.issubdtype(x.dtype,np.integer) or np.any(x<0) or np.any(x>=n):
                raise ValueError('face')
        if (np.any(self.released<0) or np.any(self.returned<0) or np.any(self.released[~self.land]!=0.)
            or np.any(self.flux<=0) or not np.isfinite(self.flux).all()
            or np.any(~self.land[self.i]) or np.any(self.head[self.i]<=self.head[self.j])):
            raise ValueError('invalid head or transfer')
        out=np.bincount(self.i,weights=self.flux,minlength=n)+self.returned
        inc=np.bincount(self.j,weights=self.flux,minlength=n)+self.released
        if np.any((out==0)&(inc>0)):raise ValueError('no destination')
        return out, inc-out

    def compress(self,basin):
        """Order by decreasing hydraulic head. Equal heads carry no flux."""
        out,err=self.validate()
        seq=np.flatnonzero(out>0.)
        idx=seq[np.argsort(-self.head[seq],kind='stable')]
        n=len(idx)
        if basin.shape!=self.land.shape or np.any(basin<0) or np.any(basin>=len(basin)) or np.any(self.land[basin]):
            raise ValueError('invalid surface divide')
        lookup=np.full(len(basin),-1,np.int32)
        lookup[idx]=np.arange(n)
        e=np.argsort(lookup[self.i],kind='stable')
        upstream=lookup[self.i[e]]
        nb=lookup[self.j[e]]
        if np.any(upstream>=nb):raise ValueError('unordered flux')
        p=np.r_[0,np.bincount(upstream,minlength=n).cumsum()]
        weight=self.flux[e]/out[self.i[e]]
        frac=self.returned[idx]/out[idx]
        joint=frac+np.bincount(upstream,weights=weight,minlength=n)
        np.testing.assert_allclose(joint,1.,atol=4.e-15,rtol=0.)
        return NS(p=p,nb=nb,weight=weight,return_share=frac,idx=idx,
                  src=self.released[idx],mouth=basin[idx],l1=float(abs(err).sum()),
                  numerical_floor=float(np.finfo(float).eps*max(1.,self.released.sum())*128.))

@njit
def _forward(p,nb,weight,frac,src,starts,labels,batch,ns,nd):
    totals=np.zeros((ns,nd))
    returned=np.zeros(len(src))
    x=np.zeros((len(src),batch))
    for left in range(0,ns,batch):
        count=min(batch,ns-left)
        x[:,:]=0.
        for i in range(len(src)):
            key=starts[i]-left
            if 0<=key<count:x[i,key]+=src[i]
            for k in range(count):
                if x[i,k]>0:
                    y=x[i,k]*frac[i]
                    returned[i]+=y
                    totals[left+k,labels[i]]+=y
                    for a in range(p[i],p[i+1]):
                        x[nb[a],k]+=x[i,k]*weight[a]
    return totals,returned

@njit
def _reverse(p,nb,weight,frac,target):
    probability=np.zeros(len(target))
    for i in range(len(target)-1,-1,-1):
        v=frac[i]*target[i]
        for a in range(p[i],p[i+1]):
            v+=weight[a]*probability[nb[a]]
        probability[i]=v
    return probability

def matrix(graph,basin,batch=32):
    if batch<1:raise ValueError('invalid batch')
    src=np.unique(graph.mouth[graph.src>0])
    dst=np.unique(graph.mouth)
    starts=np.searchsorted(src,graph.mouth).astype(np.int32)
    labels=np.searchsorted(dst,graph.mouth).astype(np.int32)
    tags,returns=_forward(graph.p,graph.nb,graph.weight,graph.return_share,graph.src,
                          starts,labels,batch,len(src),len(dst))
    exp=np.bincount(graph.mouth,weights=graph.src,minlength=len(basin))
    if np.any(tags<0) or not np.isfinite(tags).all():raise ValueError('label failed')
    if abs(exp[src]-tags.sum(1)).sum()>graph.numerical_floor:raise ArithmeticError('source tags')
    return src,dst,tags,returns

@njit
def upstream(rec,order,land,at):
    hits=np.zeros(len(rec),np.bool_)
    for i in order:
        if i==at:hits[i]=True
        elif land[i]:hits[i]=hits[rec[i]]
    return hits

def target(model,at):
    if at<0 or at>=len(model.rec):raise ValueError('unknown target')
    a=model.links
    hits=upstream(model.rec,model.order,a.land,at)
    g=model.graph
    share=_reverse(g.p,g.nb,g.weight,g.return_share,hits[g.idx])
    if np.any(share<0.) or np.max(share,initial=0.)>1.+1.e-12:raise ArithmeticError('paths overcounted')
    slow=np.zeros(len(hits))
    slow[g.idx]=g.src*share
    fast=model.fast*hits
    direct=a.returned[~a.land&hits].sum()
    err=slow.sum()+fast.sum()-model.discharge[at]
    if abs(err)>g.l1+g.numerical_floor:raise ArithmeticError('adjoint does not reproduce flow')
    return NS(slow=slow,fast=fast,hits=hits,delta=err,direct=direct)

def read(root,run,seed):
    raw=root/str(seed)/'stage6.npz'
    obj=snapshot(root,seed)
    with np.load(raw,allow_pickle=False) as f:
        obj.f['gw']=f['f_gw']
        obj.mesh.fw=f['fw']
        for key in ('Qfast','rec','ord','len'):obj.last[key]=f['l_'+key]
    with np.load(run/f'{seed}-new.npz',allow_pickle=False) as z:
        with raw.open('rb') as fp:
            if z['input_sha256'].item()!=hashlib.file_digest(fp,'sha256').hexdigest():raise ValueError('input mismatch')
        depth,returns,basin,Q,fast=(z[k] for k in ('depth','returns','basin','Q','fast'))
    net,_=network(obj)
    terms,_=replay(obj,net.source)
    np.testing.assert_array_equal(terms['fast'],fast)
    l=obj.last
    rec,order,ocean=l['rec'],l['ord'],l['ocean'].astype(bool)
    np.testing.assert_array_equal(assign(rec,order,ocean),basin)
    np.testing.assert_array_equal(route(rec,order,ocean,fast+returns),Q)
    cap=np.where(ocean,0.,np.where(l['mode']==2,l['w'],obj.f['bed']))
    fixed=ocean|(l['mode']==2)
    head=cap-depth
    conductance=_faces(net.p,net.nb,net.geometry,net.saturated)
    row=np.repeat(np.arange(len(cap),dtype='i4'),np.diff(net.p))
    use=(~fixed[row])&(head[row]>head[net.nb])
    i,j=row[use],net.nb[use]
    flow=np.exp((head[i]-cap[i])/net.decay[i])*conductance[use]*(head[i]-head[j])
    links=Transfers(i,j,flow,~ocean,terms['slow'],returns,head)
    g=links.compress(basin)
    return NS(graph=g,links=links,fast=fast,discharge=Q,basin=basin,rec=rec,order=order,
              xy=obj.mesh.xy,bed=obj.f['bed'],area=obj.mesh.area,depth=depth,terms=terms,last=l)

def experiment(model,seed,out):
    g,a=model.graph,model.links
    src,dst,tags,arr=matrix(g,model.basin)
    n=len(a.land)
    received=np.bincount(model.basin,weights=a.returned,minlength=n)
    initial=np.bincount(model.basin,weights=a.released,minlength=n)
    discrepancy=abs(arr-a.returned[g.idx]).sum()
    outlet_error=abs(tags.sum(0)-received[dst]).sum()
    if max(discrepancy,outlet_error)>g.l1+g.numerical_floor:raise ArithmeticError('reverse conservation')
    gross=a.flux[model.basin[a.i]!=model.basin[a.j]].sum()
    net=.5*abs(received-initial).sum()
    foreign=tags[src[:,None]!=dst[None,:]].sum()
    if net>foreign+g.l1+g.numerical_floor or foreign>gross+g.l1+g.numerical_floor:
        raise ArithmeticError('transfer bounds')
    distances=np.hypot(*(model.xy[a.i]-model.xy[a.j]).T)
    checks=[]
    for ids in [np.flatnonzero((~a.land)&(model.discharge>0.)),
                np.flatnonzero(a.land&(model.last['mode']!=1)&(model.discharge>=DRAW*YR))]:
        ranked=ids[np.argsort(-model.discharge[ids],kind='stable')]
        for rank in np.unique(np.r_[0,len(ids)//10,len(ids)//2,len(ids)-1]):
            at=int(ranked[rank])
            t=target(model,at)
            foreign_slow=t.slow[model.basin!=model.basin[at]].sum()
            if not a.land[at]:
                pos=np.flatnonzero(dst==at)
                expected=tags[src!=at,pos[0]].sum() if len(pos) else 0.
                if abs(expected-foreign_slow)>g.numerical_floor:raise ArithmeticError('dual consistency')
            checks.append(dict(i=at,rank=int(rank)+1,surface=bool(a.land[at]),
                total_m3s=float(model.discharge[at]/YR),fast_m3s=float(t.fast.sum()/YR),
                slow_m3s=float(t.slow.sum()/YR),groundwater_direct_m3s=float(t.direct/YR),
                imported_from_other_mouth_m3s=float(foreign_slow/YR),
                slow_outside_upstream_surface_m3s=float(t.slow[~t.hits].sum()/YR),
                discrepancy_m3yr=float(t.delta)))
    report=dict(seed=seed,labels=len(src),mouths=len(dst),edges=len(a.i),active=len(g.idx),
        volume_m3yr=float(a.released.sum()),gross_crossings_m3yr=float(gross),
        foreign_origin_m3yr=float(foreign),net_reassignment_m3yr=float(net),
        to_sea_without_surface_m3yr=float(a.returned[~a.land].sum()),
        mean_ground_path_m=float(a.flux@distances/a.released.sum()),
        max_face_length_m=float(distances.max()),residual_bound_m3yr=g.l1,
        rounding_allowance_m3yr=g.numerical_floor,all_cell_misfit_m3yr=float(discrepancy),
        all_outlet_misfit_m3yr=float(outlet_error),checks=checks)
    out.mkdir(parents=True,exist_ok=True)
    i,j=np.nonzero(tags)
    np.savez_compressed(out/f'{seed}-matrix.npz',source=src[i],destination=dst[j],volume=tags[i,j])
    (out/f'{seed}-origins.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(seed,report['foreign_origin_m3yr'],report['mean_ground_path_m'],flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=(281115,321492))
    a=p.parse_args()
    experiment(read(a.root,a.work,a.seed),a.seed,a.work)
