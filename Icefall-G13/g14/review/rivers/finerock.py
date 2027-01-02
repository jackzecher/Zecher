"""Exploration only: rock detail finer than the model's 30 m grid, from the same published statistics, inside the finer square.

Cracks. The model draws crushed zones from a length law measured on Bomlo, Norway (Ceccato and others 2022: cumulative exponent 1.88, reported to hold
from 1 m to 10 km), but only those longer than 250 m, each painted at least 24 m wide because its rock grid is 30 m. Here the same zones keep their
places and are painted at their own width (1 % of length, the model's assumption), and the same law is carried on down to SHORT metres, with the same clustering and the same three directions.
Layers. The model gives rock strength and joint condition nearly equal variation at each halving of scale from 800 m to 50 m. Here that goes on below 50 m.
Both are limited by the local point spacing, so at 20 m spacing nothing changes. Nobody places anything: a second fixed random number list, by island seed only. draw = 1, 2, ... takes another list, so the same statistics with cracks and layers elsewhere."""
import inspect,numpy as np,world
from scipy.ndimage import map_coordinates as mc
SHORT=20.;PACE=1.3                          # 24 m wide at 18.46 m spacing is 1.3 spacings
def zones(seed):
    """The engine's own list of zones, by running its own code to that point."""
    src=inspect.getsource(world.Geology.fine);import textwrap
    a="C_=np.zeros((n,n))";assert src.count(a)==1;src=textwrap.dedent(src).replace(a,a+";s.zones=(cx,cy,ln,th,bend);s.den=den",1);ns=dict(world.__dict__);exec(src,ns)
    old=world.Geology.fine;world.Geology.fine=ns['fine']
    try:g=world.Geology(seed)
    finally:world.Geology.fine=old
    return g
def install(isl,what,draw=0):
    what=set(what.split(','));assert what<={'cracks','layers','mass'};g0=zones(isl.geo.seed);geo=isl.geo;assert np.array_equal(g0.corr,geo.corr),'not the same rock'
    import form;box=np.array(form.FINE['box'],float);r=np.random.default_rng([geo.seed,20270102,1+draw]);n=1280;dx=world.W/n
    cx,cy,ln,th,bend=g0.zones;a=2.88;l0=250.;far=450.
    # shorter zones: as many per length as the same law gives, over the whole island's clustering, kept only near the square
    N=int(round(4200*((l0**(1-a)-SHORT**(1-a))/(12000.**(1-a)-l0**(1-a)))));U=r.random(N);l=(SHORT**(1-a)+U*(l0**(1-a)-SHORT**(1-a)))**(1/(1-a));cdf=np.cumsum(g0.den.ravel());cdf/=cdf[-1]
    k=np.searchsorted(cdf,r.random(N));y,x=(k//n+r.random(N))*dx,(k%n+r.random(N))*dx;t=geo.strike+np.array([.9,-.65,.05])[r.choice(3,N,p=[.4,.35,.25])]+r.normal(0,.16,N);b=r.normal(0,.10,N)
    X,Y,L,T,B=[np.r_[p,q] for p,q in((cx,x),(cy,y),(ln,l),(th,t),(bend,b))]
    keep=np.zeros(len(X),bool)
    for bx_ in np.atleast_2d(box):keep|=(X+L/2+60>bx_[0]-far)&(X-L/2-60<bx_[2]+far)&(Y+L/2+60>bx_[1]-far)&(Y-L/2-60<bx_[3]+far)
    Z=[q[keep] for q in(X,Y,L,T,B)];isl.zones=dict(all=len(X),near=int(keep.sum()),long=int((Z[2]>=l0).sum()))
    M4=2048;h=1.5;q=np.fft.fftfreq(M4,h);KX,KY=np.meshgrid(q,q[:M4]);ca,sa=np.cos(geo.strike),np.sin(geo.strike);u=ca*KX+sa*KY;w=-sa*KX+ca*KY
    def noise(S,an=3.):
        f=np.fft.ifft2(np.fft.fft2(r.standard_normal((M4,M4)))*np.exp(-2*(np.pi*S)**2*((u*an)**2+w**2)).astype('f4')).real.astype('f4');return f/f.std()
    OCT=[25.,12.5,6.25,3.125] if 'layers' in what else [];FM=[noise(S) for S in OCT];FR=[noise(S) for S in OCT]
    from scipy.spatial import cKDTree
    def paint(xy,m):
        """Crushed-zone strength at each finer point: the engine's own shape, at the larger of the true width and 1.3 local spacings."""
        sp=world.W/2080/m;out=np.zeros(len(xy));tr=cKDTree(xy);P=PACE*sp
        for x0,y0,L_,t_,b_ in zip(*Z):
            w_=.01*L_;e=L_/2+3*max(w_,24.)+abs(b_)*L_/4;i=np.array(tr.query_ball_point((x0,y0),e),int)
            if not len(i):continue
            wd=np.maximum(w_,P[i]);ct,st=np.cos(t_),np.sin(t_);X_,Y_=xy[i,0]-x0,xy[i,1]-y0;p=X_*ct+Y_*st;o=-X_*st+Y_*ct-b_*(p*p/L_-L_/8)
            out[i]=np.maximum(out[i],np.minimum(1.,w_/wd*1.15)*np.exp(-(o/wd)**2)*np.clip(1-(2*p/L_)**2,0,1)**.7)
        return 1.5*out
    lay0=geo.layers
    def layers(g,z):
        lay0(g,z);M=isl.mesh
        if len(g['z0'])!=M.N or getattr(M,'m',None) is None:return
        if g.get('fine') is None:
            k=np.flatnonzero(M.m>1)
            if not len(k):g['fine']=(k,);return
            if 'cracks' in what:g['corr']=g['corr'].copy();g['corr'][k]=paint(M.xy[k],M.m[k].astype(float))
            g['fine']=(k,world.W/2080/M.m[k])
        if len(g['fine'])<2:return
        k,sp=g['fine'];dz=z[k];c=[(M.xy[k,1]-g['_cos'][k]*dz)/h-.5,(M.xy[k,0]+g['_sin'][k]*dz)/h-.5];s1=np.zeros(len(k));s2=np.zeros(len(k))
        for S,a,b in zip(OCT,FM,FR):
            use=S>=.7*sp
            if use.any():
                cc=[q[use] for q in c];s1[use]+=.32*mc(a,cc,order=1,mode='grid-wrap')-.5*.32**2;s2[use]+=.09*mc(b,cc,order=1,mode='grid-wrap')
        g['mass'][k]*=np.exp(s1);g['rms'][k]=np.clip(g['rms'][k]*np.exp(s2),.62,1.6)
    geo.layers=layers
    if 'mass' in what:
        # Landslides fail through tens of metres of rock, and the strength they feel was rated on rock that already holds its small cracks. So they go on feeling the 30 m rock, and only wear and weathering feel the finer detail.
        whole=geo.rock
        def rock(g,h,cum):
            if 'whole' not in g:g['whole']=g['corr'].copy()
            g['corr']=g.get('cracked',g['whole']);K=whole(g,h,cum)[0].copy();g['cracked']=g['corr']
            g['corr']=g['whole'];geo.layers=lay0
            try:coh,cover=whole(g,h,cum)[1:]
            finally:geo.layers=layers
            return K,coh,cover
        geo.rock=rock
