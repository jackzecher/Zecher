"""Dunes on a flat sandy coast facing the wind: volume, where the sand goes, picture."""
import numpy as np,ctypes as ct; from shoretest import M,N,X,Y,A,src,lib,v,d,W,C; from PIL import Image; from plate import shade
def run(yrs,qb=5.,qd=20.,dep=12.,bare=0.,steps=10,wind=1.):
    b=np.where(X>0,np.minimum(3.,.05*X),-np.minimum(.11*np.maximum(-X,0)**(2/3),9)).copy(); s=np.where(X>150,0.,dep).astype(float).copy(); du=np.zeros(N); pl=np.full(N,1.-bare); v0=(b*A).sum(); w=np.array([0.,.5,-.5]); wx=np.cos(w).copy(); wy=np.sin(w).copy(); wt=np.array([.5,.25,.25]); p3=np.full((3,N),wind); bk=np.zeros(8); tot=0.
    for k in range(steps):
        lib.dunes(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),d(20.),v((b<0).astype('u1').copy()),v(np.zeros(N,'u1')),v(np.full(N,1.)),3,v(wx),v(wy),v(wt),v(p3),d(0.),d(qb),d(qd),int(yrs/steps),ct.c_uint64(11+k),v(b),v(s),v(du),v(pl),v(bk)); tot+=bk[1]
    return b,s,du,pl,((b*A).sum()-v0)/max(tot,1.),tot,bk
if __name__=='__main__':
    import time
    for k,(y,q) in enumerate(((1000,3.),(5000,3.),(5000,8.))):
        t=time.time(); b,s,du,pl,e,tot,bk=run(y,q); m=np.abs(Y)<1500; n=1920;dx=W/n; B=M.grid(n,b)[int((C-1700)/dx):int((C+1700)/dx),int((C-500)/dx):int((C+3500)/dx)]; im=60+195*shade(B*2,dx,300,35); im[B<0]*=.5; Image.fromarray(im.clip(0,255).astype('u1')).resize((800,680)).save(f'/tmp/d{k}.png')
        cr=[b[m&(np.abs(X-c)<40)].max() for c in (60,120,200,300,500,800,1200,2000)]; print(y,q,'err %.1e'%e,'supplied m3/m/yr %.2f'%(tot/3600/y),'highest by distance',np.round(cr,1),'inland reach 95%% %.0f m'%np.quantile(np.repeat(X[m],np.minimum((du[m]*10).astype(int),2000)),.95) if du[m].max()>.1 else '','%.1f s'%(time.time()-t),'bare share of dune %.2f'%(pl[du>.5]<.3).mean())
