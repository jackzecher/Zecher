"""Route the measured mobile source again on the two conforming survey meshes."""
from pathlib import Path
import sys,ctypes as ct,argparse,json
from types import SimpleNamespace as NS
import numpy as np
from scipy.sparse import csr_matrix
from audit import HOME,SEEDS,digest,write,YEAR,rooted
from fine_pair import surface
from mosaic import area
sys.path.insert(0,str(HOME/'g14/lakes'))
from census import geometry

def graph(xy,tri,rim):
    n=len(xy)
    src=tri.ravel()
    dst=tri[:,[1,2,0]].ravel()
    f=csr_matrix((np.ones(len(src),np.int8),(src,dst)),shape=(n,n))
    f=f.maximum(f.T).tocsr()
    f.sort_indices()
    i=np.repeat(np.arange(n,dtype=np.int32),np.diff(f.indptr))
    j=f.indices
    d=xy[i]-xy[j]
    lengths=np.hypot(d[:,0],d[:,1])
    if (lengths<=0.).any():raise ValueError('edge length')
    return NS(p=f.indptr,nb=j,L=lengths,rim=np.pad(rim,(0,n-len(rim))))

def route(lib,mesh,bed,ice,local):
    n=len(bed)
    sea=np.zeros(n,'u1')
    head=np.zeros(n)
    rec=np.zeros(n,'i4')
    length=np.zeros(n)
    order=np.zeros(n,'i4')
    x=[mesh.p,mesh.nb,mesh.L,bed,ice,mesh.rim,sea,head,rec,length,order]
    types=['i4','i4','f8','f8','f8','u1','u1','f8','i4','f8','i4']
    if any(a.dtype!=np.dtype(t) or not a.flags['C_CONTIGUOUS'] for a,t in zip(x,types)):
        raise ValueError([(a.dtype,a.flags['C_CONTIGUOUS']) for a in x])
    if len(mesh.p)!=n+1 or mesh.p[-1]!=len(mesh.nb) or len(mesh.L)!=len(mesh.nb) or len(ice)!=n or len(mesh.rim)!=n:
        raise ValueError('buffer')
    p=[ct.c_void_p(v.ctypes.data) for v in x]
    if lib.route(n,*p[:6],ct.c_double(0.),*p[6:])!=n:raise ArithmeticError('incomplete flood')
    sea=sea.astype(bool)
    basin=rooted(rec,order,sea)
    if np.any(head< head[rec]):raise ArithmeticError('uphill water')
    if np.any((~sea)&(head<bed+ice)) or not np.all(sea[mesh.rim!=0]):
        raise ArithmeticError('flood datum')
    q=np.zeros(n)
    if not (len(local)==n and local.dtype==np.float64 and local.flags['C_CONTIGUOUS'] and (local>=0).all()):
        raise ValueError('local supply')
    lib.accum(n,ct.c_void_p(rec.ctypes.data),ct.c_void_p(order.ctypes.data),
        ct.c_void_p(local.ctypes.data),ct.c_void_p(q.ctypes.data))
    err=np.abs(local+np.bincount(rec[~sea],q[~sea],minlength=n)-q)
    expected=np.bincount(rec[basin],local,minlength=n)
    gap=np.abs(expected[sea]-q[sea])
    if not np.isfinite(q).all() or max(err.max(),gap.max())>1.e-4:raise ArithmeticError('annual account')
    depth=np.where(sea,0.,head-(bed+ice))
    wet=depth>0.
    contact=wet|wet[rec]
    survey=dict(positive_depth=int(wet.sum()),deepest_m=float(depth.max()),ocean=int(sea.sum()),
        internal_rises_over_8cm=int(((~sea)&(~sea[rec])&(q>=.03*YEAR)&(bed[rec]-bed>.08)).sum()),
        dry_surface_rises_above_8cm=int(((~contact)&(~sea[rec])&(bed[rec]+ice[rec]-bed-ice>.08)).sum()),
        supply_m3yr=local.sum(),marine_m3yr=q[sea].sum(),largest_vertex_error_m3yr=err.max(),
        largest_terminal_error_m3yr=gap.max())
    return NS(sea=sea,rec=rec,head=head,depth=depth,q=q,basin=basin,order=order,info=survey)

def capacity(s,tri,xy,z):
    active=s.depth>0
    t=tri[active[tri].any(axis=1)]
    level=np.max(np.where(active[t],s.head[t],-np.inf),axis=1)
    if np.any(active[t]&(level[:,None]!=s.head[t])):raise ArithmeticError('disjoint levels')
    dep=level[:,None]-z[t]
    if not np.array_equal(dep>0,active[t]):raise ArithmeticError('flood boundary')
    a,v=geometry(dep,area(xy,t))
    return dict(area_m2=a.sum(),volume_m3=v.sum(),faces=len(t))

def affected(mesh,raw,rec):
    # Independent reconstruction of every changed native-link contact.
    # The mosaic archive contains the parent weights of every new point.
    n=len(rec)
    u=mesh['vertex']
    w=mesh['bary']
    ids=mesh['ids']
    dh=np.zeros(n+len(u))
    dh[ids]=mesh['changes']
    rows=(np.abs(dh[n:])>1.e-10)&(w==0.).any(axis=1)
    points,slots=np.nonzero(w[rows]!=0.)
    endpoints=u[rows][points,slots].reshape(-1,2)
    touched=set()
    for a,b in endpoints:
        if rec[a]==b:touched.add(int(a))
        if rec[b]==a:touched.add(int(b))
    touched.update(np.flatnonzero((raw['l_ocean']==0)&(np.maximum(abs(dh[:n]),abs(dh[rec]))>1.e-10)).tolist())
    return sorted(touched)

