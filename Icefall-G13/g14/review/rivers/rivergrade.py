"""River shape beside the gradient of the river, in reaches of 500 m: ours and real.  rivergrade.py SPACING RUN:KIND ..."""
import sys,os,numpy as np,riverfeat as R
CELL={5:4.615,2:1.846,1:0.,20:18.46};C=R.C
def reaches(z1,inflow):
    """Each 500 m of river (3.2 km2 or more): gradient, length over straight length, share gentler than 0.2% and steeper than 3% over 20 m, catchment."""
    o,d=R.measure(z1,inflow,detail=True);n=len(d['z']);out=[]
    z=d['z'];shut=np.zeros((n,n),bool)
    return o,d
def rows(z1,inflow):
    n=z1.shape[0]//2;z=z1.reshape(n,2,n,2).mean((1,3)).astype('f4');shut=np.zeros((n,n),bool);src=np.zeros((n,n));rim=np.zeros((n,n),bool);rim[0]=rim[-1]=True;rim[:,0]=rim[:,-1]=True;ey,ex=np.nonzero(rim)
    for r,c,a in sorted(inflow,key=lambda q:q[2]):
        d=np.hypot(ey*C-r,ex*C-c);k=np.flatnonzero(d<=60)
        if not len(k):continue
        k=k[z[ey[k],ex[k]].argmin()];src[ey[k],ex[k]]+=a;q=np.hypot(ey*C-ey[k]*C,ex*C-ex[k]*C)<=40;shut[ey[q],ex[q]]=True
    rec,order,w=R.drain(z,shut);A=src.ravel()+C*C/1e6;R.gather(rec,order,A);cells,at,into=R.stems(rec,order,A,R.SMALL);y,x=cells//n,cells%n;zz=w[cells];a=A[cells];out=[]
    for s,e in zip(at[:-1],at[1:]):
        q=int((a[s:e]>=R.RIVER).sum())
        if q<120:continue
        X,Y=R.smooth(x[s:s+q]*C,5),R.smooth(y[s:s+q]*C,5);d=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))];g=np.arange(0,d[-1],4.);X,Y,Z=np.interp(g,d,X),np.interp(g,d,Y),np.interp(g,d,zz[s:s+q]);ok=(X>60)&(X<n*C-60)&(Y>60)&(Y<n*C-60)
        sl=np.r_[np.zeros(2),(Z[5:]-Z[:-5])/20.,np.zeros(3)]
        for i in range(0,len(g)-125,62):
            if ok[i:i+125].all():out.append(((Z[i+124]-Z[i])/496.,496/max(np.hypot(X[i+124]-X[i],Y[i+124]-Y[i]),1.),float((sl[i:i+125]<.002).mean()),float((sl[i:i+125]>=.03).mean()),float(a[s+min(int(np.searchsorted(d,g[i])),q-1)])))
    return out
if __name__=='__main__':
    M=int(sys.argv[1]);B=(-1,.002,.004,.008,.015,.03,.06,9);import json;G=[]
    for i in range(36):G+=[(i,)+r for r in rows(*R.real(i,CELL[M]))]
    G=np.array(G);print('gradient'.ljust(22)+''.join(f'{100*max(a,0):g}-{100*b:g}%'.rjust(18) for a,b in zip(B[:-1],B[1:])))
    def show(n,T):
        for j,l in((1,'winding'),(2,'calm share'),(3,'rapid share')):
            print((n+' '+l).ljust(22)+''.join((('%.2f (%.2f-%.2f) %d'%(np.median(v),*np.percentile(v,[10,90]),len(v))) if len(v:=T[(T[:,0]>=a)&(T[:,0]<b)][:,j]) else '-').rjust(18) for a,b in zip(B[:-1],B[1:])))
    show('real',G[:,1:])
    for a in sys.argv[2:]:
        t=np.array(rows(*R.ours(os.environ['COAST_WORK']+'/riv/runs/'+a.split(':')[0]+'/square.npz')))
        if len(t):show(a.split(':')[0],t)
