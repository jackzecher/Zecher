"""Reconstruct the exact piecewise linear surface on all nonzero lattice supports."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse,json
import numpy as np
from scipy.spatial import Delaunay
from audit import SEEDS,digest,write,YEAR

def boundary(tri):
    edges=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])).astype('i8')
    key=(np.minimum(edges[:,0],edges[:,1])<<32)+np.maximum(edges[:,0],edges[:,1])
    ids,inv,count=np.unique(key,return_inverse=True,return_counts=True)
    if (count>2).any():raise ArithmeticError('non-manifold')
    ori=np.bincount(inv,np.where(edges[:,0]>edges[:,1],1,-1))
    if (ori[count==2]!=0).any():raise ArithmeticError('orientation')
    return ids[count==1]*ori[count==1].astype('i8')

def area(xy,tri):
    u=xy[tri[:,1]]-xy[tri[:,0]]
    v=xy[tri[:,2]]-xy[tri[:,0]]
    return (u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5

def stitch(tri,xy,z,stock,n,rows):
    size=len(xy)
    if np.any(~np.isfinite(rows)):raise ArithmeticError('invalid source')
    key,first,inv=np.unique(rows[:,0].astype('i8'),return_index=True,return_inverse=True)
    val=rows[first]
    np.testing.assert_array_equal(val[inv,4:],rows[:,4:])
    native=(key>=0)&(key<size)
    vertex=np.where(native,key,size+(~native).cumsum()-1).astype('i4')
    ids=vertex[inv]
    extra=val[~native]
    born=tri[extra[:,1].astype(int)]
    weights=np.c_[n-extra[:,2]-extra[:,3],extra[:,2:4]]/n
    # Check both faces of every common edge against independently evaluated coordinates.
    parent=tri[rows[:,1].astype(int)]
    w=np.c_[n-rows[:,2]-rows[:,3],rows[:,2:4]]/n
    if w.min()<0 or np.max(w)>1:raise ArithmeticError('barycentric weights')
    np.testing.assert_allclose(np.einsum('ijk,ij->ik',xy[parent],w),rows[:,4:6],rtol=0,atol=1.e-8)
    for a,k in ((z,6),(stock,7)):
        np.testing.assert_allclose(np.einsum('ij,ij->i',a[parent],w),rows[:,k],rtol=0,atol=1.e-9)
    x=np.vstack([xy,extra[:,4:6]])
    base=np.r_[z,extra[:,6]]
    substrate=np.r_[stock,extra[:,7]]
    delta=np.zeros(len(base))
    # Fully transited columns have zero net mass even if sequential
    # height increments retain sub-ulp cancellation noise. Reconstruct all
    # elevations from *net volumes* and audit against the independent heights.
    net_depth=(val[:,11]-val[:,10])/val[:,8]
    residual=float(np.max(abs(net_depth-val[:,9]),initial=0.))
    if residual>1.e-10:raise ArithmeticError('inconsistent mass and height')
    delta[vertex]=net_depth
    if (substrate+delta< -1.e-9).any():raise ArithmeticError('missing rock')
    if (abs((base+delta)-(substrate+delta)-(base-substrate))>1.e-9).any():
        raise ArithmeticError('changed rock')
    # Every nonzero support is surrounded by unit triangles. We can
    # triangulate the remaining, exactly planar area in barycentric space.
    seq=rows[:,1].argsort(kind='stable')
    faces,starts=np.unique(rows[seq,1].astype(int),return_index=True)
    corners=np.array([[0,0],[n,0],[0,n]])
    new=[]
    owner=[]
    for f,begin,end in zip(faces,starts,np.r_[starts[1:],len(seq)]):
        ii=seq[begin:end]
        add=ii[ids[ii]>=size]
        if not len(add):
            if np.any(delta[tri[f]]):raise ArithmeticError('missing boundary ring')
            new.append(tri[f:f+1]);owner.append(f)
            continue
        pq=np.vstack((corners,rows[add,2:4])).astype('i8')
        ix=np.r_[tri[f],ids[add]]
        if len(np.unique(ix))!=len(ix):raise ArithmeticError('duplicate point')
        uv=pq@np.array([[1.,0.],[.5,np.sqrt(.75)]])
        cells=Delaunay(uv).simplices
        if len(np.unique(cells))!=len(ix):raise ArithmeticError('lost point')
        pieces=area(pq,cells)*2.
        if np.min(pieces)<=0 or pieces.sum()!=n*n:raise ArithmeticError('fractional coverage')
        mask=np.any(delta[ix[cells]]!=0.,axis=1)
        ages=pq[cells[mask]]
        edges=ages-ages[:,[1,2,0]]
        u,v=edges[:,:,0],edges[:,:,1]
        if not np.all(u*u+u*v+v*v==1):raise ArithmeticError('wrong relief support')
        new.append(ix[cells])
        owner.extend([f]*len(cells))
    new=np.vstack(new).astype('i4')
    owner=np.asarray(owner,'i4')
    np.testing.assert_array_equal(boundary(tri[faces]),boundary(new))
    a=area(x,new)
    if (a<=0.).any():raise ArithmeticError('foldover')
    parent_area=area(x,tri[faces])
    actual=np.bincount(owner,a,minlength=len(tri))[faces]
    np.testing.assert_allclose(parent_area,actual,rtol=1.e-10,atol=1.e-7)
    net=a@delta[new].mean(axis=1)
    volume=(val[:,11]-val[:,10]).sum()
    lump=np.bincount(new.ravel(),np.repeat(a/3.,3),minlength=len(x))
    np.testing.assert_allclose(lump[vertex[delta[vertex]!=0.]],val[delta[vertex]!=0.,8],rtol=1e-8,atol=1.e-9)
    if abs(net-volume)>1.e-5:raise ArithmeticError('volume drift')
    retired=np.zeros(len(tri),bool)
    retired[faces]=True
    if np.any(delta[tri[~retired]]!=0.):raise ArithmeticError('unrefined active corner')
    # Float coordinates are packed relative to the centre, like the original atlas.
    cast=(x-19200.).astype('<f4').astype(float)
    projected=area(cast,new)
    if np.min(projected)<=0.:raise ArithmeticError('collapsed packed triangle')
    changes=np.flatnonzero(delta!=0.)
    info=dict(before=size,after=len(base),native_faces=len(tri),replaced=len(faces),added=len(new),
        net_m3=net,source_minus_triangle_m3=volume-net,maximum_area_error_m2=abs(actual-parent_area).max(),
        volume_to_height_m=residual,zero_transit_roundoff=int(((val[:,9]!=0.)&(net_depth==0.)).sum()),
        packed_min_face_area_m2=projected.min(),xy_roundoff_m=np.linalg.norm(cast+19200.-x,axis=1).max(),
        changed_vertices=len(changes),native_changes=int((changes<size).sum()),minimum_soil_m=(substrate+delta).min(),
        max_excavation_m=float(-delta.min()),max_rise_m=float(delta.max()),
        affected_area_m2=a[np.any(abs(delta[new])>1.e-10,axis=1)].sum())
    return NS(info=info,added=new,owner=owner,faces=faces,vertex=vertex,unique=val,neighbors=born,
              bary=weights,xy=x,opening=base,change=delta,sed=substrate)

def crossing(r,tri,rec,q,ocean):
    # Test all original fine edge samples in their original directed order.
    # No daily or annual discharge is assigned to the altered surface.
    ids=r.vertex
    a=r.unique
    e=a[:,0]<0
    parent=tri[a[e,1].astype(int)]
    b,c=a[e,2],a[e,3]
    alpha=np.c_[32-b-c,b,c]/32.
    p,ia=np.nonzero(alpha>0)
    np.testing.assert_array_equal(p,np.repeat(np.arange(len(parent)),2))
    points=parent[p,ia].reshape(-1,2)
    weights=alpha[p,ia].reshape(-1,2)
    table={}
    for (u,v),(_,t),idx in zip(points,weights,ids[e]):
        if rec[u]==v:table.setdefault(u,[]).append((t,idx))
        if rec[v]==u:table.setdefault(v,[]).append((1.-t,idx))
    native=np.flatnonzero(r.change[:len(rec)]!=0.)
    for i in np.flatnonzero(~ocean&(np.isin(rec,native)|np.isin(np.arange(len(rec)),native))):table.setdefault(i,[])
    data=[]
    for i,entries in table.items():
        if ocean[i]:continue
        j=rec[i]
        seg=sorted([(0.,i),(1.,j)]+entries)
        idx=np.array([v for _,v in seg])
        if not np.any(abs(r.change[idx])>1.e-10):continue
        old=r.opening[idx]
        now=old+r.change[idx]
        delta=float(np.max(abs(r.change[idx])))
        rise=float(np.max(now-np.minimum.accumulate(now)))
        pre=float(np.max(old-np.minimum.accumulate(old)))
        data.append((int(i),int(j),float(q[i]),pre,rise,delta))
    main=[v for v in data if v[2]>=.03]
    return dict(original_links_touched=len(data),above_30Ls=len(main),new_rise_over_8cm=sum(
          v[3]<=.08<v[4] for v in main),top_by_flow=sorted(data,key=lambda v:-v[2])[:10],
          columns=['source','recipient','prior_annual_mobile_m3s','opening_rise_m','closing_rise_m','max_change_m'])

def run(root,s,label,output):
    home=root/'wood'/str(s)/label
    record=json.loads((home/'lift.json').read_text())
    source=root/'primary'/str(s)/'stage6.npz'
    identity=digest(source)
    with np.load(home/'soil.npz') as file,np.load(source) as raw,np.load(root/'supply'/f'{s}-new.npz') as g:
        if identity!=str(file['input']) or identity!=str(g['input_sha256']) or int(file['n'])!=32:
            raise ValueError('wrong inputs')
        if record['primary']['archive']!=digest(home/'soil.npz'):raise ValueError('wrong archive')
        tri=raw['tri']
        r=stitch(tri,raw['xy'],raw['f_bed'],raw['f_sed'],32,file['rows'])
        edges=crossing(r,tri,raw['l_rec'],g['Q']/YEAR,raw['l_ocean']>0)
        event=file['events']
        stats=file['stats']
    if abs(r.info['net_m3']+record['primary']['to_boundary_m3'])>1.e-5:raise ArithmeticError('lost material')
    output.mkdir(exist_ok=False)
    # Store only changes, new lattice barycentric coordinates and parent replacements.
    ids=np.flatnonzero(r.change!=0.)
    with (output/'mesh.npz').open('xb') as f:
        np.savez_compressed(f,seed=s,input=identity,n=32,added=r.added,owner=r.owner,retired=r.faces,
            vertex=r.neighbors,bary=r.bary,ids=ids,changes=r.change[ids],events=event,stats=stats)
    info=dict(seed=s,raw=identity,source=record['primary']['archive'],code=digest(Path(__file__)),
            mesh=digest(output/'mesh.npz'),survey=r.info,crossing=edges)
    write(output/'mesh.json',info)
    print(s,r.info,edges['above_30Ls'],edges['new_rise_over_8cm'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('label')
    p.add_argument('output',type=Path)
    run(**vars(p.parse_args()))
