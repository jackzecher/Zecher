"""Independent topological pass with source labels on the actual daily water budgets.

Incoming boundary flows have no attributed upstream generation mechanism.
Only loss of the explicitly tracked, finite ice stock counts as ice melt.
"""
import argparse, json, csv, hashlib, math
from pathlib import Path
import numpy as np
from numba import njit

TAGS=['boundary','melt','other_on_ice_footprint','local_elsewhere','initial_pond']
def sha(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()

@njit(cache=True)
def discharge(total,cap,area,width):
    if total<=cap:return 0.
    # Direct bisection on outflow volume. No shared Newton code or
    # initialization from the quantity being checked.
    lo=0.;hi=total-cap
    for _ in range(62):
        mid=(lo+hi)/2
        d=(total-cap-mid)/area
        if 86400.*1.6*width*d**1.5>mid:lo=mid
        else:hi=mid
    return (lo+hi)/2

@njit(cache=True)
def calculate(r,storage,src,area,cap,width,old,pet,hidden,external,ext):
    n=len(r)
    count=np.zeros(n,np.int32)
    ready=np.empty(n,np.int32)
    seen=np.zeros(n,np.int32)
    for i in range(n):
        if i!=r[i]:count[r[i]]+=1
    for k in range(len(external)):
        if ext[k]>=691.2:seen[external[k]]+=1
    q=src.copy()
    sea=np.zeros(len(src[0]));loss=sea.copy()
    starts=np.zeros(n,np.bool_)
    a=0;b=0
    for i in range(n):
        if count[i]==0:
            ready[b]=i;b+=1
    while a<b:
        i=ready[a];a+=1;j=r[i]
        if j==i:
            for k in range(len(sea)):sea[k]+=q[i,k]
            continue
        v=q[i].sum()+storage[i].sum()
        if v>0:
            evap=min(v,area[i]*pet[i]) if old[i] else 0.
            out=discharge(v-evap,cap[i],area[i],width[i]) if (old[i] or cap[i]>0.) else v
            w=max(0.,v-evap-out)
            for k in range(len(sea)):
                share=(q[i,k]+storage[i,k])/v
                loss[k]+=share*evap
                storage[i,k]=share*w
                q[i,k]=share*out
                q[j,k]+=q[i,k]
            if out>=691.2 and not hidden[i]:
                starts[i]=seen[i]==0
                seen[j]+=1
        count[j]-=1
        if count[j]==0:
            ready[b]=j;b+=1
    if a!=n:raise ValueError('cycle')
    return q,loss,sea,starts

def unpack(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)

def run(release,out,seed,ny,mode):
    d=out/str(seed)
    plan=json.loads((d/'matched.json').read_text())
    obs=mode+'-closing-stored'
    raw=release/str(seed)/'stage6.npz'
    if sha(raw)!=plan['sha'] or ny!=len(plan['years']):raise ValueError('unpaired')
    a=unpack(d/'domain.npz')
    idx,inc=a['idx'],a['inc'];n=len(idx)
    with np.load(raw) as arch:
        r0=arch['l_rec'];bed=arch['f_bed'][idx];area=arch['area'][idx]
        pr=arch['l_mode'][idx]==1
        p,nb,fw=arch['p'],arch['nb'],arch['fw']
        original=np.searchsorted(idx,r0[idx])
        inputs=np.searchsorted(idx,r0[inc])
        np.testing.assert_array_equal(idx[inputs],r0[inc])
        np.testing.assert_array_equal(idx[original],r0[idx])
        if np.any(arch['l_mode'][inc]==1):raise ValueError('glacier outside tracer')
    ix=np.flatnonzero(pr)
    np.testing.assert_array_equal(idx[ix],a['ix'])
    root=a['old_pool']==idx;target=int(np.searchsorted(idx,plan['first']))
    if idx[target]!=plan['first']:raise ValueError('absent target')
    with (d/(obs+'.csv')).open() as f:oracle=list(csv.DictReader(f))
    # PET seasonality is a forcing. Keep the primary series, not the pond equation.
    from path import model
    ice=a['initial'].copy()
    storage=np.zeros((n,len(TAGS)))
    storage[:,4]=a['old_store']
    start=storage.sum(0)
    init=ice@area[ix]
    max_balance=max_diff=max_gauge=clamp=0.
    cells=np.zeros((ny*365,n),'f4');heads=np.zeros_like(cells,dtype=bool)
    water=np.zeros((ny*365,n),'f4');chunks=[]
    for i in range(ny):
        f=d/f'inputs-{i}.npz'
        if sha(f)!=plan['years'][i]['archive']:raise ValueError('wrong source')
        u=unpack(f)
        if mode!='frozen':
            g=unpack(d/f'geo-{mode}-{i}.npz')
            np.testing.assert_array_equal(g['stock'],u['wet'])
        for h in range(365):
            t=365*i+h
            W=u['wet'][h];liberated=(ice-W)*area[ix]
            ice=W
            if (liberated<0).any():raise ValueError('ice gained')
            qin=u['local'][h]
            if (liberated-qin[ix]).max()>1.e-8:raise ArithmeticError('source is not direct runoff')
            src=np.zeros_like(storage)
            np.add.at(src[:,0],inputs,u['edges'][h])
            # Roundoff can exceed the exact local yield by about 1e-12 cubic metres.
            src[ix,1]=np.minimum(liberated,qin[ix])
            clamp+=float(np.sum(liberated-src[ix,1]))
            src[ix,2]=qin[ix]-src[ix,1]
            src[~pr,3]=qin[~pr]
            width=a['old_width'].copy()
            foot=a['old_area'].copy()
            cap=a['old_store'].copy()
            if mode=='frozen':
                r=original;hidden=pr.copy()
            else:
                r=g['rec'][h+1]
                exposed=np.zeros(n);exposed[ix]=W
                hidden=exposed>0.
                new=(g['mode'][h+1]==2)&(a['old_pool']<0)
                cap[new]=(g['stage'][h+1,new]-bed[new]-exposed[new])*area[new]
                foot[new]=area[new]
                for k in np.flatnonzero(new):
                    sl=slice(p[idx[k]],p[idx[k]+1])
                    wi=fw[sl][nb[sl]==idx[r[k]]]
                    if len(wi)!=1 or wi[0]<=0:raise ValueError('invalid sill')
                    width[k]=wi[0]
            prior=storage.sum(0)
            tags,evap,delivered,starts=calculate(r,storage,src,foot,cap,width,root,
                                 a['pet']*model.WEIGHT[h],hidden,inputs,u['edges'][h])
            level=storage.sum(0)
            residual=abs(prior+src.sum(0)-evap-delivered-level)
            if residual.max()>1e-6 or storage.min()<0 or not np.isfinite(tags).all():raise ArithmeticError('tag closure')
            max_balance=max(max_balance,float(residual.max()))
            o=oracle[t]
            bulk=tags.sum(1)
            if mode=='frozen':max_gauge=max(max_gauge,float(abs(bulk-u['ref'][h]).max()))
            daydiff=max(abs(86400*float(o['source'])-bulk[target]),
                   abs(float(o['inventory'])-storage[~root].sum()),
                   abs(86400*float(o['largest'])-bulk[starts].max(initial=0.)))
            if int(o['origin_start'])!=int(starts[target]) or daydiff>1.e-6:raise ArithmeticError(('different',t,daydiff))
            max_diff=max(max_diff,float(daydiff))
            cells[t]=bulk/86400.
            heads[t]=starts
            water[t]=storage.sum(1)
            chunks.append((tags[target],src.sum(0),delivered,evap,level,starts[target],float(ice@area[ix]),
                           starts.sum(),tags[starts,1].sum(),bulk[starts].sum()))
    srcs,input_,sea_,ev_,inventory,isfirst,iceleft,counts,origm,origq=map(np.asarray,zip(*chunks))
    if abs(input_[:,1].sum()+iceleft[-1]+clamp-init)>1.e-7:raise ArithmeticError('glacial stock')
    summary=dict(seed=seed,closure_m3=max_balance,original_error_m3=max_gauge,
                primary_error_m3=float(max_diff),melt_roundoff_m3=clamp,initial_ice_m3=init,
                days=ny*365,site=int(idx[target]),tag_order=TAGS)
    for z,k in [('all',0),('observed',730)]:
        if k>=len(chunks):continue
        summ=lambda v:v[k:].sum(0)
        q=summ(srcs)
        summary[z]=dict(initial_m3=(start if k==0 else inventory[k-1]).tolist(),
            input_m3=summ(input_).tolist(),out_m3=summ(sea_).tolist(),evaporated_m3=summ(ev_).tolist(),
            end_m3=inventory[-1].tolist(),crossing_m3=q.tolist(),crossing_percent=(100*q/q.sum()).tolist(),
            empty_days=int(np.sum(iceleft[k:]==0.)),first_days=int(summ(isfirst)),
            first_days_all_sites=int(summ(counts)),daily_first_melt_m3=float(summ(origm)),daily_first_total_m3=float(summ(origq)))
    np.savez_compressed(d/f'{mode}-tags.npz',idx=idx,flow=cells,starts=heads,water=water,cross=srcs,
        source=input_,sea=sea_,evap=ev_,held=inventory,ice=iceleft)
    (d/f'{mode}-tags.json').write_text(json.dumps(summary,indent=1,allow_nan=False)+'\n')
    print(seed,mode,summary['observed']['crossing_percent'],max_diff,max_balance,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('release',type=Path);p.add_argument('out',type=Path);p.add_argument('seed',type=int)
    a=p.parse_args()
    for name in ['frozen','overburden']:run(a.release,a.out,a.seed,5,name)
