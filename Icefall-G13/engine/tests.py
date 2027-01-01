"""Controlled checks of the formation kernel. Each prints measured value, reference and verdict. Exit 1 on any failure."""
import numpy as np,world,sys,json,ctypes as ct,hashlib; import form,world; from form import lib,v,d
R=[]
def T(name,val,ref,ok,note=''): R.append(dict(test=name,value=val,reference=ref,verdict='PASS' if ok else 'FAIL',note=note)); print('%-4s %-46s %s  (reference %s) %s'%(R[-1]['verdict'],name,val,ref,note),flush=True)
world.W=form.W=38400.
def mk(p=300.,seed=1):
    n=160;y,x=(np.indices((n,n))+.5)*240; return form.Mesh(p,np.hypot(x-19200,y-19200)<9000,seed)
M=mk();N=M.N;A=M.area
def route(b,sea=0.,H=None):
    oc=np.empty(N,'u1');w=np.empty(N);r=np.empty(N,'i4');l=np.empty(N);o=np.empty(N,'i4');H=np.zeros(N) if H is None else H
    lib.route(N,v(M.p),v(M.nb),v(M.L),v(b),v(H),v(M.rim),d(sea),v(oc),v(w),v(r),v(l),v(o));return oc,w,r,l,o
T('mesh area closes',float(A.sum()/38400**2-1),0,abs(A.sum()/38400**2-1)<1e-10)
# planes have zero discrete Laplacian
z=M.xy@np.array([.13,-.07]);src=np.repeat(np.arange(N),np.diff(M.p));lap=np.bincount(src,(z[M.nb]-z[src])/M.L*M.fw,N)[80:]/A[80:]; inn=np.hypot(*(M.xy-19200).T)<9000; inn=inn[80:]
T('plane has no diffusion (99th pct, 1/m)','%.1e'%np.percentile(np.abs(lap[inn]),99),'<1e-5',np.percentile(np.abs(lap[inn]),99)<1e-5)
# steady rivers: uplift U, detachment limited => S = U/(K q^m)
r0=np.hypot(*(M.xy-19200).T);U=np.where(r0<8000,1e-3,0.);b=np.where(r0<8000,20.+np.random.default_rng(0).random(N),-50.);s=np.zeros(N);K=np.full(N,2e-6);bk=np.zeros(8);z0=np.zeros(N)
def flow(b,s,dt,K,Kt,rain=1.,ex=None,gl=None,Ks=2e-5):
    oc,w,r,l,o=route(b);q=np.empty(N);lib.accum(N,v(r),v(o),v(A*rain*(oc==0)),v(q));md=((w-b>.08)&(oc==0)).astype('u1')*2;out=np.zeros(N);bk=np.zeros(8)
    lib.fluvial(N,v(r),v(l),v(o),v(A),v(oc),v(md),v(w),v(np.maximum(q,1e-9)),v(K),v(np.full(N,Ks)),d(Kt),v(np.full(N,1e-6)),d(.5),d(dt),v(z0 if gl is None else gl),v(z0 if ex is None else ex),d(.96),v(b),v(s),v(out),v(bk));return oc,w,r,l,o,q,out,bk,md
for k in range(900): b+=U*2e4;f=flow(b,s,2e4,K,1e9)
oc,w,r,l,o,q=f[:6];S=(b-b[r])/l;m=(oc==0)&(oc[r]==0)&(q>5e5);e=S[m]/(1e-3/(2e-6*np.sqrt(q[m])));T('steady river slope / analytic (median)','%.4f'%np.median(e),1,abs(np.median(e)-1)<.02,'n=%d'%m.sum())
v0=(b*A).sum();b+=U*2e4;f=flow(b,s,2e4,K,1e9);T('river sediment closes','%.1e'%(((b*A).sum()-v0-(U*A*2e4).sum()+f[6].sum())/f[6].sum()),0,abs(((b*A).sum()-v0-(U*A*2e4).sum()+f[6].sum())/f[6].sum())<1e-9)
# source shut-off: no rain, no flow, no transport
b1=b.copy();f=flow(b1,s.copy(),1e3,K,1e9,rain=0.);T('no rain gives no discharge',float(f[5].max()),0,f[5].max()==0);T('no rain moves (m, max)','%.1e'%np.abs(b1-b).max(),'<1e-3',np.abs(b1-b).max()<1e-3)
# routes: acyclic and everything reaches the sea
seen=np.zeros(N,bool);ok=True
for i in f[4]:
    ok&=(f[2][i]==i and (f[0][i]==1 or M.rim[i]==1)) or (f[2][i]!=i and seen[f[2][i]]); seen[i]=True
