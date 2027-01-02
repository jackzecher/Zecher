"""Falls of 5 and 10 m per km of stream, by how steep the stream is over 200 m, and how much of the drop of a stream stands in falls.  byslope.py OUT.json RUN:KIND ... real:N:CELL ..."""
import sys,json,os,numpy as np,riverfeat as R
from scipy import ndimage as ndi
BIN=[0,.3,.45,.6,.7,.8,.9,1.0,1.15,9]
def reaches(z1,inflow):
    """Each 200 m reach of a small stream: length, slope, and heights of its falls. Same lines and same falls as riverfeat.measure."""
    C=R.C;n=z1.shape[0]//2;z=z1.reshape(n,2,n,2).mean((1,3)).astype('f4');shut=np.zeros((n,n),bool);src=np.zeros((n,n));rim=np.zeros((n,n),bool);rim[0]=rim[-1]=True;rim[:,0]=rim[:,-1]=True;ey,ex=np.nonzero(rim)
    for r,c,a in sorted(inflow,key=lambda q:q[2]):
        d=np.hypot(ey*C-r,ex*C-c);k=np.flatnonzero(d<=60)
        if not len(k):continue
        k=k[z[ey[k],ex[k]].argmin()];src[ey[k],ex[k]]+=a;q=np.hypot(ey*C-ey[k]*C,ex*C-ex[k]*C)<=40;shut[ey[q],ex[q]]=True
    rec,order,w=R.drain(z,shut);A=src.ravel()+C*C/1e6;R.gather(rec,order,A);I=np.zeros((n,n),bool);I[R.RIM:-R.RIM,R.RIM:-R.RIM]=True
    cells,at,into=R.stems(rec,order,A,R.SMALL);y,x=cells//n,cells%n;zz=w[cells];inn=I.ravel()[cells]&~R.beside(A,w,cells,n,n,6);out=[]
    for s,e in zip(at[:-1],at[1:]):
        if e-s<=30:continue
        X,Y=x[s:e]*C,y[s:e]*C;d=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))];F=R.falls(X,Y,zz[s:e],1.25)
        for g in np.arange(0,d[-1]-100,200.):
            q=np.flatnonzero((d>=g)&(d<g+200))
            if len(q)<20 or not inn[s+q].all():continue
            L=d[q[-1]]-d[q[0]];out.append((float(L),float((zz[s+q[-1]]-zz[s+q[0]])/L),[float(h) for b,t,h in F if q[0]<=b<=q[-1]]))
    return out
if __name__=='__main__':
    res={}
    for a in sys.argv[2:]:
        p=a.split(':');q=R.real(int(p[1]),float(p[2])) if p[0]=='real' else R.ours(os.environ['COAST_WORK']+'/riv/runs/'+p[0]+'/square.npz');res[a]=reaches(*q);print(a,len(res[a]),flush=True)
    json.dump(res,open(sys.argv[1],'w'))
