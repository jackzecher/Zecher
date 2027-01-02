"""Compare year-3 pond discharges with free energy at the complete rim."""
from pathlib import Path
from types import SimpleNamespace
import csv,json,sys,gzip,io
import numpy as np
from response import BASE,WATCH,controls,trial,audit,score,write,model
from census import parts
from fence import evaluate,integrate,perimeter,K
from outlet import DAY


def boundary(path,a):
    with np.load(path) as f:
        t,z,xy,w,ice,sea,p,nb=[f[k] for k in ['tri','f_bed','xy','l_w','l_H','l_ocean','p','nb']]
    z=z+np.where(ice>5,ice,0.)
    wet=(w>z)&(sea==0)
    pools=sorted(parts(np.flatnonzero(wet),lambda i:nb[p[i]:p[i+1]]),key=lambda v:v[0])
    assert np.array_equal(a.ids,np.array([v[0] for v in pools]))
    owner=np.full(len(w),-1,int)
    for j,v in enumerate(pools):owner[v]=j
    faces=[[] for _ in pools]
    for tri in t[wet[t].any(1)]:
        indexes=set(owner[tri])-{-1}
        assert len(indexes)==1
        faces[indexes.pop()].append(tri)
    groups=[perimeter(xy,z,patch,i,w[v]) for patch,i,v in zip(faces,a.spill,a.ids)]
    ptr=np.r_[0,np.cumsum(list(map(len,groups)))]
    edges=np.vstack(groups)
    assert all(np.min(g[:,0])==0 for g in groups)
    return edges,ptr


def rate(h,width):return 1.6*width*h**1.5


def restore(source,seed,a,rows):
    h=np.maximum(a.stock-a.old_cap,0.)/np.where(a.old_area>0.,a.old_area,1.)
    q=rate(h,a.old_width)
    flags=np.array([int(r['legacy_n'])==1 for r in rows])
    idx=np.load(source/str(seed)/'sites.npz')['ids']
    ref=np.load(source/str(seed)/'q-2.npy',mmap_mode='r')
    ids=np.array([int(r['legacy_roots']) if b else -1 for b,r in zip(flags,rows)])
    keep=flags&np.isin(ids,idx)
    match=ref[:,np.searchsorted(idx,ids[keep])]
    err=abs(match.astype(float)-q[:,keep])
    # Source q is archived in binary32. Inverting end-of-step storage
    # can lose precision when Q*dt was much larger than the stock.
    tol=abs(np.spacing(match).astype(float))*.5+1e-9
    if np.any(err>tol):raise ValueError(('height inversion',np.max(err-tol)))
    return q,h,flags,dict(gauges=int(keep.sum()),records=int(err.size),
                          max_m3_s=float(err.max()),max_over_half_ulp=float((err-tol+1e-9).max()))


def summarize(q,h,out,keep):
    if not np.isfinite(out[:,:,:2]).all():raise ArithmeticError('bad flow')
    x=(q>0)&keep
    data={}
    for y in [0.,.008,.030]:
        m=x&(q>=y)
        item=dict(n=int(m.sum()),basins=int(m.any(0).sum()),q_m3_s=float(q[m].sum()))
        for i,key in enumerate(['whole','assigned']):
            limit=out[:,:,i]
            required=out[:,:,i+2]
            exceed=m&(q>limit*(1.+1.e-9)+1.e-12)
            feasible=exceed&np.isfinite(required)
            delta=required[feasible]-h[feasible]
            item[key]=dict(fail=int(exceed.sum()),basins=int(exceed.any(0).sum()),
                     deficit_m3_s=float(np.maximum(q[m]-limit[m],0.).sum()),
                     no_edge=int((exceed&~feasible).sum()),
                     fail_by_mm={str(u):int((exceed&(required>h+.001*u)).sum())
                                 for u in (1,10,50,100,250)},
                     extra_head_m=np.quantile(delta,[0.,.5,.95,1.]).tolist() if len(delta) else [])
        data[str(int(y*1000))]=item
    return data