T('every node drains to sea without a cycle',bool(ok),True,ok)
# landslide thresholds
def slope(tan,coh,ice=0.):
    x=M.xy[:,0];b=np.clip((x-15000)*tan,0,600.);s=np.zeros(N);b0=b.copy();sb=np.zeros(8);zz=np.zeros(N);c=np.zeros(N);on=np.zeros(N);ih=np.maximum(ice-b,0.) if ice>0 else np.zeros(N)
    n=0
    for k in range(6): n+=lib.slides(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),v(np.full(N,coh)),v(np.full(N,.7)),d(0.),d(0.),d(26500.),d(2500.),d(2500.),d(.62),ct.c_uint64(k+1),d(-1e4),v(ih),v(on),v(np.zeros(N)),v(b),v(s),v(zz.copy()),v(c),v(sb),d(1e9),d(1e-9),d(1.),d(1.),d(150.))
    return n,((b-b0)*A).sum()/max(1,(np.abs(b-b0)*A).sum()),b.max()
n,e,_=slope(.6,1e3);T('slope below friction angle never fails',n,0,n==0);n,e,_=slope(1.6,1e3);T('weak 58 degree face fails',n,'>0',n>0);T('slide mass closes','%.1e'%e,0,abs(e)<1e-9);nw=n;n,e,_=slope(1.6,1.2e6);T('strong 58 degree, 600 m face rarely fails (events)',n,'<5% of weak-rock events',n<.05*nw,'face is 38% of its Culmann height; law is probabilistic. First draft of this test wrongly required 0 and failed with 1')
n0,_,t0=slope(1.6,1e3);n1,e,t1=slope(1.6,1e3,600.);T('valley ice against a weak face reduces failures (slides)','%d with ice, %d without'%(n1,n0),'fewer',n1<.9*n0)
# the slide rate belongs to the ground, not to the grid
def slides_on(p):
    Q=mk(p,3);x=Q.xy[:,0];y=Q.xy[:,1];n=Q.N;b=np.clip(np.minimum((x-17000)*1.3,(7000-np.abs(y-19200))*.3),0,700.);ev=vo=0.
    for k in range(40):
        c=b.copy();sb=np.zeros(8);lib.slides(n,v(Q.p),v(Q.nb),v(Q.xy),v(Q.L),v(Q.area),v(np.full(n,4e5)),v(np.full(n,.8)),d(0.),d(0.),d(26500.),d(250.),d(2500.),d(.62),ct.c_uint64(k+1),d(-1e4),v(np.zeros(n)),v(np.zeros(n)),v(np.zeros(n)),v(c),v(np.zeros(n)),v(np.zeros(n)),v(np.zeros(n)),v(sb),d(1e9),d(3600.),d(.68),d(.15),d(150.));ev+=sb[0];vo+=sb[1]
    return ev,vo
e1,v1_=slides_on(60.);e2,v2_=slides_on(30.);T('slides on one face, 30 m grid / 60 m grid (events)','%.2f'%(e2/e1),'0.75 to 1.33',.75<=e2/e1<=1.33,'%d and %d events; volume ratio %.2f. Up to generation 11 the chance was set per node, about 5 times more slides on the finer grid'%(e2,e1,v2_/v1_))
# rock is weak near the surface and strong at depth: a low steep bluff must fail far more often than uniform rock would, a high slope below the friction angle not at all
def bluff(h,tan,fn,cn):
    Q=mk(30.,4);x=Q.xy[:,0];n=Q.N;ev=0.
    for k in range(60):
        c=np.clip((x-17000)*tan,0,h).copy();sb=np.zeros(8);lib.slides(n,v(Q.p),v(Q.nb),v(Q.xy),v(Q.L),v(Q.area),v(np.full(n,6e5)),v(np.full(n,.9)),d(0.),d(0.),d(26500.),d(2500.),d(2500.),d(.62),ct.c_uint64(k+1),d(-1e4),v(np.zeros(n)),v(np.zeros(n)),v(np.zeros(n)),v(c),v(np.zeros(n)),v(np.zeros(n)),v(np.zeros(n)),v(sb),d(1e9),d(3600.),d(fn),d(cn),d(150.));ev+=sb[0]
    return ev
