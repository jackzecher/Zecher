"""Exact minima over a continuous piecewise planar bed, relative to a vertex."""
import numpy as np

DROP=30.
RADIUS=2*DROP
G=9.80665


def dot(a,b):
    return np.einsum('ij,ij->i',a,b)


def det(a,b):
    return a[:,0]*b[:,1]-a[:,1]*b[:,0]


def clamp_segment(a,b,shift=0.):
    v=b-a
    s=dot(v,v)
    t=np.divide(-dot(a,v)-shift,s,out=np.zeros_like(s),where=s>0.)
    t=np.clip(t,0.,1.)
    return a+t[:,None]*v,t


def meet(a,b,h,k):
    # Intersect with the zero contour. A horizontal edge on that contour
    # is handled jointly by both adjacent edges.
    t=np.divide(h,h-k,out=np.zeros_like(h),where=h!=k)
    return a+t[:,None]*(b-a)


def face(xy,z):
    """Relative xy and bed z, shapes (N,3,2) and (N,3).

    Returns rows [minimum head, x, y, lip rise, nearest contour radius, x, y].
    For each input face, the origin is either outside its interior or has z=0.
    """
    h=z+DROP
    n=len(h)
    out=np.full((n,7),np.inf)
    # The closest low point in the whole disk lies on the level contour,
    # by continuity from the dry high origin. Handle exact ties on edges.
    hit=(h.min(1)<=0.) & (h.max(1)>=0.)
    rows=np.flatnonzero(hit)
    p=h[hit]
    pts=xy[hit]
    ix=np.arange(len(p))
    i,j,k=np.argsort(p,axis=1,kind='stable').T
    a,b,c=pts[ix,i],pts[ix,j],pts[ix,k]
    l,m,r=p[ix,i],p[ix,j],p[ix,k]
    v=meet(a,c,l,r)
    w=np.where((m>0)[:,None],meet(a,b,l,m),meet(b,c,m,r))
    point,_=clamp_segment(v,w)
    d2=dot(point,point)
    out[rows,4]=np.sqrt(d2)
    out[rows,5:]=point
    out[rows,0]=d2/(4*DROP)
    out[rows,1:3]=point
    out[rows,3]=0.
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=xy[:,i],xy[:,j]
        lo,hi=h[:,i],h[:,j]
        p,t=clamp_segment(a,b,2*DROP*(hi-lo))
        u=np.maximum(0.,lo+t*(hi-lo))
        v=dot(p,p)/(4*DROP)+u
        ok=v<out[:,0]
        out[ok,0]=v[ok]
        out[ok,1:3]=p[ok]
        out[ok,3]=u[ok]
        # The closest low point of this individual face can also lie
        # below the target contour on a native side.
        t0,q=clamp_segment(a,b)
        lift=np.maximum(0.,lo+q*(hi-lo))
        loss=dot(t0,t0)/(4*DROP)+lift
        keep=loss<out[:,0]
        out[keep,0]=loss[keep]
        out[keep,1:3]=t0[keep]
        out[keep,3]=lift[keep]
        tie=(lo==0)&(hi==0)
        if tie.any():
            take=tie&(np.sqrt(dot(p,p))<out[:,4])
            out[take,4]=np.sqrt(dot(p[take],p[take]))
            out[take,5:]=p[take]
    # Interior minimum of radius^2/(4D)+z+D where the latter term
    # is positive. Remaining possible minima are on edges or the contour.
    a=xy[:,0]
    b=xy[:,1]-a
    c=xy[:,2]-a
    area=det(b,c)
    if np.any(area==0.):raise ArithmeticError('degenerate terrain face')
    B=h[:,1]-h[:,0]
    C=h[:,2]-h[:,0]
    grad=np.c_[B*c[:,1]-C*b[:,1],C*b[:,0]-B*c[:,0]]/area[:,None]
    p=-2*DROP*grad
    r=p-a
    i=det(r,c)/area
    j=det(b,r)/area
    u=h[:,0]+dot(grad,r)
    v=dot(p,p)/(4*DROP)+u
    ok=(i>=0.)&(j>=0.)&(i+j<=1.)&(u>=0.)&(v<out[:,0])
    out[ok,0]=v[ok]
    out[ok,1:3]=p[ok]
    out[ok,3]=u[ok]
    certify(xy,h,out)
    return out


def certify(xy,h,answer):
    """A subgradient supporting the minimum on each closed triangle.

    If p is on the contour, the multiplier on the hinge term is an
    interval. Find a single multiplier certifying all three inequalities.
    """
    p=answer[:,1:3]
    h0=answer[:,3]
    b=xy[:,1]-xy[:,0]
    c=xy[:,2]-xy[:,0]
    t=p-xy[:,0]
    i=det(t,c)/det(b,c)
    j=det(b,t)/det(b,c)
    value=(1-i-j)*h[:,0]+i*h[:,1]+j*h[:,2]
    assert np.min(np.minimum.reduce([i,j,1-i-j]))>-1e-7
    assert abs(np.maximum(0.,value)-h0).max(initial=0.)<1.e-7
    lower=np.where(value>1e-8,1.,0.)
    upper=np.where(value<-1e-8,0.,1.)
    for n in range(3):
        a=dot(p,xy[:,n]-p)/(2*DROP)
        v=h[:,n]-value
        # a+v*lambda >= 0
        num=-a-1e-7
        q=np.divide(num,v,out=np.zeros_like(a),where=v!=0.)
        lower=np.where(v>0,np.maximum(lower,q),lower)
        upper=np.where(v<0,np.minimum(upper,q),upper)
        assert np.all((v!=0)|(num<=0))
    assert np.all(lower<=upper+1e-8)


