"""Synthetic T6 tests of the actual compiled kernel against independent solutions."""
from pathlib import Path
import ctypes as ct
import math,os,tempfile,unittest
import numpy as np
from bar import Attack,build,kernel


def chain(h=.55,dx=100.,area=12000.,expo=.5,rock=-2.,notch=.3):
    p = np.array([0,1,3,4],dtype='i4')
    adj = np.array([1,0,2,1],dtype='i4')
    L = np.full(4,dx,dtype='f8')
    A = np.array([3000.,area,7500.])
    sea = np.array([1,0,0],dtype='u1')
    E = np.array([expo,0.,0.])
    rate = np.array([.01,.015,.02])
    damage = np.array([0.,notch,0.])
    z = np.array([-20.,h,10.])
    s = np.array([0.,h-rock,0.])
    return [p,adj,L,A,sea,E,rate,damage,z,s,np.zeros(3),np.zeros(3)]


def apply(f,data,dt):
    def ptr(a):
        return a.ctypes.data_as(ct.c_void_p)
    before = data[8].copy()
    load = data[10].copy()
    v = f(len(before),*map(ptr,data[:7]),0.,dt,*map(ptr,data[7:]))
    np.testing.assert_allclose(v,(before-data[8])@data[3],rtol=2.e-12,atol=1.e-7)
    np.testing.assert_allclose(v,(data[10]-load).sum(),rtol=2.e-12,atol=1.e-7)
    assert data[9].min()>=0.
    return v


class Bar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'BAR_BUILD' in os.environ:
            cls.root = Path(os.environ['BAR_BUILD'])
        else:
            cls.temp = tempfile.TemporaryDirectory()
            cls.root = Path(cls.temp.name)/'build'
            build(cls.root)
        cls.lib = cls.root/'bar0.so'

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls,'temp'):
            cls.temp.cleanup()

    def setUp(self):
        self.f = Attack(self.lib,1.1)

    def test_half_bar(self):
        c = chain()
        volume = apply(self.f,c,200.)
        self.assertAlmostEqual(volume,3300.)
        self.assertAlmostEqual(c[8][1],.275)
        self.assertAlmostEqual(c[8][1]-c[9][1],-2.)
        self.assertEqual(c[7][1],.3)
        self.assertEqual(c[7][2],0.)
        self.assertEqual(c[10][0],volume)

    def test_only_remaining_time_hits_rock(self):
        c = chain()
        apply(self.f,c,500.)
        self.assertAlmostEqual(c[8][1],0.)
        self.assertAlmostEqual(c[9][1],2.)
        self.assertAlmostEqual(c[7][2],.01)
        self.assertEqual(c[4].tolist(),[1,1,0])

    def test_full_cell_not_paid_twice(self):
        c = chain(h=0.)
        apply(self.f,c,500.)
        self.assertAlmostEqual(c[7][2],.05)
        self.assertEqual(c[10].sum(),0.)

    def test_zero_exposure(self):
        c = chain(expo=0.)
        z = c[8].copy()
        self.assertEqual(apply(self.f,c,1.e7),0.)
        np.testing.assert_array_equal(c[8],z)

    def test_fixed_stock_subdivision(self):
        a,b = chain(),chain()
        apply(self.f,a,500.)
        for dt in (2.,9.,78.,32.,9.,240.,128.,2.):
            apply(self.f,b,dt)
        for u,v in zip(a,b):
            np.testing.assert_allclose(u,v,rtol=1.e-12,atol=1.e-11)

    def test_first_passage_sweep(self):
        rng = np.random.default_rng(619)
        for _ in range(250):
            h,L,A,E,H = 10.**rng.uniform([-5,1,2,-1,-.4],[1,2.7,5,0,.4])
            a = chain(h,L,A,E)
            t = L*h/(.25*E*H)
            f = Attack(self.lib,H)
            span = t*rng.uniform(.01,1.2)
            if span-t>L/(.02*E):
                span = t+1.
            v = apply(f,a,span)
            self.assertAlmostEqual(v/A,min(h,H*.25*E*span/L),places=10)
            self.assertAlmostEqual(a[7][2],max(0.,span-t)*E*.02/L,places=10)

    def test_zero_band_and_bare_controls(self):
        for j in (0,1):
            lib = self.root/f'bar{j}.so'
            for h,rock,H in ((.55,-2.,0.),(.001,-2.,0.),(1.,.2,1.1),(1.,1.,1.1)):
                a,b = [chain(h=h,rock=rock) for _ in range(2)]
                native = kernel(lib,'coast13')
                test = Attack(lib,H)
                for dt in (26.,300.,1250.,15000.):
                    self.assertEqual(apply(native,a,dt),apply(test,b,dt))
                    for x,y in zip(a,b):
                        self.assertEqual(x.tobytes(),y.tobytes())

    def test_legacy_delay(self):
        for h in (1.e-5,1.e-3,.1,.55):
            c = chain(h=h,notch=0.)
            f = kernel(self.lib,'coast13')
            self.assertEqual(apply(f,c,799.),0.)
            self.assertEqual(c[4][1],0)
            apply(f,c,1.25)
            self.assertEqual(c[4][1],1)
            self.assertAlmostEqual(c[10][0],(h+.6)*c[3][1])

    def test_invalid_band(self):
        for H in (-1.,math.inf,math.nan):
            with self.assertRaises(ValueError):
                Attack(self.lib,H)
