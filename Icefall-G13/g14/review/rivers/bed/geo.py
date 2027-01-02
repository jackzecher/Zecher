"""Points, edges and areas for the flood model, from any set of irregular points."""
import numpy as np,ctypes as ct,os
from scipy.spatial import Delaunay
v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double;lib=ct.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'bed.so'))
def build(xy,far=None):
    T=Delaunay(xy).simplices;p=xy[T];a=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]) if False else (p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0]);T=np.where((a<0)[:,None],T[:,[0,2,1]],T);p=xy[T];a=np.abs(a)
    e=[];c=[]
    for k in range(3):        # half the face of each edge comes from the angle opposite to it
        i,j,o=T[:,k],T[:,(k+1)%3],T[:,(k+2)%3];u,w=xy[i]-xy[o],xy[j]-xy[o];cot=(u*w).sum(1)/a;e.append(np.sort(np.c_[i,j],1));c.append(.5*cot)
    e=np.vstack(e);c=np.hstack(c);key=e[:,0].astype('i8')*len(xy)+e[:,1];u,inv=np.unique(key,return_inverse=True);cot=np.bincount(inv,c);i,j=(u//len(xy)).astype('i4'),(u%len(xy)).astype('i4');dx=xy[j]-xy[i];L=np.hypot(*dx.T);w=np.maximum(cot,0)*L
    k=w>1e-6*L
    if far:k&=L<far
    i,j,L,w,dx=i[k],j[k],L[k],w[k],dx[k];A=(np.bincount(i,L*w/4,len(xy))+np.bincount(j,L*w/4,len(xy)))
    return dict(a=np.ascontiguousarray(i),b=np.ascontiguousarray(j),L=L,w=w,nx=(dx[:,0]/L).copy(),ny=(dx[:,1]/L).copy(),A=np.maximum(A,1e-6))
def run(g,z,s,h,hu,hv,src,edge,so,fix,T,n=.035,d50=.05,factor=0.,cfl=.45,slope=1.,repose=.68,spiral=0.,every=1,shields=.0495,most=10**8):
    N=len(z);book=np.zeros(8);dur=d();par=np.array([n,1e-3,cfl,d50,.35,slope,repose,factor,spiral,shields]);k=lib.run(N,len(g['a']),v(g['a']),v(g['b']),v(g['L']),v(g['w']),v(g['nx']),v(g['ny']),v(g['A']),v(edge),v(so),v(fix),v(src),v(par),d(T),int(most),int(every),v(z),v(s),v(h),v(hu),v(hv),v(book),ct.byref(dur));return k,dur.value,book
