"""Controlled checks of sand drift, moraine dumping. Prints and draws."""
import numpy as np,ctypes as ct,sys; from form import lib,v,d,Mesh,W,shoreface; from PIL import Image
C=W/2; S=4500.; n=160; y,x=(np.indices((n,n))+.5)*240; M=Mesh(20.,(np.abs(x-C)<S)&(np.abs(y-C)<1800),5); N=M.N; src=np.repeat(np.arange(N),np.diff(M.p)); X,Y=M.xy.T-C; A=M.area; print('nodes',N)
def run(land,ang,sandbed,yrs,Kl=5e4,feed=None,steps=10,spread=True):
    from scipy.ndimage import gaussian_filter as gf
    b=np.where(land,np.where(sandbed,1.4,8.),-np.clip(.11*np.maximum(np.hypot(0,0)+0*X+D_(land),0)**(2/3),0,9)); s=np.where(sandbed,6.,0.); s=np.where(land&~sandbed,0,s); b=b.copy(); s=s.astype(float).copy(); v0=(b*A).sum(); add=0.
    for k in range(steps):
        m=640; dep=np.ascontiguousarray(-M.grid(m,b)); wet=(dep>0).astype('u1').copy(); wet[(np.abs(np.arange(m)*W/m-C)>2600)]=np.where(wet[(np.abs(np.arange(m)*W/m-C)>2600)]>0,2,0); nd=32; an=np.arange(nd)*2*np.pi/nd; ww=.05+np.maximum(0,np.cos(an-ang))**2; ww/=ww.sum(); E=[np.zeros((m,m)) for _ in range(4)]
        lib.fetch(m,d(W/m),v(wet),nd,v(ww),v(an),d(2000.),v(dep),*(v(q) for q in E)); T=[M.node(gf(q,.7)) for q in E]
        if feed is not None: # sand arrives at one river mouth and goes through the engine's own delta routine
            oc=(b<0).astype('u1').copy(); q=np.flatnonzero(oc); j=q[np.hypot(X[q]-X[feed].mean(),Y[q]-Y[feed].mean()).argmin()]; ld=np.zeros(N); ld[j]=feed_v/steps; fi=np.empty(N); lo=np.zeros(1); lib.mouths(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc),v(ld),d(1.),d(.0016),d(.05),d(0.),v(b),v(s),v(fi),v(lo),d(0)); add+=feed_v/steps-lo[0]
        dk=np.zeros(8); lib.drift(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),d(20.),v((b<0).astype('u1').copy()),*(v(q) for q in T[1:]),d(Kl),d(0.),d(1.5),d(yrs/steps),d(.06),ct.c_uint64(7+k),v(b),v(s),v(dk))
        e=M.node(gf(E[0],.7)); dp=np.maximum(-b,0); nbo=np.zeros(N,bool); nbo[src[b[M.nb]<0]]=True; mob=np.where(b<0,260*e*np.exp(-dp/7.)+.6*np.exp(-dp/30.),np.where(nbo&(b<2.2)&(s>.8),130*e+4.,0.)); lib.repose(N,v(M.p),v(M.nb),v(M.L),v(A),d(0.),d(.68),d(.12),60,v(b),v(s),None); lib.spread(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(mob),v(shoreface(M,src,b,0.,((dp<25)&(b<0)|nbo)&(b<4),20.)),d(yrs/steps),900,v(b),v(s))
    return b,s,((b*A).sum()-v0-add)/max(abs(add),1e5),dk
def D_(land):
    from scipy.spatial import cKDTree
    return np.where(land,0,cKDTree(M.xy[land]).query(M.xy)[0])
def pic(b,s,o):
    n=1920; dx=W/n; f=lambda q:M.grid(n,q)[int((C-1800)/dx):int((C+1800)/dx),int((C-4400)/dx):int((C+4400)/dx)][::-1]; B=f(b);Z=f(s); im=np.zeros(B.shape+(3,)); im[B<0]=np.array([40,90,150]); im[B<0]+=(np.clip(1+B[B<0]/12,0,1)*110)[:,None]; im[B>=0]=[110,140,90]; im[(B>=0)&(Z>.3)]=[235,210,130]; Image.fromarray(im.clip(0,255).astype('u1')).resize((1100,450)).save(o)
feed_v=0.
if __name__=='__main__':
    # 1 straight sandy coast facing up the page, waves from upper left at 35 degrees, uniform: no net change
    land=Y<0; ang=np.pi/2+np.radians(35); b,s,e,dk=run(land,ang,Y<2000,500.); m=np.abs(X)<2500; col=lambda b:np.array([A[(b>=0)&(np.abs(X-c)<100)].sum()/200 for c in range(-2400,2401,200)]); c0=col(np.where(land,8.,-1)); print('straight coast: shore change (m), rms %.1f mean %.1f, volume err %.1e, moved %.2e'%((col(b)-c0).std(),(col(b)-c0).mean(),e,dk[0])); pic(b,s,'/tmp/s1.png')
    # 2 sandy headland coast ending at a bay: spit
    land=(Y<0)&((X<0)|(Y<-1200)); fd=np.flatnonzero((Y>0)&(Y<25)&(np.abs(X+2600)<250)); feed_v=4e3*4000; b,s,e,dk=run(land,ang,(X<0)&(Y>-300)&(Y<2000),4000.,steps=16,feed=fd); print('bay: volume err %.1e nodes %d'%(e,dk[1]),'land built in the bay %.3f km2'%(A[(b>=0)&~land&(X>0)].sum()/1e6)); pic(b,s,'/tmp/s2.png')
