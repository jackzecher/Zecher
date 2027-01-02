"""A straight channel with a flat gravel bed and a 2 cm roughness: do bars form, and how long and high are they? Theory and flumes: none when the flood is narrower than about 10 depths, single alternate bars up to about 50, several rows beyond."""
import sys,numpy as np,time
from geo import *
W,S0,Q,D,hours,fac=[float(x) for x in sys.argv[1:7]];L=float(sys.argv[7]) if len(sys.argv)>7 else 500;sp=2.
r=np.random.default_rng(1);nx,ny=int(L/sp),int((W+12)/sp);p=np.indices((ny,nx)).reshape(2,-1).T+.5+r.uniform(-.3,.3,(nx*ny,2));p=p[:,::-1]*sp;p[:,1]-=6;g=build(p,9.);N=len(p);X,Y=p.T;wall=(Y<0)|(Y>W);z=S0*X+np.where(wall,5.,r.uniform(-.02,.02,N));s=np.where(wall,0.,6.);o=((X<2.2)&~wall).astype('u1');src=np.where((X>L-4)&~wall,1.,0.);src*=Q/src.sum();fix=((X<5)|(X>L-9)).astype('u1');hn=(.043*Q/(W*S0**.5))**.6;h=np.where(wall,0.,hn);hu,hv=np.where(wall,0,-Q/W),np.zeros(N);so=np.full(N,S0)
run(g,z,s,h,hu,hv,src,o,so,fix,300.,n=.043);t0=time.time();A=g['A'];m=~wall&(X>60)&(X<L-60);print('width/depth %.0f, slope %.3f, total drag number %.3f'%(W/hn,S0,S0*hn/1.65/D),flush=True)
for a in range(int(hours/fac)):
    run(g,z,s,h,hu,hv,src,o,so,fix,3600.,n=.043,d50=D,factor=fac,spiral=7.,every=2)
    if (a+1)%max(1,int(hours/fac/6))==0:
        c=np.polyfit(X[m],z[m],1);e=z-np.polyval(c,X);left,right=m&(Y<W/3),m&(Y>2*W/3);bn=np.arange(60,L-60,10.);f=lambda k:np.array([e[k&(X>=x)&(X<x+10)].mean() for x in bn]);d_=f(left)-f(right);F=np.abs(np.fft.rfft(d_-d_.mean()));lam=(L-120)/max(1,F[1:].argmax()+1);print('  %4.0f h: bed height spread %.2f m (5-95%%), side to side swing %.2f m, main length %.0f m = %.1f widths, dry at flood %.0f%%, %.0f s'%((a+1)*fac,np.subtract(*np.percentile(e[m],[95,5])),d_.std()*2,lam,lam/W,100*(h[m]<.05).mean(),time.time()-t0),flush=True)
np.savez(f'bars_{int(W)}_{S0}.npz',p=p,z=z,h=h,wall=wall)
