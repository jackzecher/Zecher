"""Does the flood model do the textbook things? Still water stays still, a steady flood reaches the normal depth, a dam break runs at the known speed, nothing is lost, and gravel moves as the law says."""
import numpy as np,time
from geo import *
def strip(L,W,sp,seed=1,wall=3):
    g=np.random.default_rng(seed);nx,ny=int(L/sp),int((W+2*wall*sp)/sp);p=np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2));p=p[:,::-1]*sp;p[:,1]-=wall*sp;return p
# still water over rough ground
p=strip(100,40,2.);g=build(p,8.);N=len(p);z=np.random.default_rng(2).uniform(0,1.5,N);h=np.maximum(0,1.2-z);o=np.zeros(N,'u1');hu,hv=np.zeros(N),np.zeros(N);k,t,b=run(g,z,np.zeros(N),h,hu,hv,np.zeros(N),o,np.zeros(N),o,200.);print('still water: fastest flow %.1e m/s, level off by %.1e m'%(np.max(np.hypot(hu,hv)[h>.01]/h[h>.01]),np.abs(h+z-1.2)[h>.01].max()));assert np.max(np.hypot(hu,hv)[h>.01]/h[h>.01])<1e-6
# steady flood in a straight 20 m channel: depth from Manning's law
for S0,Q in((.005,25.),(.02,25.)):
    p=strip(400,20,2.);g=build(p,8.);N=len(p);W=20;z=S0*p[:,0]+np.where((p[:,1]<0)|(p[:,1]>W),6.,0.);o=((p[:,0]<2.2)&(z<5+S0*p[:,0])).astype('u1');src=np.where((p[:,0]>396)&(z<5+S0*400),1.,0.);src*=Q/src.sum();h=np.zeros(N);hu,hv=np.zeros(N),np.zeros(N);t0=time.time();k,t,b=run(g,z,np.zeros(N),h,hu,hv,src,o,np.full(N,S0),np.zeros(N,'u1'),900.);m=(p[:,0]>150)&(p[:,0]<300)&(p[:,1]>0)&(p[:,1]<W);hn=(.035*Q/(W*np.sqrt(S0)))**.6
    print('slope %.3f: depth %.3f m (Manning %.3f), flow out %.2f of %.0f m3/s, water error %.1e, %d steps in %.1f s'%(S0,np.average(h[m],weights=g['A'][m]),hn,(-hu*g['A'])[m].sum()/150,Q,(b[0]-b[1]-(h*g['A']).sum())/b[0],k,time.time()-t0));assert abs(np.average(h[m],weights=g['A'][m])/hn-1)<.12
# dam break on dry level ground without drag: the front runs at 2 sqrt(g h)
p=strip(400,80,1.);g=build(p,4.);N=len(p);z=np.zeros(N);h=np.where(p[:,0]<200,2.,0.);hu,hv=np.zeros(N),np.zeros(N);o=np.zeros(N,'u1');V=(h*g['A']).sum();k,t,b=run(g,z,np.zeros(N),h,hu,hv,np.zeros(N),o,np.zeros(N),o,12.,n=0.);x=p[:,0];c=np.abs(p[:,1]-40)<8;mid=(np.abs(x-200)<3)&c;print('dam break after 12 s: depth at the gate %.3f m (exact %.3f), front at %.0f m (exact %.0f), water error %.1e'%(h[mid].mean(),2*4/9,x[c&(h>.02)].max()-200,2*np.sqrt(9.81*2)*12,(h*g['A']).sum()/V-1));assert abs(h[mid].mean()-8/9)<.05
print('flood model passes')
# gravel: no supply from upstream, so what the bed loses above a line is what the flow carries past it
p=strip(200,30,2.);g=build(p,8.);N=len(p);S0,Q=.01,40.;wall=(p[:,1]<0)|(p[:,1]>30);X=p[:,0];z=S0*X+np.where(wall,6.,0.);o=((X<2.2)&~wall).astype('u1');src=np.where((X>196)&~wall,1.,0.);src*=Q/src.sum();fix=((X<6)|(X>192)).astype('u1');h=np.where(wall,0.,.6);hu,hv=np.where(wall,0,-Q/30.),np.zeros(N)
s=np.where(wall|(X>130),0.,5.);run(g,z,s,h,hu,hv,src,o,np.full(N,S0),fix,200.);z0=z.copy();T=600.;t0=time.time();k,t,b=run(g,z,s,h,hu,hv,src,o,np.full(N,S0),fix,T,d50=.03,factor=1.);m=(X>40)&(X<60)&~wall;A=g['A'];V=np.average(np.hypot(hu,hv)[m]/h[m],weights=A[m]);hm=np.average(h[m],weights=A[m]);ng=.03**(1/6)/21.1;th=ng**2*V**2/(1.65*.03*hm**(1/3))*np.sqrt(.035/ng);qb=3.97*(th-.0495)**1.5*np.sqrt(1.65*9.81*.03**3)*30
lost=((z0-z)*A)[(X>50)&~fix.astype(bool)].sum()*.65/T;print('gravel: drag number %.3f, the law gives %.4f m3/s, the bed upstream lost %.4f; volume error %.1e m3; %.0f s'%(th,qb,lost,(z*A).sum()-(z0*A).sum()-b[2]+b[3],time.time()-t0));assert abs((z*A).sum()-(z0*A).sum()-b[2]+b[3])<1e-6 and .7<lost/qb<1.4
print('gravel passes')
