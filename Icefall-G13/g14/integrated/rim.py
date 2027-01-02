"""Re-evaluate full-path head feasibility without prescribing the ice route."""
import sys, argparse, json, heapq, ctypes as ct
from pathlib import Path
from numba import njit
import drain, trial
from trial import np, grow, array, digest, write, paths, SEEDS
from head import minimum,permit,RHO,K

@njit(cache=True)
def escape(order,rec,ice):
    # The outside route might cross another glacier. Exclude it in the
    # sea-connected comparison, even where it only grazes the ice.
    clear=np.zeros(len(rec),np.bool_)
    for i in order:
        if not ice[i]:clear[i]=(rec[i]==i or clear[rec[i]])
    return clear

@njit(cache=True)
def least(p,nb,active,allowed,b,h,w,c=0.,alpha=1.):
    if c<0. or alpha<=0. or alpha>1.:raise ValueError('head model')
    ratio=(1.+1.65*c)/alpha-1.
    head=np.full(len(b),np.inf)
    parent=np.full(len(b),-1,np.int32)
    closed=np.zeros(len(b),np.bool_)
    sequence=np.empty(len(b),np.int32)
    count=0
    q=[(0.,np.int64(-1))]
    q.pop()
    # Queue only the contact with the outer domain. Do not enqueue the
    # entire ice-free part of an island for each search.
    for i in np.flatnonzero(active):
        cap=b[i]+RHO*h[i]
        for e in range(p[i],p[i+1]):
            j=nb[e]
            if active[j] or not allowed[j]:continue
            offer=max(b[i],max(w[j],b[j])+max(0.,b[j]-b[i])*ratio)
            if offer<=cap+1.e-9 and (offer<head[i] or (offer==head[i] and j<parent[i])):
                head[i]=offer
                parent[i]=j
        if parent[i]>=0:heapq.heappush(q,(head[i],np.int64(i)))
    while q:
        z,j=heapq.heappop(q)
        if closed[j]:continue
        closed[j]=True
        sequence[count]=j
        count+=1
        for e in range(p[j],p[j+1]):
            i=nb[e]
            if closed[i] or not active[i]:continue
            offer=max(b[i],z+max(0.,b[j]-b[i])*ratio)
            if offer<head[i] and offer<=b[i]+RHO*h[i]+1.e-9:
                head[i]=offer
                parent[i]=j
                heapq.heappush(q,(offer,np.int64(i)))
    return head,parent,sequence[:count]

@njit(cache=True)
def first_water(order,rec,active,local):
    q=local.copy()
    for v in order[::-1]:
        if active[v] or rec[v]==v:continue
        q[rec[v]]+=q[v]
        q[v]=0.
    return q

def counts(bad,src,rock,disk,wear):
    return dict(fresh=float(src[bad].sum()),disk_rock=float(rock[disk&bad].sum()),total=float(wear[bad].sum()))