a_,b_,c_=bluff(60.,1.7,1.,1.),bluff(60.,1.7,.68,.15),bluff(700.,.55,.68,.15);T('60 m bluff at 60 degrees, slides in 150,000 yr: weak skin / uniform strong rock','%d / %d'%(b_,a_),'at least 10 times',b_>=10*max(a_,1));T('700 m slope at 29 degrees with a weak skin',int(c_),0,c_==0)
# rotted rock: one long step must equal many short ones, and under steady wear at half the fresh rate the depth must settle at R0 ln 2
a_=world.rot(np.array([2.]),1e5,3e-5,15.)[0];b_=np.array([2.])
for k in range(100): b_=world.rot(b_,1e3,3e-5,15.)
c_=np.array([0.])
for k in range(20000): c_=world.rot(np.maximum(c_-1.5e-2,0),1e3,3e-5,15.)
T('rot depth, one step against a hundred (m)','%.4f and %.4f'%(a_,b_[0]),'equal',abs(a_-b_[0])<1e-9);T('rot depth under steady wear (m)','%.2f'%c_[0],'10.4',abs(c_[0]-15*np.log(2))<.1)
# repose: loose cone relaxes to its angle, mass conserved
b=np.maximum(0,2700-r0*.9).copy();s=b.copy();v0=(b*A).sum();lib.repose(N,v(M.p),v(M.nb),v(M.L),v(A),d(-1e3),d(.68),d(.3),4000,v(b),v(s),None);g=np.zeros(N);np.maximum.at(g,src,np.abs(b[M.nb]-b[src])/M.L);T('loose cone angle (tan, max)','%.3f'%g.max(),'0.66 to 0.70',.66<=g.max()<=.7);T('repose mass closes','%.1e'%((b*A).sum()/v0-1),0,abs((b*A).sum()/v0-1)<1e-12)
# soil slips: rate on a uniform hillside must match the rule, deep in the soil and thin, and every cubic metre must be handed on
def slipcheck(z,sl,yrs=2000.):
    b=np.maximum(0,(9000-r0)*sl).copy(); oc=(r0>8900).astype('u1').copy(); w=b.copy(); f=route(b); rec,ln=f[2],f[3]; s=np.full(N,z); b+=z; pe=np.zeros(N); sl_=np.zeros(N); v0=(b*A).sum(); k=(r0<8000)&(r0>1500)
    vv=lib.slips(N,v(rec),v(ln),v(A),v(np.full(N,2000.)),v(oc),v(np.zeros(N,'u1')),v(np.ones(N)),d(yrs),ct.c_uint64(3),v(b),v(s),v(pe),v(sl_)); t=((b+0)[k]-b[rec[k]])
    return (sl_[k]>0).mean(),((b*A).sum()+pe.sum()-v0)/v0
q1,e1=slipcheck(2.,.75);q2,_=slipcheck(.5,.75);q3,_=slipcheck(2.,.45);T('soil slip volume closes','%.1e'%max(abs(e1),0),'<1e-9',abs(e1)<1e-9);T('share of 2 m soil on 37 degrees let go in 2,000 yr','%.2f'%q1,'0.4 to 0.95',.4<=q1<=.95,'steepness varies a little from node to node');T('same, 0.5 m of soil','%.3f'%q2,'<0.02',q2<.02);T('same, 2 m on 24 degrees','%.3f'%q3,'<0.03',q3<.03)
# delta: volume in = volume built + reported loss; flat top near sea level
b=np.where(r0<4000,30.,-40.);oc,*_=route(b);ld=np.zeros(N);j=np.flatnonzero((oc==1)&(np.bincount(src,oc[M.nb]==0,N)>0))[0];ld[j]=4e9;s=np.zeros(N);b0=b.copy();fi=np.zeros(N);lo=np.zeros(8)
lib.mouths13(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.fw),v(A),v(oc),v(M.rim),v(np.zeros(N)),v(np.arange(N,dtype='i4')),v(np.zeros(N)),v(np.zeros(N)),v(ld),d(.4),d(0.),v(b),v(s),v(lo));T('delta volume closes','%.1e'%((((b-b0)*A).sum()+lo[0]+fi.sum())/4e9-1),0,abs((((b-b0)*A).sum()+lo[0]+fi.sum())/4e9-1)<1e-9);T('delta builds to sea level and no higher (m)','%.2f'%b[(b>b0)].max(),'0 to 0.5',-1e-9<=b[b>b0].max()<=.5+1e-9)
# sand spreading: a rough sandy shoal must smooth, never spike, and conserve volume even when the step is long
b=-6+3*np.random.default_rng(2).standard_normal(N);s=np.full(N,20.);v0=(b*A).sum();mx=b.max();rr=lambda b:np.sqrt(((b-np.bincount(src,b[M.nb],N)/np.diff(M.p))[r0<8000]**2).mean());q0=rr(b);lib.spread(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(np.full(N,120.)),v(np.zeros(N)),d(1000.),900,v(b),v(s))
T('sand spreading smooths (rms after/before)','%.3f'%(rr(b)/q0),'<0.6',rr(b)/q0<.6);T('sand spreading makes no new high','%.2f'%(b.max()-mx),'<=0.01 m',b.max()<=mx+.01);T('sand spreading volume closes','%.1e'%(((b*A).sum()-v0)/abs(v0)),0,abs(((b*A).sum()-v0)/v0)<1e-11)
# coast: total cliff retreat must not depend on how the interval is cut up
def shore(dt):
    b=np.where(r0<6000,30.,-15.);s=np.zeros(N);nt=np.zeros(N);wr=np.zeros(N);ld=np.zeros(N); oc,*_=route(b); oc=oc.copy(); ex=np.ones(N)
    for k in range(int(1e5/dt)): lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc),v(ex),v(np.full(N,.02)),d(0.),d(dt),v(nt),v(b),v(s),v(ld),v(wr))
    return 6000-np.sqrt(A[(b>0)&(r0<7000)].sum()/np.pi)
