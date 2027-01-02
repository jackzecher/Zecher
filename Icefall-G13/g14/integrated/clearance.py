"""Full-disk opportunity and conditional first ballistic contact on I4 terrain."""
import sys,argparse
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import brentq
from audit import HOME,SEEDS,YEAR,write,digest
from gauge import check,series,read
from tributaries import disk,verify
sys.path.insert(0,str(HOME))
from connected.sections import capacity,solve
G=disk.G

def intervals(xy,z,direction):
    """Nonnegative ray intervals via affine barycentric coordinates."""
    if abs(np.dot(direction,direction)-1.)>1.e-10:raise ValueError('unit direction')
    o=xy[:,0]
    u=xy[:,1]-o
    v=xy[:,2]-o
    den=disk.det(u,v)
    if not np.isfinite(den).all() or np.any(den==0):raise ValueError('degenerate')
    j=disk.det(-o,v)/den
    k=disk.det(u,-o)/den
    a=np.c_[1.-j-k,j,k]
    ray=np.broadcast_to(direction,o.shape)
    p=disk.det(ray,v)/den
    q=disk.det(u,ray)/den
    b=np.c_[-p-q,p,q]
    parallel=abs(b)<1.e-14
    nonempty=(~parallel|(a>=-1.e-11)).all(axis=1)
    cross=np.divide(-a,b,where=~parallel,out=np.zeros_like(a))
    lo=np.maximum(0.,np.max(np.where(b>1.e-14,cross,-np.inf),axis=1))
    hi=np.min(np.where(b< -1.e-14,cross,np.inf),axis=1)
    valid=np.flatnonzero(nonempty&(hi>=lo)&(hi>0))
    order=valid[np.lexsort((-hi[valid],lo[valid]))]
    return order,lo,hi,(a*z).sum(1),(b*z).sum(1)

def contact(xy,z,direction,h,u):
    if not np.isfinite([h,u]).all() or h<0. or u<=0.:raise ValueError('initial condition')
    ids,beg,end,z0,slope=intervals(xy,z,direction)
    gamma=G/(2*u*u)
    done=0.
    previous=0.
    for k in ids:
        if end[k]<=done:continue
        if beg[k]>done+1.e-7:raise ValueError('terrain gap')
        if abs(z0[k]+done*slope[k]-previous)>1.e-6:raise ValueError('terrain jump')
        def air(t):return h-gamma*t*t-(z0[k]+slope[k]*t)
        last=end[k]
        if air(done)<-1.e-6:raise ArithmeticError('penetrating')
        if air(done)<=0 and -2*gamma*done<=slope[k]:
            hit=done
        elif air(last)<=0.:
            # Clearance on a plane is concave. Bisect on its descending part.
            low=max(done,-.5*slope[k]/gamma)
            high=last
            for _ in range(60):
                mid=(low+high)*.5
                if air(mid)>0:low=mid
                else:high=mid
            hit=(low+high)*.5
        else:
            done=last
            previous=z0[k]+slope[k]*last
            continue
        if hit<beg[k]-1.e-7 or hit>last+1.e-7 or abs(air(hit))>1.e-6:
            raise ArithmeticError('bad root')
        point=direction*hit
        coeff=np.linalg.solve(np.vstack([xy[k].T,np.ones(3)]),np.r_[point,1.])
        fall=.5*G*(hit/u)**2
        if coeff.min()<-1.e-7 or abs(h-fall-coeff@z[k])>1.e-6:raise ArithmeticError('bad contact')
        return dict(face=k,range_m=hit,time_s=hit/u,flight_m=fall,delta_xy_m=point,speed_m_s=u)
    raise ValueError('no supported contact')

class Surface:
    def __init__(self,xy,z,tri):
        self.xy,self.z,self.tri=xy,z,tri
        c=xy[tri].mean(1)
        self.faces=cKDTree(c)
        self.span=max(np.linalg.norm(xy[tri[:,j]]-c,axis=1).max() for j in range(3))
        self.floor=z.min()

    def flight(self,j,i,h,u):
        delta=self.xy[i]-self.xy[j]
        direction=delta/np.linalg.norm(delta)
        half=.5*u*np.sqrt(2*(self.z[i]+h-self.floor+1.)/G)
        ids=np.sort(self.faces.query_ball_point(self.xy[i]+half*direction,half+self.span+1.e-7))
        tr=self.tri[ids]
        a=contact(self.xy[tr]-self.xy[i],self.z[tr]-self.z[i],direction,h,u)
        a['face']=ids[a['face']]
        return a

def sections(q,fast,dz,length,minimum):
    slope=np.maximum(.00025,dz/length)
    width,H,_=solve(q,fast,slope)
    h=np.zeros(len(q))
    v=np.zeros(len(q))
    for k,target in enumerate(minimum):
        if target<=0 or target>q[k]+3*fast[k]:continue
        def error(y):
            if y<=0.:return -target
            return capacity(width[k]*np.sqrt(y/H[k]),y,slope[k])-target
        r=brentq(error,0.,H[k]*1.00000001,xtol=1.e-15)
        if abs(error(r))>1.e-9:raise ArithmeticError('section error')
        h[k]=r
        v[k]=target/(2./3.*width[k]*np.sqrt(r/H[k])*r)
    return width,H,h,v

