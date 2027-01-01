"""Prepare unchanged triangular windows, matched loose stock and daily supply."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse
import hashlib
import json
import resource
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEFAULT=ROOT/'runs/g14-transport'
VALLEY=HERE.parent/'valley'
sys.path.insert(1,str(VALLEY))
from terrain import digest,emit,SEEDS,YEAR
from water import area,connections,divide

DAYS=(54,268)
RADII=(60,120)
SELECTED=('draw1','peakCross','peakProduct','peakQ')


def arrays(path):
    with np.load(path,allow_pickle=False) as f:
        return NS(**{key:f[key] for key in f.files})


def source(o,ids,m,observed,q):
    """Reverse reachability entirely inside the patch. No path from an observer."""
    inside=np.zeros(len(o.bed),bool)
    inside[ids]=True
    reach=np.zeros_like(inside)
    center=int(m.source)
    reach[center]=True
    while True:
        passed=reach[o.rec[ids]]&~reach[ids]
        if not passed.any():
            break
        reach[ids[passed]]=True
    entering=np.flatnonzero(~inside&reach[o.rec]&~o.ocean)
    ordinary=entering[o.dry[entering]]
    measured=ordinary[observed[ordinary]>=0]
    result=dict(links=len(entering),ordinary=len(ordinary),gauged=len(measured),
                annual_entering=o.flow[entering].sum()/YEAR,
                annual_gauged=o.flow[measured].sum()/YEAR,
                target_q=q[:,observed[center]],issuer=center)
    if not len(measured):
        result['reason']='no gauged ordinary upstream crossing'
        return result,None
    source=measured[o.flow[measured].argmax()]
    target=o.rec[source]
    at=ids.searchsorted(target)
    if ids[at]!=target:
        raise ValueError('missing entry vertex')
    conn=connections(m.tri)
    out=conn[conn[:,1]<0,2:]
    entry=out[(out==at).any(1)]
    result.update(upstream=source,vertex=target,annual_source=o.flow[source]/YEAR,
                  edge_length=np.linalg.norm(o.xy[source]-o.xy[target]),
                  head_ceiling=o.bed[source],axis_elevation=o.bed[target],
                  height_drop=o.bed[source]-o.bed[target],
                  daily_q=q[:,observed[source]],perimeter_legs=len(entry))
    if len(entry)!=2:
        result['reason']='ambiguous perimeter'
        return result,None
    aperture=m.x[entry,:2]
    result.update(axis_xy=m.x[at,:2],aperture_xyz=m.x[entry],
                  plan_length=np.linalg.norm(aperture[:,1]-aperture[:,0],axis=1).sum())
    # Recover the full old downstream line for an independent departure test.
    # Labels at the boundary are historical observations only.
    current=target
    path=[]
    while current!=center:
        path.append(current)
        current=o.rec[current]
        if len(path)>len(ids) or not inside[current]:
            raise ArithmeticError('disconnected upstream path')
    path=np.asarray(path,'i4')
    return result,dict(aperture=aperture,lead=o.xy[path]-m.origin[:2],source_ids=path)


def widths(path,origin,xy):
    from scipy.spatial import cKDTree
    sys.path.insert(1,str(ROOT/'connected'))
    from convey import unpack
    hd,body,a=unpack(path)
    del body
    np.testing.assert_array_equal(hd['origin'],origin)
    knots=np.concatenate([np.arange(i,j-1,2) for i,j,_ in hd['rivers']])
    dist,nodes=cKDTree(xy).query(np.c_[a['rx'][knots],a['ry'][knots]]+origin,workers=1)
    if dist.max()>.005 or len(np.unique(nodes))!=len(nodes):
        raise ValueError('mismatched upstream knots')
    return {int(i):a['rw'][k:k+3] for i,k in zip(nodes,knots)}


def prepare(seed,states,controls,legacy,daily,work):
    from scipy.spatial import cKDTree
    root=daily/str(seed)
    if not (root/'year-2.npz').exists() or not (root/'state-2.npz').exists():
        raise ValueError('S1 year incomplete')
    ref=VALLEY/'evidence'/f'{seed}-network.json'
    book=json.loads(ref.read_text())
    site_plan=json.loads((root/'plan.json').read_text())
    archive=states/str(seed)/'stage6.npz'
    binary=controls/f'{seed}.bin'
    if not (site_plan['input_sha256']==digest(archive)==book['state_sha256'] and
            digest(binary)==book['pairing']['binary_sha256'] and
            digest(ref)==digest(legacy/ref.name)):
        raise ValueError('foreign source geometry')
    if (site_plan['steps'],site_plan['weather'],site_plan['instant'],site_plan['dry'],
            site_plan['years'],site_plan['mobility'])!=(1,20270101,False,False,5,1.):
        raise ValueError('unexpected S1 design')
    with np.load(archive,allow_pickle=False) as f:
        o=NS(xy=f['xy'],ocean=f['l_ocean'].astype(bool),bed=f['f_bed'],sed=f['f_sed'],
              flow=f['l_Q'],rec=f['l_rec'])
        o.dry=~o.ocean&(f['l_mode']==0)&(o.bed==f['l_w'])
    index=widths(binary,book['pairing']['origin_m'],o.xy)
    stations=arrays(root/'sites.npz')
    for k in ('xy','bed','rec'):
        np.testing.assert_array_equal(getattr(stations,k),getattr(o,k)[stations.ids])
    observed=np.full(len(o.bed),-1,'i4')
    observed[stations.ids]=np.arange(len(stations.ids))
    series=np.load(root/'q-2.npy',mmap_mode='r')
    if series.shape!=(365,len(stations.ids)):
        raise ValueError('wrong gauge count')
    q=series[list(DAYS)].astype(float)
    if not np.isfinite(q).all() or (q<0.).any():
        raise ArithmeticError('bad supply')
    daily_keys=('plan.json','sites.npz','q-2.npy','year-2.npz')
    report=dict(seed=seed,archive=book['state_sha256'],binary=digest(binary),network=digest(ref),
                command=digest(Path(__file__)),protocol=digest(HERE/'PLAN.md'),
                daily={k:digest(root/k) for k in daily_keys},post_spinup_days=DAYS,cases=[])
    tree=cKDTree(o.xy)
    for radius in RADII:
        for site in book['sample']['sites']:
            label=site['label']
            if radius>60 and label not in SELECTED:
                continue
            file=legacy/f'{seed}-{label}-{radius}.npz'
            m=arrays(file)
            if (int(m.source)!=site['donor'] or str(m.record)!=digest(ref) or observed[int(m.source)]<0):
                raise ValueError('wrong patch')
            dist,ids=tree.query(m.x[:,:2]+m.origin[:2],workers=1)
            if dist.max()>1.e-7 or not (np.diff(ids)>0).all() or not o.dry[ids].all():
                raise ValueError('different native support')
            np.testing.assert_allclose(o.bed[ids],m.x[:,2]+m.origin[2],rtol=0,atol=1.e-9)
            inlet,aux=source(o,ids,m,observed,q)
            registered=aux is not None
            mapped=False
            if not registered:
                aux=dict(aperture=np.empty((0,2,2)),lead=np.empty((0,2)),source_ids=np.empty(0,int))
            else:
                mapped=all(i in index for i in aux['source_ids'])
            leadwidth=np.concatenate([index[i] for i in aux['source_ids']]) if mapped and len(aux['source_ids']) else np.empty(0)
            sediment=o.sed[ids]
            if (sediment<0.).any():
                raise ArithmeticError('negative archive stock')
            xyz=np.c_[m.x,sediment]
            stock=(area(xyz,m.tri)*sediment[m.tri].mean(1)).sum()
            destination=work/f'{seed}-{label}-{radius}.npz'
            np.savez_compressed(destination,x=xyz,t=m.tri,origin=m.origin,ids=ids,
                center=m.center,old=m.old,ray=m.ray,bank=m.reach_widths,lead_width=leadwidth,
                margin=m.limit_edges,old_ok=m.old_ok,ray_ok=m.ray_ok,**aux)
            report['cases'].append(dict(label=label,site=site,radius=radius,stock=stock,
                inlet=inlet,registered=registered,mapped=mapped,legacy=digest(file),mesh=digest(destination)))
            print(seed,radius,label,'solid',float(stock),'entry',inlet.get('upstream','missing'),
                  inlet.get('daily_q',''),flush=True)
    emit(work/f'{seed}-inputs.json',report)
    print(seed,'KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


def tags(x,edges,parents):
    # An exterior subedge inherits the parent it lies along.
    p=x[edges,:2].mean(1)
    total=np.zeros(len(edges),'i4')
    for a,b in parents:
        u=b-a
        r=((p-a)@u)/(u@u)
        total+=((r>=0)&(r<=1)&(np.linalg.norm(p-a-r[:,None]*u,axis=1)<1.e-8))
    if (total>1).any():
        raise ValueError('multiple parent boundaries')
    return total==1


def mesh(work,seed,item,division,feed=False):
    root=work/f"{seed}-{item['label']}-{item['radius']}.npz"
    if digest(root)!=item['mesh'] or division<=0 or division&(division-1):
        raise ValueError('mesh signature')
    m=arrays(root)
    m.center=int(m.center)
    for _ in range(division.bit_length()-1):
        m.x,m.t=divide(m.x,m.t)
    m.area=area(m.x,m.t)
    m.conn=connections(m.t)
    m.boundary=m.conn[:,1]<0
    m.bc=m.boundary.astype('i4')
    edge=m.conn[m.boundary,2:]
    m.margin_mask=tags(m.x,edge,m.margin)
    m.aperture_mask=tags(m.x,edge,m.aperture)
    if m.aperture_mask.sum()!=division*len(m.aperture):
        raise ValueError('unmatched source')
    if feed:
        if not item['registered']:
            raise ValueError('no source available')
        m.bc[m.boundary]=np.where(m.aperture_mask,3,1)
    stock=m.area@m.x[m.t,3].mean(1)
    np.testing.assert_allclose(stock,item['stock'],atol=1.e-11,rtol=1.e-12)
    return m


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--legacy',type=Path,default=ROOT/'runs/g14-valley')
    p.add_argument('--daily',type=Path,default=ROOT/'runs/g14-seasons/primary')
    p.add_argument('--work',type=Path,default=DEFAULT)
    args=p.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    for s in SEEDS:
        prepare(s,args.states,args.controls,args.legacy,args.daily,args.work)
