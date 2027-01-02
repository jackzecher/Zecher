"""Integrate already formed piecewise linear fields over each unit square."""
import numpy as np
from numba import njit

@njit(cache=True)
def clip(points,scratch,n,axis,wall,sign):
    k=0
    for i in range(n):
        j=i-1 if i else n-1
        a=points[j,axis]-wall
        b=points[i,axis]-wall
        if (a<0 and b>0) or (a>0 and b<0):
            t=a/(a-b)
            for m in range(4):
                scratch[k,m]=points[j,m]+t*(points[i,m]-points[j,m])
            scratch[k,axis]=wall
            k+=1
        if sign*b>=0.:
            for m in range(4):scratch[k,m]=points[i,m]
            k+=1
    return k

@njit(cache=True)
def integrate(xy,tri,z,loose,x0,y0,n):
    """x0,y0 are at the lower left corner. Accumulate triangle fans and first moments."""
    sums=np.zeros((n,n,3))
    src=np.empty((3,4))
    u=np.empty((12,4))
    v=np.empty((12,4))
    for k in range(len(tri)):
        for j in range(3):
            a=tri[k,j]
            src[j,0]=xy[a,0]-x0
            src[j,1]=xy[a,1]-y0
            src[j,2]=z[a]
            src[j,3]=loose[a]
        x1=max(0,int(np.floor(min(src[0,0],src[1,0],src[2,0]))))
        x2=min(n,int(np.ceil(max(src[0,0],src[1,0],src[2,0]))))
        y1=max(0,int(np.floor(min(src[0,1],src[1,1],src[2,1]))))
        y2=min(n,int(np.ceil(max(src[0,1],src[1,1],src[2,1]))))
        if x2<=x1 or y2<=y1:continue
        for y in range(y1,y2):
            for x in range(x1,x2):
                m=clip(src,u,3,0,float(x),1.)
                if m<3:continue
                m=clip(u,v,m,0,float(x+1),-1.)
                if m<3:continue
                m=clip(v,u,m,1,float(y),1.)
                if m<3:continue
                m=clip(u,v,m,1,float(y+1),-1.)
                for j in range(1,m-1):
                    cross=(v[j,0]-v[0,0])*(v[j+1,1]-v[0,1])-(v[j,1]-v[0,1])*(v[j+1,0]-v[0,0])
                    area=.5*abs(cross)
                    sums[y,x,0]+=area
                    for h in range(2,4):
                        sums[y,x,h-1]+=area/3.*(v[0,h]+v[j,h]+v[j+1,h])
    if not np.isfinite(sums).all():raise ArithmeticError('non-finite integral')
    error=np.max(np.abs(sums[:,:,0]-1.))
    if error>1.e-7:raise ArithmeticError('incomplete or overlapping pixel')
    return sums[:,:,1]/sums[:,:,0],sums[:,:,2]/sums[:,:,0],error

@njit(cache=True)
def proximity(xy,tri,ids,x0,y0):
    out=np.full(ids.shape,np.inf)
    for b in range(ids.shape[0]):
        for a in range(ids.shape[1]):
            k=ids[b,a]
            if k<0:raise ValueError('no face')
            for i in range(3):
                j,l=tri[k,i-1],tri[k,i]
                x=x0+a+.5-xy[j,0]
                y=y0+b+.5-xy[j,1]
                dx=xy[l,0]-xy[j,0]
                dy=xy[l,1]-xy[j,1]
                f=min(1.,max(0.,(x*dx+y*dy)/(dx*dx+dy*dy)))
                out[b,a]=min(out[b,a],np.hypot(x-f*dx,y-f*dy))
    return out