def examine(p,nb,order,rec,active,b,h,w,gl,area,sed,fm,disk,water):
    if (gl[~active]!=0).any():raise ArithmeticError('outside cut')
    any_exit=~active
    clean=escape(order,rec,active)
    incoming=first_water(order,rec,active,water)
    if not np.isclose(incoming.sum(),water.sum(),rtol=1.e-11,atol=1.e-5):
        raise ArithmeticError('entry water')
    wear=area*gl
    src=wear*(1.-fm)
    rock=area*np.maximum(gl-sed,0.)*active
    result={'volumes':counts(active,src,rock,disk,wear)}
    lost_any=np.zeros(len(b),bool)
    lost_sea=np.zeros(len(b),bool)
    for label,z in [('open',b),('close',b-gl)]:
        free,_,_=least(p,nb,active,any_exit,z,h,w)
        sea,via,seq=least(p,nb,active,clean,z,h,w)
        if np.any(free[active]>sea[active]+1.e-8):raise ArithmeticError('exit ordering')
        if label=='open':
            parent=via
            series=seq
            available=np.isfinite(sea)
            limit=np.where(available,np.minimum(gl,np.maximum(0.,b+RHO*h-sea)),0.)
            result['unloaded_limit_m3']=float(limit@area)
        result[label+'_any']=counts(~np.isfinite(free),src,rock,disk,wear)
        result[label+'_sea']=counts(~np.isfinite(sea),src,rock,disk,wear)
        if label=='open':
            returned=active&~active[rec]&~clean[rec]
            fixed_live=order[active[order]]
            original=paths(fixed_live,rec,active,src)
            result['original_reentry_m3']=float(original[returned].sum())
        lost_any|=active&~np.isfinite(free)
        lost_sea|=active&~np.isfinite(sea)
    result['either_any']=counts(lost_any,src,rock,disk,wear)
    result['either_sea']=counts(lost_sea,src,rock,disk,wear)
    # Build a compact forest including terminals but no unreachable source.
    mask=available
    exits=np.unique(parent[series][~mask[parent[series]]])
    key=np.r_[series,exits]
    n=len(series)
    adj=np.arange(len(key),dtype=np.int32)
    local=np.empty(len(b),np.int32)
    local[key]=adj
    adj[:n]=local[parent[series]]
    seq=np.arange(n,dtype=np.int32)
    live=np.arange(len(key))<n
    if np.any((adj[:n]<n)&(adj[:n]>=seq)) or not np.all(clean[exits]):
        raise ArithmeticError('bad route to ocean')
    waterflux=paths(seq,adj,live,incoming[key]*live)
    solidflux=paths(seq,adj,live,src[key])
    out=live&~live[adj]
    for f,u in ((waterflux,incoming),(solidflux,src)):
        if not np.isclose(f[out].sum(),u[mask].sum(),rtol=1.e-11,atol=1.e-4):
            raise ArithmeticError('rim balance')
    result.update(input_m3=float(water.sum()),first_m3=float(incoming[active].sum()),
        unallocated_m3=float(incoming[active&~mask].sum()),outgoing_m3=float(waterflux[out].sum()),
        changed_source_m3=float(src[mask&(parent!=rec)].sum()))
    base=(seq,adj,live,b[key],h[key],w[key],waterflux)
    zero=np.zeros(len(key))
    for name,alpha in [('unloaded',1.),('hydraulic',1.),('pure',K['pure']/RHO),('air',K['air']/RHO)]:
        flux=solidflux if name!='unloaded' else zero
        either=np.zeros(len(b),bool)
        for label,y in [('open',zero),('close',gl[key])]:
            bad=active&~mask
            fail=~np.isfinite(minimum(*base,flux,y,alpha))
            bad[key[:n]]=fail[:n]
            result['chosen_'+name+'_'+label]=counts(bad,src,rock,disk,wear)
            either|=bad
        result['chosen_'+name+'_either']=counts(either,src,rock,disk,wear)
        if (lost_sea&~either).any():raise ArithmeticError('infeasible path approved')
    cut=permit(*base,solidflux,gl[key],1.)
    realized=paths(seq,adj,live,cut*area[key]*(1.-fm))
    for y in (zero,cut):
        bad=~np.isfinite(minimum(*base,realized,y,1.))
        if np.any(realized[bad]>1.e-6):raise ArithmeticError('hydraulic gate')
    result['loaded_limit_m3']=float(cut@area[key])
    return result

class Alternative(drain.Drain):
    def accum(self,*a):
        if self.running and self.need_flow:
            self.local=array(a[3],a[0]).copy()*self.dt
        return super().accum(*a)
    def evac(self,*a):
        out=super().evac(*a)
        n=a[0]
        ice=array(a[5],n)
        active=(ice>5.)&(array(a[3],n,ct.c_uint8)==0)
        disk=np.zeros(n,bool)
        disk[self.disk]=True
        data=examine(self.mesh.p,self.mesh.nb,self.order,self.r,active,array(a[4],n),ice,
                     self.stage,array(a[7],n),self.mesh.area,self.model.f['sed'],self.model.par['fm'],
                     disk,self.local)
        self.row['rim']=data
        return out

def total(rows):
    keys=sorted(rows[0])
    return {k:(total([r[k] for r in rows]) if isinstance(rows[0][k],dict) else sum(r[k] for r in rows))
            for k in keys}

def audit(work,seed,series):
    trial.Recorder=Alternative
    grow.grow(work,seed,series,model='I1-rims',observer=trial.attach,restart='primary:4',through=5)
    root=work/series/str(seed)
    ref=json.loads((work/'primary'/str(seed)/'stage5.json').read_text())
    state=json.loads((root/'stage5.json').read_text())
    if ref['files']!=state['files']:raise ArithmeticError('changed history')
    rows=[json.loads(line) for line in (root/'steps.jsonl').read_text().splitlines()]
    if len(rows)!=51:raise ArithmeticError('clock')
    result=dict(seed=seed,n=len(rows),archives=ref['files'],trace=digest(root/'steps.jsonl'),
               active_steps=sum('rim' in r for r in rows),sums=total([r['rim'] for r in rows if 'rim' in r]))
    write(root/'rims.json',result)
    print('reproduced',result['n'],result['sums']['open_sea'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('series')
    audit(**vars(p.parse_args()))