def relief(xy,z,radius):
    """Lowest relative bed on the closed intersection of face and disk."""
    n=len(z)
    best=np.full((n,3),np.inf)
    def consider(p,value,inside):
        ok=inside&(value<best[:,0])
        best[ok,0]=value[ok]
        best[ok,1:]=p[ok]
    for i,j in ((0,1),(1,2),(2,0)):
        p=xy[:,i]
        consider(p,z[:,i],dot(p,p)<=radius**2)
        d=xy[:,j]-p
        size=dot(d,d)
        t=-dot(p,d)/size
        foot=p+t[:,None]*d
        distance2=radius**2-dot(foot,foot)
        half=np.sqrt(np.maximum(0.,distance2)/size)
        for r in (t-half,t+half):
            consider(p+r[:,None]*d,z[:,i]+r*(z[:,j]-z[:,i]),
                     (distance2>=0.)&(r>=0.)&(r<=1.))
    # Lowest point of the entire circle under this plane.
    o=xy[:,0]
    u=xy[:,1]-o
    v=xy[:,2]-o
    h=z[:,1]-z[:,0]
    k=z[:,2]-z[:,0]
    grad=np.c_[h*v[:,1]-k*u[:,1],k*u[:,0]-h*v[:,0]]/det(u,v)[:,None]
    length=np.linalg.norm(grad,axis=1)
    p=-radius*grad/np.where(length>0.,length,1.)[:,None]
    a=det(p-o,v)/det(u,v)
    b=det(u,p-o)/det(u,v)
    consider(p,z[:,0]+dot(grad,p-o),(a>=0.)&(b>=0.)&(a+b<=1.))
    return best


def scan(path,vertices):
    """Search the whole closed 60 m disk. No centreline or angular sampling."""
    from scipy.spatial import cKDTree
    with np.load(path,allow_pickle=False) as f:
        xyz=f['xy']
        z=f['f_bed']
        tr=f['tri']
        rim=f['rim'].astype(bool)
    o=xyz[vertices]
    lo=xyz.min(axis=0)
    hi=xyz.max(axis=0)
    margin=np.minimum(o-lo,hi-o).min(axis=1)
    # G13 rim vertices may also include an interior band. The native
    # domain is the complete square with the extrema checked below.
    assert np.all(xyz.max(0)==38400.) and np.all(lo==0.)
    assert np.all(rim[((xyz==lo)|(xyz==hi)).any(axis=1)])
    tree=cKDTree(o)
    best=np.full((len(o),13),np.inf)
    indices=np.full((len(o),4),-1,dtype=int)
    tested=np.zeros(len(o),int)
    area=0.
    for start in range(0,len(tr),20000):
        idx=tr[start:start+20000]
        pts=xyz[idx]
        area+=abs(det(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])).sum()/2.
        center=pts.mean(axis=1)
        bound=RADIUS+np.linalg.norm(pts-center[:,None,:],axis=2).max(axis=1)
        # Every point of the face is within the largest vertex distance
        # of its centroid. Include borderline roundoff generously.
        near=tree.query_ball_point(center,bound+1e-8,workers=1)
        counts=np.fromiter(map(len,near),int,count=len(near))
        if not counts.sum():continue
        f=np.repeat(np.arange(len(idx)),counts)
        m=np.fromiter((j for cells in near for j in cells),int,count=len(f))
        a=pts[f]-o[m,None,:]
        h=z[idx[f]]-z[vertices[m],None]
        val=np.c_[face(a,h),relief(a,h,40.),relief(a,h,RADIUS)]
        tested+=np.bincount(m,minlength=len(o))
        for j,(k,t) in enumerate(((0,4),(4,7),(7,10),(10,13))):
            order=np.lexsort((f,val[:,k],m))
            u,first=np.unique(m[order],return_index=True)
            win=order[first]
            take=val[win,k]<best[u,k]
            v=u[take]
            w=win[take]
            best[v,k:t]=val[w,k:t]
            indices[v,j]=f[w]+start
    assert abs(area-np.prod(hi-lo))<.01,(area,hi)
    assert tested.min()>0 and np.max(best[:,0])<=DROP+1e-8
    assert np.all(best[:,0]<=best[:,4]**2/(4*DROP)+1.e-7)
    # Verify each witness by separate barycentric interpolation.
    faces={}
    for j,k in enumerate((1,5,8,11)):
        ok=indices[:,j]>=0
        face_ids=indices[ok,j]
        points=xyz[tr[face_ids]]-o[ok,None,:]
        values=z[tr[face_ids]]-z[vertices[ok],None]
        coeff=np.linalg.solve(
            np.concatenate([points,np.ones((*points.shape[:2],1))],axis=2).transpose(0,2,1),
            np.c_[best[ok,k:k+2],np.ones(len(points))][:,:,None])[:,:,0]
        assert np.min(coeff)>-1e-7
        h=dot(coeff,values)
        if j<2:
            assert abs(h+DROP-(best[ok,3] if j==0 else 0.)).max(initial=0.)<1e-7
        else:
            radius=(40.,RADIUS)[j-2]
            assert np.all(ok) and np.all(h<=1.e-7)
            assert np.all(np.linalg.norm(best[:,k:k+2],axis=1)<=radius+1.e-7)
            assert abs(h-best[:,k-1]).max(initial=0.)<1.e-7
            assert np.array_equal(best[:,4]<=radius,h<=-DROP)
        for v,f,ps,vs in zip(vertices[ok],face_ids,points,values):
            faces[int(v),int(f)]=[(float(x),float(y),float(d)) for (x,y),d in zip(ps,vs)]
    return best,indices,faces,margin,tested