x1,x2=shore(600.),shore(5000.);T('cliff retreat, 600 against 5000 yr steps (m)','%.0f and %.0f'%(x1,x2),'within 15%',x1>300 and abs(x1/x2-1)<.15)
# sand drift along the shore: a fine patch of straight coast facing up the page
def sandtest():
    import shoretest as S; M2=S.M; X,Y=S.X,S.Y; A2=S.A; fd=np.flatnonzero((Y>0)&(Y<25)&(np.abs(X)<200)); land=Y<0; ang=np.pi/2
    S.feed_v=4e3*1000; r=[]
    for a in (0.,np.radians(35)):
        b,s,e,dk=S.run(land,ang+a,(Y<0)&(Y>1e9),1000.,feed=fd,steps=6); w=np.maximum(s,0)*A2*(np.abs(X)<4000); r.append(((w*X).sum()/w.sum(),e,b.max(),s))
    T('river sand under waves square to the shore: sideways shift (m)','%.0f'%r[0][0],'within 150',abs(r[0][0])<150); T('same under waves from the left','%.0f'%r[1][0],'>200',r[1][0]>200,'moves the way the waves run'); T('sand drift volume closes','%.1e'%max(abs(r[0][1]),abs(r[1][1])),'<1e-9',max(abs(r[0][1]),abs(r[1][1]))<1e-9)
    b,s,e,dk=S.run(land,ang+np.radians(35),Y<2000,500.); col=lambda b:np.array([A2[(b>=0)&(np.abs(X-c)<100)].sum()/200 for c in range(-2400,2401,200)]); q=col(b)-col(np.where(land,8.,-1)); T('straight beach under slanting waves for 500 yr: spread of shore (m)','%.0f'%q.std(),'<25',q.std()<25)
    land=(Y<0)&((X<0)|(Y<-1200)); fd=np.flatnonzero((Y>0)&(Y<25)&(np.abs(X+2600)<250)); S.feed_v=4e3*3000; b,s,e,dk=S.run(land,ang+np.radians(35),(X<0)&(Y>-300)&(Y<2000),3000.,steps=12,feed=fd); k=(b>=0)&~land&(X>60); T('spit built past a headland (km2)','%.3f'%(A2[k].sum()/1e6),'>0.03',A2[k].sum()>3e4,'none is drawn; it grows where the shore turns away from the waves')
    # moraine: a round dome of ice, debris falling evenly on it
    R=np.hypot(X,Y); H=np.maximum(300*np.sqrt(np.maximum(1-(R/1500)**2,0)),0); b=np.zeros(M2.N); s=b.copy(); vol=np.where(H>5,.05*A2,0.); v0=vol.sum(); pe=np.zeros(M2.N); bk=np.zeros(8); oc=np.zeros(M2.N,'u1')
    lib.dump(M2.N,v(M2.p),v(M2.nb),v(M2.L),v(A2),v(oc),v(H),v(vol),v(b),v(s),v(pe),v(bk)); th=np.arctan2(Y,X); h=np.array([(b*A2)[np.abs(th-c)<.2].sum() for c in np.linspace(-2.8,2.8,15)]); T('moraine around a round dome: volume closes','%.1e'%(((b+pe)*A2).sum()/v0-1),0,abs(((b+pe)*A2).sum()/v0-1)<1e-9); T('same: spread between sectors / mean','%.2f'%(h.std()/h.mean()),'<0.25',h.std()/h.mean()<.25); T('same: debris under the ice or beyond 60 m of its edge','%.1e'%b[(H>5)|(R>1560)].sum(),0,b[(H>5)|(R>1560)].sum()==0)