def clusters(ids,rec):
    group={int(i):int(i) for i in ids}
    result={}
    for i in group:
        j=i
        while int(rec[j]) in group:
            j=int(rec[j])
            if j==i:raise ValueError('cycle')
        result.setdefault(j,[]).append(i)
    return list(result.values())

def test_supply(a,bed,b,supply,q,ids,donor,best,mask):
    i=ids[mask]
    best=best[mask]
    j=donor[i]
    tag=np.full(len(i),'measured','U16')
    def reject(where,msg):tag[where&(tag=='measured')]=msg
    reject(j<0,'no_donor')
    reject((a.members[j]>=0)|(b['l_mode'][j]==1),'pond_or_ice')
    reject(a.inverse[j]<0,'no_daily')
    dz=bed.z[j]-bed.z[i]
    reject(dz<=0,'nonpositive')
    reject((b['l_H'][j]>0)|(b['l_H'][i]>0),'thin_ice')
    annual=supply['Q'][j]/YEAR
    fast=supply['Qfast'][j]/YEAR
    reject((annual<=0.)|(fast<0.)|(fast>annual+1.e-10),'partition')
    flow=q[:,a.inverse[j]]
    minimum=np.min(flow,axis=0)
    reject(minimum<=0,'no_flow')
    reject(minimum>annual+3*fast,'overbank')
    k=np.flatnonzero(tag=='measured')
    energy=np.full(len(i),np.nan)
    if len(k):
        w,H,h,u=sections(annual[k],np.minimum(fast[k],annual[k]),dz[k],b['l_len'][j[k]],minimum[k])
        energy[k]=dz[k]+h+u*u/(2.*G)
    inspect=(best[:,10]<=-30.)|(energy>=best[:,0])
    rows=[]
    index={int(p):t for t,p in enumerate(k)}
    for p in np.flatnonzero(inspect):
        r=dict(node=i[p],donor=j[p],status=str(tag[p]),xy=bed.xy[i[p]],
           drop60_m=-best[p,10],drop40_m=-best[p,7],required_head_m=best[p,0],
           ideal_xy_delta=best[p,1:3],ideal_rise_m=best[p,3],
           nearest30_m=best[p,4] if np.isfinite(best[p,4]) else None,
           origin_minimum_m3s=q[:,a.inverse[i[p]]].min())
        if p in index:
            t=index[p]
            r.update(head_m=energy[p],approach_dz_m=dz[p],donor_minimum_m3s=minimum[p],
               day_index=np.argmin(flow[:,p]),depth_m=h[t],bank_width_m=w[t],bank_depth_m=H[t],
               nominal=bed.flight(j[p],i[p],h[t],u[t]),
               favorable=bed.flight(j[p],i[p],h[t],np.sqrt(2*G*(energy[p]-h[t]))))
        rows.append(r)
    valid=energy[k]-best[k,0]
    screen=best[:,10]<=-30.
    return dict(stations=len(i),measured=len(k),status=dict(Counter(tag.tolist())),
       drop40=(best[:,7]<=-30.).sum(),drop60=screen.sum(),reach_groups=clusters(i[screen],b['l_rec']),
       enough_head=(valid>=0.).sum(),greatest_head_surplus_m=valid.max() if len(k) else None,
       measurements=rows)

def run(w,s,survey,out):
    a=check(w,s,'season')
    obs=read(survey)
    if a.first!=730 or a.manifest['ledger']!=obs['ledger']:raise ValueError('dates')
    raw=w/'primary'/str(s)/'stage6.npz'
    with np.load(raw) as f,np.load(w/'supply'/f'{s}-new.npz') as g:
        b={k:f[k] for k in ['l_mode','l_ocean','l_rec','l_len','l_H']}
        bed=Surface(f['xy'],f['f_bed'],f['tri'])
        supply={k:g[k] for k in ('Q','Qfast','fast','returns')}
    r=b['l_rec']
    land=b['l_ocean']==0
    donors=np.flatnonzero(land)
    q=supply['Q']
    err=verify((q-supply['fast']-supply['returns']-np.bincount(r[land],q[land],minlength=len(r)))/YEAR,1.e-8)
    order=donors[np.lexsort((donors,q[donors]))][::-1]
    target,k=np.unique(r[order],return_index=True)
    donor=np.full_like(r,-1)
    donor[target]=order[k]
    dates=list(series(a))
    arms=[np.vstack([getattr(day,key) for day in dates]) for key in ('Q','dry')]
    del dates
    ordinary=(a.mode!=1)&~a.wet&~a.sea
    keep=[ordinary&(q.min(0)>=.03) for q in arms]
    mask=keep[0]|keep[1]
    ids=a.obs[mask]
    best,_,_,margin,_=disk.scan(raw,ids)
    if np.any(margin<60.):raise ArithmeticError('support')
    result=dict(seed=s,terrain=digest(raw),survey=digest(survey),annual_balance_m3s=err,code=digest(Path(__file__)))
    for key,q,chosen in zip(['full','empty'],arms,keep):
        row=test_supply(a,bed,b,supply,q,ids,donor,best,chosen[mask])
        expected=obs['relief']['all_days_and_drop' if key=='full' else 'empty_all_days_and_drop']
        if row['drop60']!=expected:raise ArithmeticError('census')
        result[key]=row
        print(s,key,row['stations'],row['status'],row['reach_groups'],row['enough_head'],flush=True)
    write(out,result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('survey',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
