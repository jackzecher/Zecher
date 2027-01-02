"""Fixed-datum comparison of emergent and submerged patches, at every outlet."""
import argparse, hashlib, json, sys
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'validation')]
from maturity import ocean, shoreline_file, E, xy, world
from measure import _accumulate, Field
FOUR=nd.generate_binary_structure(2,1)

def partition(points,sites,radius=500.):
    if len(sites)==0:
        return np.full(len(points),-1,'i4'),0
    d,j=cKDTree(sites).query(points,k=2)
    return np.where(d[:,0]<=radius,j[:,0],-1),int((d[:,1]<=radius).sum())

def counts(mask,sites,dx):
    area=dx*dx/1.e6
    p=xy(mask,dx)
    near,overlap=partition(p,sites)
    return dict(km2=len(p)*area,near_km2=float((near>=0).sum()*area),
                shared_km2=overlap*area,fraction_near=float((near>=0).mean()) if len(p) else None,
                unmatched_km2=float((near<0).sum()*area))

def contacts(mask,oldland,sites,dx,structure):
    if mask.shape!=oldland.shape or (mask&oldland).any():raise ValueError('overlapping layers')
    if np.any(mask[[0,-1],:]) or np.any(mask[:,[0,-1]]):raise ValueError('mask not confined')
    groups,n=nd.label(mask,structure)
    sizes=np.bincount(groups[mask],minlength=n+1)*dx**2
    # Components must attach to ground which was already dry and remains dry.
    edge=nd.binary_dilation(oldland,structure)&mask
    stable=np.zeros(n+1,bool)
    stable[groups[edge]]=True
    touches=[]
    spans=np.zeros(n+1,np.int32)
    for x,y in sites:
        c=int(np.floor(mask.shape[1]/2+x/dx))
        r=int(np.floor(mask.shape[0]/2-y/dx))
        if not (0<r<mask.shape[0]-1 and 0<c<mask.shape[1]-1):raise ValueError('outlet outside image')
        v=np.unique(groups[r-1:r+2,c-1:c+2][structure])
        valid=v[stable[v]]
        spans[valid]+=1
        touches.append(dict(components=int(len(valid)),attached_m2=int(sizes[valid].sum())))
    return dict(patches=int(n),largest_m2=int(sizes.max()),bank_attached_m2=int(sizes[stable].sum()),
                bank_and_mouth_m2=int(sizes[spans>0].sum()),
                shared_contact_m2=int(sizes[spans>1].sum()),touches=touches)

def read(root,work,seed):
    raw=root/str(seed)/'stage6.npz'
    out=work/str(seed)
    j=json.loads((out/'summary.json').read_text())
    if j['seed']!=seed or j['replay']!={'fields_checked':42,'max_error_by_changed_field':{}}:
        raise ValueError('unpaired control')
    with np.load(raw,allow_pickle=False) as z:
        if int(z['seed'])!=seed or z['t']!=0:raise ValueError('stage or seed')
        arr={k:z[k] for k in ('xy','area','tri','f_bed','f_sed','l_ocean','l_ord','l_rec','l_run','l_Q')}
    def subset(file,names):
        with np.load(out/(file+'.npz'),allow_pickle=False) as f:
            return NS(**{k:f[k] for k in names.split()})
    initial=subset('initial','xy area bed dry')
    for k in ('xy','area'):np.testing.assert_array_equal(getattr(initial,k),arr[k])
    ref=subset('reference','bed sed dry')
    off=subset('offshore','bed sed dry')
    for k in ('bed','sed'):np.testing.assert_array_equal(getattr(ref,k),arr['f_'+k])
    obs=subset('sources','fine coarse river_isolated fluvial_cross')
    rec=arr['l_rec']
    o=arr['l_ocean'].astype(bool)
    q=arr['l_Q']/31560000.
    area,_,_=_accumulate(arr['l_ord'],rec,initial.area,arr['l_run'],o)
    ix=np.flatnonzero((~o)&o[rec]&(area>=1.e6)&(q>.03))
    ix=ix[np.argsort(-q[ix],kind='stable')]
    sites=initial.xy[ix]-world.C
    with raw.open('rb') as f:identity=hashlib.file_digest(f,'sha256').hexdigest()
    archived=shoreline_file(raw,NS(t=0.),sites)
    outlets=[dict(node=int(i),first_sea=int(rec[i]),q_m3s=float(q[i]),km2=float(area[i]/1.e6),
                  east_m=float(x),north_m=float(y)) for i,(x,y) in zip(ix,sites)]
    return NS(initial=initial,ref=ref,off=off,tri=arr['tri'],obs=obs,sites=sites,seed=seed,
              outlets=outlets,identity=identity,archived=archived)