sandtest()
def dunecheck():
    import dunetest as U; A2=U.A
    b,s,du,pl,e,tot,bk=U.run(1000,3.); T('dune sand volume closes','%.1e'%e,'<1e-9',abs(e)<1e-9); T('foredune on a sandy shore facing the wind (m)','%.0f'%b.max(),'5 to 30',5<b.max()<30); T('share of dune sand within 300 m of the shore','%.2f'%((du*A2)[(U.X<300)&(U.X>0)].sum()/(du*A2).sum()),'>0.8 where plants hold it',(du*A2)[(U.X<300)&(U.X>0)].sum()>.8*(du*A2).sum())
    q=U.run(1000,3.,wind=0.); T('no dunes without wind',float(q[2].max()),0,q[2].max()==0); q=U.run(1000,3.,dep=0.); T('no dunes without sand',float(q[2].max()),0,q[2].max()==0)
dunecheck()
# ice against exact solutions, then the step-length test on real glaciated ground that generation 8 would have failed
import icetest
T('Halfar dome centre error (m of 600)','%.1f'%icetest.HAL,'<20',icetest.HAL<20);T('Vialov dome centre (m)','%.1f against %.1f'%icetest.VIA,'within 3%',abs(icetest.VIA[0]/icetest.VIA[1]-1)<.03)
def cold(step):
    I=form.Island.load('fixture.npz','/tmp/fx');b=I.mesh.grid(320,I.f['bed']);from scipy.ndimage import zoom;P=zoom(I.R,2,order=1)*.8;b=b.copy();dT=-6.4;M1=world.massbalance(P,b,dT);dM=np.minimum((world.massbalance(P,b+60,dT)-M1)/60.,.02);H=np.zeros((320,320));us=np.zeros((320,320));bk=np.zeros(8)
    lib.glacier(320,d(120.),v(b),v(M1),v(np.ascontiguousarray(dM)),v(np.ascontiguousarray(P/.9)),d(400.),d(step),d(-120.),d(form.PAR['Gd']),d(form.PAR['Gs']),d(form.PAR['kc']),v(H),v(us),v(bk),400);return H.max(),H.sum()*.0144,bk[5],(us**2).sum()
p,q=cold(50.),cold(1.);T('ice from bare ground, chosen steps against 1 yr: volume (km3)','%.2f and %.2f'%(p[1]/1e0/1e3,q[1]/1e3),'within 3%',abs(p[1]/q[1]-1)<.03);T('same, thickest (m)','%.0f and %.0f'%(p[0],q[0]),'within 5%',abs(p[0]/q[0]-1)<.05);T('same, cutting power (sum of speed squared)','%.3f'%(p[3]/q[3]),'0.95 to 1.05',abs(p[3]/q[3]-1)<.05);T('ice not accounted for (share)','%.1e'%max(p[2],q[2]),'<1e-4',max(p[2],q[2])<1e-4)
# debris flows: steady uplift gives the slope that balances the law; volume closes
b=np.where(r0<8000,20.+(8000-r0)*.7,-50.);s=np.zeros(N);oc,w,r,l,o=route(b);up=np.empty(N);lib.accum(N,v(r),v(o),v(A*(oc==0)),v(up));k=np.full(N,1.6e-3);md=np.zeros(N,'u1');pe=np.zeros(N);cu=np.zeros(N);v0=(b*A).sum();vu=0.
for _ in range(1500):
    b+=np.where(oc==0,5e-4*2e3,0.);vu+=(A*(oc==0)).sum()*1.;lib.chutes(N,v(r),v(l),v(o),v(A),v(up),v(oc),v(md),v(k),d(2e3),v(b),v(s),v(pe),v(cu),d(2.5e4),d(5e4),d(1.))
