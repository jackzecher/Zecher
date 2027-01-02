"""Waves on finer points (private test). Letters switch the rules on:
v  each direction of the engine's own wave solve counts only where a point sees 60 m of open water that way (60 m is the raster of that solve, which cannot see narrower shelter)
a  a point is cut from every side that gets waves, not only from its best one; a straight cliff goes back as fast as before
p  waves cut rock down to high tide (the engine's own spring tide, 1 m), not to 0.6 m below the sea at once; what is left is a ledge that wears down by the engine's own rule for rock under water
Outside the squares of finer points the engine's own result is used unchanged."""
import ctypes as ct,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt as edt
L2=ct.CDLL(str(Path(__file__).resolve().parent/'shore2.so'));L2.coast_open.restype=ct.c_double;L2.awash.restype=ct.c_int32
v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double;note=[];W=38400.
def install(isl,opt):
    import form
    inner=form.lib;keep={}
    class Shore:
        def __init__(s):pass
        def __getattr__(s,k):return getattr(inner,k)
        def fetch(s,*x):
            n=x[0];g=lambda q,t,c:np.array((t*c).from_address(q.value))
            keep.update(n=n,dx=x[1].value,wet=g(x[2],ct.c_uint8,n*n),nd=x[3],wt=g(x[4],ct.c_double,x[3]),an=g(x[5],ct.c_double,x[3]),ref=x[6].value,dep=g(x[7],ct.c_double,n*n));keep.pop('S',None);return inner.fetch(*x)
        def coast13(s,*x):
            M=isl.mesh;sq=getattr(M,'sq',None)
            if sq is None:return inner.coast13(*x)
            N=x[0];A=lambda i,t=ct.c_double:np.ctypeslib.as_array((t*N).from_address(x[i].value));ocean,expo,rate,notch,bed,sed,load,wear=A(5,ct.c_uint8),A(6),A(7),A(10),A(11),A(12),A(13),A(14);sea,dt=x[8].value,x[9].value
            mine=[q.copy() for q in(ocean,expo,notch,bed,sed,load,wear)];tide=1. if 'p' in opt else 0.;oc,ex,no,be,se,lo,we=mine;k=sq.many;fine=M.m>1
            if not hasattr(sq,'rim2'):                     # the finer points and two rings around them take the new result
                near=fine.copy()
                for _ in range(2):near[M.nb[np.repeat(near,np.diff(M.p))]]=True
                sq.rim2=near
            if tide:
                a=np.empty(N,'u1');n=L2.awash(N,v(M.p),v(M.nb),v(M.m),v(be),v(se),d(sea),d(tide),v(oc),v(a));oc|=a
            V=np.ones(N)
            if 'v' in opt and ((oc>0)&fine).any():
                if 'rast' not in keep:                      # which point owns each small cell, one raster per square
                    import form as f_;B=np.atleast_2d(np.array(f_.FINE['box'],float));keep['rast']=[]
                    for b in B:
                        h=float(np.sqrt(np.median(M.area[fine&(M.xy[:,0]>b[0])&(M.xy[:,0]<b[2])&(M.xy[:,1]>b[1])&(M.xy[:,1]<b[3])])));x0,y0=b[0]-100,b[1]-100;nx,ny=int((b[2]-b[0]+200)/h),int((b[3]-b[1]+200)/h);near=np.flatnonzero((M.xy[:,0]>x0-60)&(M.xy[:,0]<b[2]+160)&(M.xy[:,1]>y0-60)&(M.xy[:,1]<b[3]+160));gx,gy=np.meshgrid(x0+(np.arange(nx)+.5)*h,y0+(np.arange(ny)+.5)*h)
                        keep['rast'].append((near[cKDTree(M.xy[near]).query(np.c_[gx.ravel(),gy.ravel()])[1]],nx,ny,x0,y0,h,np.flatnonzero(fine&(M.xy[:,0]>b[0]-95)&(M.xy[:,0]<b[2]+95)&(M.xy[:,1]>b[1]-95)&(M.xy[:,1]<b[3]+95))))
                if 'S' not in keep:                         # the waves of the last solve, direction by direction, in the cells the squares touch
                    n,dx=keep['n'],keep['dx'];i_=edt(keep['wet'].reshape(n,n)!=1,return_indices=True,return_distances=False);fp=np.concatenate([r[6] for r in keep['rast']]);c=np.minimum(n-1,(M.xy[fp]/dx).astype(int));cell=(i_[0][c[:,1],c[:,0]]*n+i_[1][c[:,1],c[:,0]]);u,inv=np.unique(cell,return_inverse=True);S=np.zeros((len(u),keep['nd']));L2.shares(n,d(dx),v(keep['wet']),v(keep['dep']),keep['nd'],v(keep['wt']),v(keep['an']),d(keep['ref']),len(u),v(u.astype('i4').copy()),v(S));keep['S']=S;of=np.zeros(N,'i4');of[fp]=inv;keep['of']=of
                for near,nx,ny,x0,y0,h,fp in keep['rast']:
                    sel=fp[(oc[fp]>0)&(be[fp]>sea-12)].astype('i4').copy()
                    if len(sel):w=oc[near].copy();L2.view(len(sel),v(sel),v(M.xy),v(keep['of'][sel].copy()),v(keep['S']),keep['nd'],v(keep['an']),nx,ny,d(x0),d(y0),d(h),v(w),d(h),d(60.),v(V))
            book=np.zeros(8);b0=be.copy();L2.coast_open(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(M.area),v(M.m),v(oc),v(ex),v(V),v(np.ascontiguousarray(rate)),d(sea),d(dt),d(tide),int('a' in opt),v(no),v(be),v(se),v(lo),v(we),v(book))
            out=inner.coast13(*x);r=sq.rim2;total=out-float(((b0-bed)*M.area)[r].sum())+float(((b0-be)*M.area)[r].sum())
            for q,m in zip((ocean,expo,notch,bed,sed,load,wear),mine):q[r]=m[r]
            note.append([float(isl.t),int(book[0]),round(float(book[1]),1),int(book[2]),round(float(V[(oc>0)&fine&(be>sea-3)].mean()),3) if ((oc>0)&fine&(be>sea-3)).any() else None,round(float(load[r].sum()),1),round(float(((b0-bed)*M.area)[r].sum()),1)]);return total
    form.lib=Shore()