def trace(live,i,j,xy):
    seq=[i]
    while seq[-1]!=j and not live.sea[seq[-1]]:
        seq.append(int(live.rec[seq[-1]]))
        if len(seq)>len(xy):raise ArithmeticError('cycle')
    limit=np.array(seq)
    return dict(first=seq[1],terminal=int(live.rec[live.basin[i]]),rejoins=bool(seq[-1]==j),
        steps=len(seq)-1,metres=np.linalg.norm(np.diff(xy[limit],axis=0),axis=1).sum(),
        at_source_m3s=live.q[i]/YEAR,at_recipient_m3s=live.q[j]/YEAR,
        min_on_path_m3s=live.q[limit].min()/YEAR,deepest_path_m=live.depth[limit].max(),
        path=seq[:32])

def compare(a,b,count):
    i=np.arange(count)
    fix=a.sea[i]|b.sea[i]
    return dict(marine_changes=int(np.count_nonzero(a.sea[i]!=b.sea[i])),
        receiver_changes=int(np.count_nonzero(a.rec[i]!=b.rec[i])),
        terminal_changes=int(np.count_nonzero(a.rec[a.basin[i]]!=b.rec[b.basin[i]])),
        largest_abs_stage_change_m=np.max(abs(a.head[i]-b.head[i])),
        largest_abs_change_m3s=np.max(abs(a.q[i]-b.q[i]))/YEAR,
        over_30Ls_lost=int(((a.q[i]>=.03*YEAR)&(b.q[i]<.03*YEAR)&~fix).sum()),
        over_30Ls_gained=int(((a.q[i]<.03*YEAR)&(b.q[i]>=.03*YEAR)&~fix).sum()))

def run(root,seed,which,out):
    m=surface(root,seed,which)
    folder=root/'wood'/str(seed)/which
    so=root/'build/engine/land.so'
    lib=ct.CDLL(str(so.resolve()))
    lib.accum.restype=None
    xy,tr,z=m.opening
    xx,tt,zz=m.closing
    n=len(xy)
    with np.load(m.raw) as f,np.load(folder/'mesh.npz') as pack,np.load(root/'supply'/f'{seed}-new.npz') as water:
        if str(water['input_sha256'])!=m.meta['raw']:raise ValueError('wrong annual water')
        thickness=f['l_H']
        ice=np.where(thickness>5.,thickness,0.)  # Exact closing hydro survey.
        local=water['fast']+water['returns']
        survey=json.loads(m.raw.with_suffix('.json').read_text())
        if (survey['survey_sea']!=0 or survey['time']!=0 or survey['files'][m.raw.name]!=m.meta['raw']):
            raise ValueError('sea time or survey')
        original=NS(p=f['p'],nb=f['nb'],L=f['L'],rim=f['rim'].astype('u1'))
        native=route(lib,original,z,ice,local)
        for u,v in ((native.rec,f['l_rec']),(native.order,f['l_ord']),(native.sea,f['l_ocean']),(native.head,f['l_w'])):
            np.testing.assert_array_equal(u,v)
        np.testing.assert_allclose(native.q,water['Q'],atol=1.e-5,rtol=1.e-11)
        newice=np.r_[ice,np.sum(ice[pack['vertex']]*pack['bary'],axis=1)]
        before=zz.copy()
        before[pack['ids']]-=pack['changes']
        # Restore native heights exactly for the null refinement.
        before[:n]=z
        before[n:]=np.einsum('ij,ij->i',z[pack['vertex']],pack['bary'])
        hits=affected(pack,f,native.rec)
        if len(hits)!=m.meta['crossing']['original_links_touched']:raise ValueError('missing contacts')
    native.info.update(capacity(native,tr,xy,z+ice))
    mesh=graph(xx,tt,original.rim)
    newlocal=np.pad(local,(0,len(xx)-n))
    a=route(lib,mesh,before,newice,newlocal)
    b=route(lib,mesh,zz,newice,newlocal)
    for result,bed in [(a,before),(b,zz)]:
        result.info.update(capacity(result,tt,xx,bed+newice))
    if not np.array_equal(a.sea,b.sea):raise ArithmeticError('marine shore changed by dry transfer')
    links=[]
    for i in hits:
        j=int(native.rec[i])
        u=trace(a,i,j,xx)
        v=trace(b,i,j,xx)
        links.append(dict(i=i,j=j,old_q=native.q[i]/YEAR,control=u,post=v))
    prominent=[r for r in links if r['old_q']>=.03]
    report=dict(seed=seed,original=m.meta['raw'],mesh=m.meta['mesh'],engine=digest(so),
        code=digest(Path(__file__)),native=native.info,refined=a.info,after=b.info,
        refinement_effect=compare(native,a,n),event_effect=compare(a,b,len(xx)),
        affected=len(links),before_rejoin=sum(x['control']['rejoins'] for x in links),
        after_rejoin=sum(x['post']['rejoins'] for x in links),above_30Ls=prominent)
    out.mkdir(exist_ok=False)
    with (out/'route.npz').open('xb') as dest:
        np.savez_compressed(dest,seed=seed,mesh=m.meta['mesh'],rec=b.rec,stage=b.head,sea=b.sea,
            flow=b.q/YEAR,depth=b.depth,oldrec=a.rec,olddepth=a.depth,oldflow=a.q/YEAR)
    report['route']=digest(out/'route.npz')
    with (out/'contacts.json').open('x') as f:json.dump(links,f,allow_nan=False)
    report['contacts']=digest(out/'contacts.json')
    write(out/'after.json',report)
    print(seed,report['refinement_effect'],report['event_effect'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('which')
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