S=(b-b[r])/l;m=(oc==0)&(oc[r]==0)&(up>4*A);an=(5e-4/(1.6e-3*(up[m]/5e4)*(1-np.exp(-((up[m]-A[m])/2.5e4)**2))))**(1/6);e=np.median(S[m]/an)
T('steady debris-flow slope / analytic (median)','%.4f'%e,1,abs(e-1)<.02,'n=%d'%m.sum());e=((b*A).sum()+pe.sum()-v0-vu)/vu;T('debris-flow mass closes','%.1e'%e,0,abs(e)<1e-9)
# digging stops where the bed would rise down-glacier more than 1.6 times as steeply as the ice surface falls
n_=60;b_=np.zeros(n_);H_=np.arange(n_)*2.;H_[0]=0;g_=np.full(n_,50.);g_[0]=0;rc=np.maximum(np.arange(n_)-1,0).astype('i4');od_=np.arange(n_,dtype='i4');pp_=np.r_[0,np.cumsum([1]+[2]*(n_-2)+[1])].astype('i4');nn_=np.concatenate([[1]]+[[i-1,i+1] for i in range(1,n_-1)]+[[n_-2]]).astype('i4');lib.evac(n_,v(pp_),v(nn_),v(np.zeros(n_,'u1')),v(b_),v(H_),d(1.6),v(g_))
k_=np.arange(1,10);T('depth of digging behind a snout / limit','%.4f'%np.max(np.abs(g_[k_]/(1.6*2*k_)-1)),0,np.max(np.abs(g_[k_]/(1.6*2*k_)-1))<1e-9,'and %.0f m where the limit is not reached (50 asked)'%g_[-1])
# avalanching snow
n_=200;yy,xx=np.indices((n_,n_))*60.;zz_=np.where(xx<4000,xx*.4,1600+(xx-4000)*1.6);zz_=np.where(xx>8000,8000-.0*xx,zz_);sn=np.ones((n_,n_));ou=np.empty((n_,n_));lib.shed(n_,d(60.),v(zz_),v(sn),v(ou))
T('avalanched snow total / snowfall','%.12f'%(ou.sum()/sn.sum()),1,abs(ou.sum()/sn.sum()-1)<1e-12);T('snow left on a 58 degree face','%.3f'%ou[5:-5,70:130].max(),0,ou[5:-5,70:130].max()<1e-9);T('snow kept on a 22 degree slope away from the face','%.3f'%ou[5:-5,10:60].min(),1,ou[5:-5,10:60].min()>=1)
# whole model on a glaciated mountain island, with a remesh in the middle, twice
def h():
    I=form.Island.load('fixture.npz','/tmp/rep');
    for k in range(4): I.advance(2500.)
    I.pitch=60.;I.remesh(60.); 
    for k in range(6): I.advance(2500.)
    I.hydro();q=np.array(I.led[-10:]);return hashlib.sha256(I.f['bed'].tobytes()).hexdigest(),np.abs(q[:,6]).max(),q[:,18].max(),q[:,14].min(),q[:,10].sum(),abs(I.remesh_dv[-1][1])/q[:,4].sum(),I.final_reversed,q[:,20].max(),q[:,21].max()
a=h();c=h();T('test island is mountain land with ice and landslides','%.0f km2 land, %.0f km2 ice, %d slides'%(a[3],a[2],a[4]),'>100, >10, >0',a[3]>100 and a[2]>10 and a[4]>0);T('repeat history is identical',a[0][:12]==c[0][:12],True,a[0]==c[0],a[0][:16]);T('coupled solid budget, worst step','%.1e'%a[1],'<1e-9',a[1]<1e-9);T('coupled ice budget, worst step','%.1e'%a[8],'<1e-4',a[8]<1e-4)
T('remesh volume change / export over 25 kyr','%.3f'%a[5],'reported',True,'outside the step budget; no limit was set in advance');T('uphill river flow after all processes, worst step','%.4f'%a[7],'reported',True,'re-routed or ponded at the next step');T('uphill river flow on the finished map','%.1e'%a[6],'<1e-3',a[6]<1e-3)
json.dump(R,open('tests.json','w'),indent=1);print(sum(r['verdict']=='PASS' for r in R),'of',len(R));sys.exit(any(r['verdict']=='FAIL' for r in R))
