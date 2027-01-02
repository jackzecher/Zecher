"""Upstream area of every 32 m cell of Southland from the open satellite height map, so that rivers entering a surveyed square bring the right catchment with them."""
import numpy as np,heapq,time
from numba import njit
t=time.time()
G=np.load('../../real/glo.npy');R=np.load('../../real/prev.npy',allow_pickle=True);b=np.array([r[2] for r in R if np.isnan(r[3]).any()]);x0,y0,x1,y1=b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()
print('grid',G.shape,'x',x0,x1,'y',y0,y1,'empty %.3f'%np.isnan(G).mean(),flush=True)
@njit(cache=True)
def drain(z,sea):
    """Flood inward from the sea and the map edge; every cell drains to the steepest settled neighbour. Returns the receiver and the order."""
    ny,nx=z.shape;N=ny*nx;rec=np.full(N,-1,np.int32);order=np.empty(N,np.int32);state=np.zeros(N,np.uint8);w=z.copy().ravel();f=z.ravel();h=[(np.float32(0),np.int32(0))];h.pop();n=0
    pit=np.empty(N,np.int32);a=0;b=0
    for i in range(N):
        y,x=i//nx,i%nx
        if sea[y,x] or y==0 or x==0 or y==ny-1 or x==nx-1:state[i]=1;heapq.heappush(h,(w[i],np.int32(i)))
    while h or a<b:
        if a<b:i=pit[a];a+=1
        else:v,i=heapq.heappop(h)
        if state[i]==2:continue
        state[i]=2;order[n]=i;n+=1;y,x=i//nx,i%nx;best=np.float32(0);k=rec[i]
        if f[i]>=w[i]:
            for d in range(9):
                p,q=y+d//3-1,x+d%3-1
                if d==4 or p<0 or q<0 or p>=ny or q>=nx:continue
                j=p*nx+q
                if state[j]==2 and w[j]<w[i]:
                    g=(w[i]-w[j])/(1.4142135 if (d%2==0) else 1.)
                    if g>best:best=g;k=j
            rec[i]=k
        for d in range(9):
            p,q=y+d//3-1,x+d%3-1
            if d==4 or p<0 or q<0 or p>=ny or q>=nx:continue
            j=p*nx+q
            if state[j]==0:
                state[j]=1;rec[j]=i
                if f[j]<=w[i]:w[j]=w[i];pit[b]=j;b+=1
                else:heapq.heappush(h,(f[j],np.int32(j)))
    return rec,order[:n]
@njit(cache=True)
def gather(rec,order,a):
    for k in range(len(order)-1,-1,-1):
        i=order[k]
        if rec[i]>=0:a[rec[i]]+=a[i]
z=np.where(np.isnan(G),-50,G).astype('f4');sea=np.abs(z)<.01
rec,o=drain(z,sea);A=np.full(z.size,32*32/1e6,'f4');gather(rec,o,A);A=A.reshape(z.shape);np.save('area32.npy',A);np.save('rec32.npy',rec);print('largest rivers km2',np.sort(A[sea|(z<-1)])[-5:].round(0),'%.0f s'%(time.time()-t))
