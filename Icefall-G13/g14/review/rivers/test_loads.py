"""The load-spreading and debris-flow switches on a made-up mesh: volume kept, nothing lands in the sea, the published law comes out as published."""
import sys,types,numpy as np
sys.path.insert(0,sys.argv[1]+'/build/engine');import river
g=np.random.default_rng(1);n=400;N=6000;own=np.r_[np.arange(300),g.integers(300,n,N-300)];cnt=np.bincount(own,minlength=n);single=cnt[own]==1
M=types.SimpleNamespace(N=N,area=g.uniform(10,30,N),m=np.where(single,1,4),sq=types.SimpleNamespace(own=own,many=np.flatnonzero(~single),M=types.SimpleNamespace(N=n)))
ocean=(g.random(N)<.1).astype('u1');mode=g.choice([0,1,2],N,p=[.8,.1,.1]).astype('u1');was=g.uniform(0,5,N);vol=was.copy();hit=np.flatnonzero((ocean==0)&(mode!=1));h=g.choice(hit,200);np.add.at(vol,h,g.uniform(1,5000,200))
river.OPT='';assert river.spread(M,ocean,mode,vol,was) is vol
river.OPT='s';o=river.spread(M,ocean,mode,vol,was);print('volume error %.1e of %.0f m3'%(o.sum()-vol.sum(),(vol-was).sum()),'| largest load on one point %.0f -> %.0f m3'%((vol-was).max(),(o-was).max()));assert abs(o.sum()-vol.sum())<1e-6 and (o-was).min()>-1e-9;bad=(ocean==1)|(mode==1);assert np.allclose(o[bad&~single],was[bad&~single])
d=(vol-was)/1;r=(o-was)/M.area;k=M.sq.many;t=own[k]
for c in np.unique(t)[:5]:
    q=k[(t==c)&~bad[k]];assert np.ptp(r[q])<1e-9
river.OPT='d';ua=10**g.uniform(2,7,N);k0=np.full(N,1.6e-3);k1=river.debris(M,k0,ua,6e4,1e5,1.);x=ua-M.area;rate=k1*(ua/1e5)*(1-np.exp(-(x/6e4)**2));want=1.6e-3*(ua/2e4)**.15*(1-np.exp(-(x/1e4)**2));f=(M.m>1)&(x>0);e=np.abs(rate-want)[f].max();print('published law reproduced to %.1e m/yr (rates up to %.4f)'%(e,want[f].max()));assert e<1e-9 and np.array_equal(k1[M.m==1],k0[M.m==1])
print('load rules pass')
