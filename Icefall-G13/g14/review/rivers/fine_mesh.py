"""One square of closer-spaced points inside the ordinary 20 m mesh, and the bookkeeping that lets the two sand rules keep working at 20 m."""
import numpy as np
W=38400.;SUB=240./13                       # the native 20 m mesh puts one point in each 18.46 m sub-cell
GROW=.08;MARGIN=170.                       # point spacing grows by 8 cm a metre outside the square; numbering is shared beyond 170 m
def away(x,y,box):
    """Distance to the square, or to the nearest of several."""
    b=np.atleast_2d(np.asarray(box,float));o=np.full(len(x),np.inf)
    for q in b:o=np.minimum(o,np.hypot(np.maximum(np.maximum(q[0]-x,x-q[2]),0),np.maximum(np.maximum(q[1]-y,y-q[3]),0)))
    return o
def refine(p,pitch,seed,F):
    """Split each 18.46 m sub-cell in and near the square into m x m, each with one jittered point."""
    if F is None or pitch!=20:return p,None
    m0=F['m'];box=np.array(F['box'],float)
    i,j=(p[:,1]//SUB).astype(int),(p[:,0]//SUB).astype(int);cx,cy=(j+.5)*SUB,(i+.5)*SUB
    D=away(cx,cy,box);D=np.maximum(0,D-SUB/2);m=np.where(D<1e4,np.maximum(1,np.rint(SUB/(SUB/m0+GROW*D))),1).astype(int)
    hit=np.flatnonzero(m>1);out=[p[m<2]];t=[np.ones((m<2).sum(),int)]
    r=np.random.default_rng([seed,m0,F.get('draw',0),77])
    key=i[hit]*4096+j[hit];_,u=np.unique(key,return_index=True);hit=hit[u]          # one native point per sub-cell
    for k in np.unique(m[hit]):
        h=hit[m[hit]==k];n=len(h);g=np.indices((k,k)).reshape(2,-1).T
        q=(g[None]+.5+r.uniform(-.42,.42,(n,k*k,2)))/k
        out.append(np.c_[((j[h][:,None]+q[:,:,1])*SUB).ravel(),((i[h][:,None]+q[:,:,0])*SUB).ravel()]);t.append(np.full(n*k*k,k))
    return np.vstack(out),np.concatenate(t)
def order(p,pitch,times,F):
    o=np.lexsort((p[:,0],p[:,1]//(pitch*8)))
    if times is None or F.get('plain'):return o
    near=(away(p[:,0],p[:,1],np.array(F['box'],float))<=MARGIN)|(times>1)         # these come last, so every other point keeps its number, and its random draws, at every spacing
    a=o[~near[o]];b=np.flatnonzero(near);fine=pitch/F['m'];return np.r_[a,b[np.lexsort((p[b,0],p[b,1]//(fine*8)))]]
class Square:
    """The ordinary 20 m mesh beside the finer one. Every finer point belongs to the native point nearest to it."""
    def __init__(s,Mesh,M,pitch,mask,seed):
        import form
        from scipy.spatial import cKDTree
        keep=form.FINE;form.FINE={**keep,'m':1}
        try:s.M=C=Mesh(pitch,mask,seed)
        finally:form.FINE=keep
        own=cKDTree(C.xy).query(M.xy)[1].astype('i8');n=np.bincount(own,minlength=C.N)
        bad=np.flatnonzero(n==0)
        for c,q in zip(bad,cKDTree(M.xy).query(C.xy[bad],k=12)[1] if len(bad) else ()):      # the nearest finer point whose own native point has others left
            for i in q:
                if n[own[i]]>1:n[own[i]]-=1;own[i]=c;n[c]+=1;break
        s.own=own;s.n=np.bincount(own,minlength=C.N);s.lost=int((s.n==0).sum())
        if s.lost:raise ValueError(('native points without members',s.lost))
        s.single=s.n[own]==1;s.at=np.full(C.N,-1);s.at[own[s.single]]=np.flatnonzero(s.single)
        s.many=np.flatnonzero(~s.single)
class Hop:pass
def hop(M,f,sea,oc2,lake):
    """State on the native points. A native point that holds several finer ones takes the mean of whichever part, wet or dry, covers more of it, and the area of that part."""
    q=M.sq;C=q.M;h=Hop();bed,sed=f['bed'],np.maximum(f['sed'],0.);w=(oc2==1)&(bed<sea);h.names=['bed','sed']+([k for k in('dune','plant') if k in f] if lake is not None else [])
    k=q.many;own=q.own[k];A=M.area[k];wa=np.bincount(own,A*w[k],C.N);al=np.bincount(own,A,C.N);side=wa>=.5*al
    use=w[k]==side[own];h.k=k[use];h.o=own[use];a=M.area[h.k];h.A=np.bincount(h.o,a,C.N)
    s1=q.at>=0;i1=q.at[s1];h.A[s1]=M.area[i1];h.wet=np.zeros(C.N,'u1');h.wet[s1]=w[i1];h.wet[~s1]=side[~s1];h.one=(s1,i1)
    for n in h.names:
        x=f[n] if n!='sed' else sed;y=np.zeros(C.N);y[s1]=x[i1];y[~s1]=(np.bincount(h.o,a*x[h.k],C.N)[~s1]/h.A[~s1]);setattr(h,n,y);setattr(h,n+'0',y.copy())
    if lake is not None:
        h.lake=np.zeros(C.N,'u1');h.lake[s1]=lake[i1];h.lake[~s1]=np.bincount(h.o,a*lake[h.k],C.N)[~s1]>.5*h.A[~s1]
    return h
def lower(M,f,h):
    """Hand the change back. New sand lies evenly over the part that was used. Sand that left is taken in proportion to what each finer point had."""
    s1,i1=h.one;f['bed'][i1]=h.bed[s1];f['sed'][i1]=h.sed[s1];k,o=h.k,h.o
    d=(h.sed-h.sed0)[o];was=np.maximum(f['sed'][k],0.);new=np.where(d>=0,was+d,was*(h.sed[o]/np.maximum(h.sed0[o],1e-300)));new=np.maximum(new,0.)
    f['bed'][k]+=new-was;f['sed'][k]=new
    if 'dune' in h.names:
        f['dune'][i1]=h.dune[s1];f['plant'][i1]=h.plant[s1]
        e=(h.dune-h.dune0)[o];f['dune'][k]=np.where(e>=0,f['dune'][k]+e,f['dune'][k]*(h.dune[o]/np.maximum(h.dune0[o],1e-300)));np.clip(f['dune'],0,np.maximum(f['sed'],0),out=f['dune'])
        q=M.sq;own=q.own[q.many];f['plant'][q.many]=h.plant[own]
def raise_(g):return g
