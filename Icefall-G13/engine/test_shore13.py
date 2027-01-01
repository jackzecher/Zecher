"""Run in engine after compilation, or pass the path to an isolated kernel."""
import sys
from ctypes import CDLL, c_double as d, c_void_p
import numpy as np
import time

lib = CDLL(sys.argv[1] if len(sys.argv) > 1 else './land.so')
lib.coast13.restype = d
lib.mouths13.restype = None
def v(a):
    assert a.flags.c_contiguous
    return a.ctypes.data_as(c_void_p)

class Water:
    def __init__(self, nx, ny, dx):
        self.nx, self.ny = nx, ny
        self.dx = dx
        self.N = nx * ny
        x, y = np.indices((ny, nx), dtype=np.int32)[::-1]
        self.x, self.y = x.ravel(), y.ravel()
        self.xy = np.ascontiguousarray(np.stack([self.x,self.y],1),dtype=float)*dx
        db = np.arange(self.N,dtype=np.int32).reshape(ny,nx)
        ii = np.concatenate([db[:,1:].ravel(),db[:,:-1].ravel(),db[1:].ravel(),db[:-1].ravel()])
        jj = np.concatenate([db[:,:-1].ravel(),db[:,1:].ravel(),db[:-1].ravel(),db[1:].ravel()])
        self.nb = jj[np.argsort(ii)]
        self.p = np.r_[0,np.cumsum(np.bincount(ii))].astype(np.int32)
        self.L = np.full(len(ii),float(dx))
        self.fw = self.L.copy()
        self.A = np.full(self.N,dx**2,dtype=float)
        self.rim = (self.x==nx-1).astype('u1')
        self.bed = np.full(self.N,-3.)
        self.oc = np.ones(self.N,'u1')
        self.H = np.zeros(self.N)
        self.rec = np.arange(self.N,dtype=np.int32)
        self.sed, self.q, self.expo, self.load, self.wear, self.notch, self.rate = [np.zeros(self.N) for _ in range(7)]
        self.book = np.zeros(8)
    def mouths(self, frac=.42):
        orig = self.bed.copy()
        lib.mouths13(self.N,v(self.p),v(self.nb),v(self.xy),v(self.L),v(self.fw),v(self.A),
                     v(self.oc),v(self.rim),v(self.H),v(self.rec),v(self.q),v(self.expo),v(self.load),
                     d(frac),d(0.),v(self.bed),v(self.sed),v(self.book))
        a=self.book
        assert np.all(np.isfinite(a))
        assert np.all(self.bed>=orig)
        assert np.all(self.sed>=0)
        np.testing.assert_allclose(np.sum((self.bed-orig)*self.A)+a[0],self.load.sum(),rtol=1e-10,atol=1e-7)
        np.testing.assert_allclose(a[1]+a[5],self.load.sum()*frac,rtol=1e-11,atol=1e-7)
        np.testing.assert_allclose(a[2]+a[6],self.load.sum()*(1.-frac),rtol=1e-11,atol=1e-7)
        assert abs(a[7])<max(1e-9,1e-11*self.load.sum())
        return a
    def coast(self,dt):
        return lib.coast13(self.N,v(self.p),v(self.nb),v(self.L),v(self.A),
                           v(self.oc),v(self.expo),v(self.rate),d(0.),d(dt),
                           v(self.notch),v(self.bed),v(self.sed),v(self.load),v(self.wear))

def test():
    # A shoreline normal to the wet direction, and a closed or open arm behind a barrier.
    for opening in ['closed','open','grounded']:
        w=Water(100,61,20)
        wall=(w.x==50)
        w.oc[w.x<51]=0
        w.bed[wall]=4.
        gate=wall&(w.y==30)
        if opening!='closed': w.bed[gate]=-.4
        if opening=='grounded': w.H[gate]=5.
        src=(w.x==47)&(w.y==30)
        w.load[src]=420.
        a=w.mouths()
        if opening!='open':
            assert a[4]==420. and np.all(w.sed[w.x>50]==0.)
        else: assert a[4]==0. and w.sed[w.x>50].sum()>0.
        print('PASS barrier',opening,'isolated m3',a[4],'far side total m3',np.round(np.dot(w.A[w.x>50],w.sed[w.x>50]),5))
    w=Water(41,41,25.)
    w.bed[(w.x==20)&(w.y!=20)]=5.
    w.bed[(w.x==20)&(w.y==20)]=.65
    w.load[(w.x==5)&(w.y==20)]=500
    a=w.mouths()
    assert a[4]==500.
    print('PASS tide cannot cross a dry sill')
    # Concentrated sediment pulse into constant-depth water.
    w=Water(160,160,120.)
    w.bed[:]=-40.; w.load[(w.x==10)&(w.y==80)]=4.e9
    a=w.mouths(.40)
    assert 0<=w.bed.max()<=.5+1.e-10
    print('PASS large-pulse volume & cap',a,'maximum elevation',w.bed.max())
    w=Water(160,100,20.)
    assert np.all(w.mouths()==0.)
    print('PASS no source gives zero deposition')
    # Cross-shore export with different exposures and settling classes.
    ret=[]
    for exposure in (0.,1.):
        w=Water(201,51,20.)
        w.expo[:]=exposure
        w.load[(w.x==0)&(w.y==25)]=100.
        a=w.mouths(.5)
        assert a[1]>a[2]
        ret.append(a[2])
    assert ret[0]>ret[1]
    print('PASS wave stirring reduces fine capture (quiet/open)',ret)
    # Direction from a true channel donor deflects the parcel toward one branch.
    moments=[]
    for rev in (-1,1):
        w=Water(81,61,20.)
        w.rim=((w.x==0)|(w.x==80)).astype('u1')
        w.expo[:]=.3
        i=30*w.nx+40; w.load[i]=1000.
        w.q[i-rev]=1.e8;w.rec[i-rev]=i;w.oc[i-rev]=0
        w.mouths()
        moments.append(np.dot(w.x-40,w.sed)/w.sed.sum())
    assert moments[0]<0. and moments[1]>0.
    print('PASS channel inlet momentum',moments)
    # Fully erodible shore. Constant wave energy, nominal 0.25 m/yr.
    for dx in (10,20,40):
        for dt in (25,250,1000):
            w=Water(250,8,dx)
            l=(w.x>0)
            w.oc[l]=0; w.bed[l]=2.;w.sed[l]=6.;w.expo[:]=1.
            orig=w.bed.copy();V=0.
            for _ in range(int(2000/dt)):V+=w.coast(dt)
            adv=dx*(np.sum(w.oc)-w.ny)/w.ny
            partial=w.notch.sum()*dx/w.ny
            assert abs(adv+partial-500.)<1e-8
            np.testing.assert_allclose([V,w.load.sum()],np.sum((orig-w.bed)*w.A),rtol=1e-12)
            print('PASS soft retreat, dx dt actual',dx,dt,adv+partial)
    for nx in (160,320):
        w=Water(nx,nx,38400./nx)
        w.load[w.x==0]=20.
        ts=time.perf_counter()
        for _ in range(2):w.mouths()
        print('timing, regular all-water mesh seconds',nx**2,(time.perf_counter()-ts)/2)

if __name__=='__main__': test()
