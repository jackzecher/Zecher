"""Independent polygon enumeration by intersection of seven half planes."""
import itertools
import numpy as np
from scipy.spatial import ConvexHull,QhullError

PAIRS=np.asarray(list(itertools.combinations(range(7),2)))

def one(face,field):
    # Pixel occupies [0,1]² in local coordinates. Barycentric coordinates
    # and all four distances to the square's sides must be nonnegative.
    weights=np.linalg.inv(np.vstack((face.T,np.ones(3))))
    h=np.vstack([weights,[1,0,0],[0,1,0],[-1,0,1],[0,-1,1]])
    p=np.cross(h[PAIRS[:,0]],h[PAIRS[:,1]])
    p=p[abs(p[:,2])>1.e-13]
    p=p/p[:,2,None]
    p=p[np.all(p@h.T>=-1.e-11,axis=1)]
    if len(p)<3:return np.zeros(3)
    try:order=ConvexHull(p[:,:2]).vertices
    except QhullError:return np.zeros(3)
    u=p[order]
    v=np.roll(u,-1,axis=0)
    d=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    area=.5*d.sum()
    if area<1.e-14:return np.zeros(3)
    # Signed moments from the entire polygon boundary, without triangulation.
    moment=np.r_[(d@(u[:,:2]+v[:,:2]))/6.,area]
    return np.r_[area,moment@weights.T@field]

def audit(xy,tri,bed,sed,x0,y0,z,stock):
    n=len(z)
    lo=np.minimum(np.minimum(xy[tri[:,0]],xy[tri[:,1]]),xy[tri[:,2]])
    hi=np.maximum(np.maximum(xy[tri[:,0]],xy[tri[:,1]]),xy[tri[:,2]])
    use=(lo[:,0]<=x0+n)&(lo[:,1]<=y0+n)&(hi[:,0]>=x0)&(hi[:,1]>=y0)
    lo,hi,tri=lo[use],hi[use],tri[use]
    worst=np.zeros(3)
    tested=multiple=0
    for j in range(0,n,60):
        for i in range(0,n,60):
            p=np.array([x0+i,y0+j])
            fits=(lo[:,0]<p[0]+1)&(lo[:,1]<p[1]+1)&(hi[:,0]>p[0])&(hi[:,1]>p[1])
            q=np.array([one(xy[t]-p,np.c_[bed[t],sed[t]]) for t in tri[fits]])
            assert len(q)
            area,v,w=q.sum(axis=0)
            err=abs(np.array([area-1,v/area-z[j,i],w/area-stock[j,i]]))
            worst=np.maximum(worst,err)
            tested+=1
            multiple+=int(np.count_nonzero(q[:,0]>1.e-10)>1)
    assert worst[0]<1.e-7 and np.max(worst[1:])<1.e-7,worst
    return dict(tested=tested,multiple=multiple,errors=worst)