def compact_csv(path,rows):
    raw=io.StringIO()
    writer=csv.DictWriter(raw,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
    path.write_bytes(gzip.compress(raw.getvalue().encode(),mtime=0))


def run(release,source,inputs,dest,seed):
    raw=release/str(seed)/'stage6.npz'
    dest.mkdir(exist_ok=True,parents=True)
    a=SimpleNamespace(**dict(np.load(inputs/f'{seed}-inflow.npz')))
    assert model.sha(raw)==json.loads((inputs/f'{seed}-inflow.json').read_bytes())['sha']
    with gzip.open(BASE/f'G13-{seed}.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    fields={k:np.array([float(v[k]) for v in rows]) for k in ['sill_area','sill_m3','level_m']}
    edges,ptr=boundary(raw,a)
    geom=controls(raw,a,rows)
    dis,h0,single,check=restore(source,seed,a,rows)
    tally=np.array([int(r['legacy_n']) for r in rows])
    keep=np.arange(365)[:,None]>=30
    represent=tally>0
    narrow=np.add.reduceat(edges[:,3],ptr[:-1])
    report=dict(seed=seed,basins=len(rows),represented=int(represent.sum()),
                singles=int(single.sum()),empty_outlets=int((narrow==0).sum()),
                checked=check,observations={},trials={})
    record=[dict(id=int(a.ids[i]),groups=int(tally[i]),n=ptr[i+1]-ptr[i],at_sill=int(narrow[i]),
                 length=edges[ptr[i]:ptr[i+1],2].sum()) for i in range(len(rows))]
    targets=[]
    days=[54,268]
    watched=np.flatnonzero(np.isin(a.ids,WATCH[seed]))
    for mode in ['original','groups','storage']:
        if mode=='original':
            q,h,active=dis,h0,single
        else:
            _,flow,stock,h,_=trial(a,fields,geom,mode,1,True)
            q=flow/DAY
            active=represent
            np.testing.assert_allclose(rate(h,a.old_width)[:,active],q[:,active],rtol=1.e-10,atol=1.e-10)
        q=np.where(active,q,0.)
        h=np.where(active,h,0.)
        out=evaluate(q,h,edges,ptr)
        control=dict(single=summarize(q,h,out,keep&single))
        if mode!='original':control['multiple']=summarize(q,h,out,keep&(tally>1))
        report['observations'][mode]=control
        for j,r in enumerate(record):
            fail=(q[30:,j]>out[30:,j,0]*(1.+1e-9)+1e-12)
            r[mode+'_positive']=int((q[30:,j]>0).sum())
            r[mode+'_fail']=int(fail.sum())
            r[mode+'_missing_head']=float(np.maximum(0.,out[30:,j,2]-h[30:,j]).max())
        for j in watched:
            assert single[j]
            for t in days:
                targets.append(dict(basin=int(a.ids[j]),day=t,model=mode,rate=q[t,j],h=h[t,j],
                    ideal=out[t,j,0],saddle=out[t,j,1],min_head=out[t,j,2],saddle_head=out[t,j,3]))
    for local in [False,True]:
        for steps in [1,4]:
            q,hist,e,h,res=integrate(a.order,a.down,a.local,a.weight,a.pet,
                                      fields['sill_m3'],fields['sill_area'],steps,edges,ptr,local)
            sea=a.direct+q[:,a.down<0].sum(1)
            check=audit(a,q,hist,e,sea)
            key=('saddle' if local else 'whole')+'_'+str(steps)
            check.update(gauges=score(q[30:],a.outflow[30:]),sea=score(sea[30:],a.led[30:,17]),
                       net=float(sea[30:].sum()/a.led[30:,17].sum()-1.),
                       max_rating_residual_m3=res,peak_m=float(h.max()))
            if steps==1:q1=q
            else:check['substeps']=score(q[30:],q1[30:])
            report['trials'][key]=check
            for j in watched:
                for t in days:
                    targets.append(dict(basin=int(a.ids[j]),day=t,model=key,rate=q[t,j]/DAY,h=h[t,j]))
    write(dest/f'{seed}-fixed.csv',targets)
    compact_csv(dest/f'{seed}-individual.csv.gz',record)
    (dest/f'{seed}-bounds.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(seed,check['node_error'],flush=True)


if __name__=='__main__':
    for s in (281115,321492):
        run(*map(Path,sys.argv[1:]),s)