def measurement(a,dx,out=None):
    field=Field(a.initial.xy,a.tri,origin=6400.,n=25600//dx,dx=float(dx))
    def proj(x):return field(x).astype('f4')
    def dry(state,z):return (z>0)&(proj(state.dry)>=.5)
    z0,z,zoff=map(proj,[a.initial.bed,a.ref.bed,a.off.bed])
    old=ocean(z0)
    sea=ocean(z)
    margin=640//dx
    valid=np.zeros_like(sea)
    valid[margin:-margin,margin:-margin]=True
    shore=old&nd.binary_dilation(~old,E)&valid
    emergent=old&valid&dry(a.ref,z)
    sensitive=emergent&~dry(a.off,zoff)
    attached=dry(a.initial,z0)&dry(a.ref,z)&valid
    under=sea&valid&old
    gain=z-zoff
    ds=proj(a.ref.sed-a.off.sed)
    fluvial=proj((a.obs.fine+a.obs.coarse-a.obs.river_isolated)/a.initial.area)
    cross=proj(a.obs.fluvial_cross>0)>=.5
    if np.any((sensitive&under)|(sensitive&attached)):raise ValueError('overlapping classes')
    # Group complete patches under both adjacency conventions. Do not double
    # count a component that touches two or more mouths.
    edge=contacts(sensitive,attached,a.sites,dx,FOUR)
    diag=contacts(sensitive,attached,a.sites,dx,E)
    by=counts(sensitive,a.sites,dx)
    exposure=counts(emergent,a.sites,dx)
    earlier=counts(shore,a.sites,dx)
    closest,shared=partition(xy(sensitive,dx),a.sites)
    oldbank=cKDTree(xy(shore,dx))
    p=xy(sensitive,dx)
    dist=oldbank.query(p)[0] if len(p) else np.empty(0)
    near=cKDTree(p).query(a.sites)[0] if len(p) else np.full(len(a.sites),np.nan)
    # Restrict seabed nearest-neighbour checks to the union of the 500 m
    # windows for speed. Coordinates and distances use pixel centres.
    left=world.C-6400
    sub=np.zeros_like(sea)
    for x,y in a.sites:
        xx=int((x+left)/dx); yy=int((left-y)/dx); h=2+500//dx
        sub[max(0,yy-h):yy+h,max(0,xx-h):xx+h]=True
    sub&=under
    under_j,under_shared=partition(xy(sub,dx),a.sites)
    av=dx*dx
    rows=[]
    e=edge.pop('touches')
    g=diag.pop('touches')
    gz,th,gd=fluvial[sensitive],cross[sensitive],gain[sensitive]
    ex,dep,through=gain[sub],ds[sub],fluvial[sub]
    for k,site in enumerate(a.outlets):
        chosen=closest==k
        mask=under_j==k
        rows.append(dict(**site,edge=e[k],diagonal=g[k],nearest_m=float(near[k]) if np.isfinite(near[k]) else None,
             exclusive_m2=int(chosen.sum()*av),max_old_shore_distance_m=float(dist[chosen].max(initial=0)),
             direct_deposition_m2=int((chosen&(gz>0)).sum()*av),
             necessary_fluvial_step_m2=int((chosen&th).sum()*av),
             paired_bed_gain_m3=float(gd[chosen].sum(dtype='f8')*av),
             submerged_m2=int(mask.sum()*av),submerged_direct_m2=int((mask&(through>0)).sum()*av),
             submerged_gross_delivery_m3=float(through[mask].sum(dtype='f8')*av),
             submerged_bed_difference_m3=float(ex[mask].sum(dtype='f8')*av),
             submerged_cover_difference_m3=float(dep[mask].sum(dtype='f8')*av),
             submerged_positive_cover_m3=float(np.maximum(0,dep[mask]).sum(dtype='f8')*av)))
    if sum(s['exclusive_m2'] for s in rows)!=round(1.e6*by['near_km2']):raise ValueError('double count')
    if out is not None and dx==20:
        np.savez_compressed(out/f'{a.seed}-maps.npz',z=z,z0=z0,off=zoff,old=old,sea=sea,
             sensitive=sensitive,emergent=emergent,fluvial=fluvial,cross=cross,shore=shore,dx=dx)
    return dict(dx_m=dx,former_shore=earlier,emergent=exposure,sensitive=by,edge=edge,
          diagonal=diag,all_sediment_dependent_direct_m2=int((sensitive&(fluvial>0)).sum()*av),
          all_sediment_dependent_crossed_m2=int((sensitive&cross).sum()*av),
          shared_seabed_m2=int(under_shared*av),outlets=rows)

def run(root,work,seed,out):
    out.mkdir(parents=True,exist_ok=True)
    a=read(root,work,seed)
    data=dict(seed=seed,input_sha256=a.identity,archived=a.archived,qualifying=len(a.outlets),
              distinct_marine_cells=len(set(o['first_sea'] for o in a.outlets)),measurements=[])
    for dx in (40,20,10):
        record=measurement(a,dx,out)
        data['measurements'].append(record)
        print(seed,dx,record['sensitive'],record['edge'],flush=True)
    (out/f'{seed}-mouths.json').write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
