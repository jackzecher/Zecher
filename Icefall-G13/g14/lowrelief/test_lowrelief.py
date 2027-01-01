"""Observer tests, with no simulation input."""
import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as c
import island_match as im
import islands
import limits
import survey as s


class Checks(unittest.TestCase):
    def test_boundaries(self):
        a = np.arange(7)
        np.testing.assert_array_equal(np.searchsorted(s.BREAKS,(0,2,4,6,8,12,20),side='right'), a)
        z = np.array([np.linspace(1,4,40)*30]*40)
        want=np.rad2deg(np.arctan(90/(39*60)))
        np.testing.assert_allclose(s.angles(z,60),want)
        g = np.eye(100,dtype=bool)
        x = s.extent(np.zeros(g.shape,int),g)
        self.assertEqual(x['largest'],100)
        g[:]=True
        x=s.extent(np.zeros(g.shape,int),g)
        self.assertEqual(x['wide'],92*92)

    def test_parent(self):
        # Membership by max axis includes the outer and inner rings.
        z=np.ones((61,61))*20.
        z[30,30+7]=300
        z[30,30+8]=300
        z[30-24,30+24]=0
        z[30+25,30]=0
        h,w,k=s.parent(z,60)
        self.assertEqual(k[30,30],111)
        self.assertEqual(h[30,30],1/(49**2-15**2))
        self.assertEqual(w[30,30],h[30,30])

    def test_plane(self):
        # Independently fit via an explicit least squares solve.
        y,x=np.mgrid[-2:3,-2:3]
        a=np.stack((x.ravel(),y.ravel(),np.ones(25)),axis=1)
        z=55.-12*x+8*y+np.sin(x-y)
        b=np.linalg.lstsq(a,z.ravel(),rcond=None)[0]
        residual=np.sqrt(np.mean((a@b-z.ravel())**2))
        self.assertAlmostEqual(residual,s.plane(z)[2,2],places=9)
        self.assertAlmostEqual(residual,s.plane(np.rot90(z))[2,2],places=9)
        z[2,2]+=25
        self.assertFalse(s.plateau(z)[2,2])

    def test_envelope(self):
        rng=np.random.default_rng(481)
        z=rng.uniform(5,30,(100,100))
        a=s.angles(z,60)
        zero, same=limits.envelope(z,60,0)
        np.testing.assert_allclose(a,zero)
        np.testing.assert_allclose(a,same)
        lo,hi=limits.envelope(z,60,2)
        for i in range(3):
            b=s.angles(z+rng.uniform(-1,1,z.shape),60)
            self.assertTrue(((lo<=b)&(b<=hi))[1:-1,1:-1].all())

    def test_overlap(self):
        d={n:{k:c.Sector(v) for k,v in zip('abc',l) if v}
           for n,l in [('x',(20,80,0)),('y',(80,20,0)),('z',(10,5,5))]}
        _, kept, w=c.overlap(d,1)
        self.assertEqual(kept,['a','b'])
        np.testing.assert_allclose(w,[.2,.2])
        self.assertEqual(c.overlap(d,11)[1],[])
        d['missing']={}
        self.assertEqual(c.overlap(d,1)[1],[])

    def test_wide_is_strict(self):
        ok=np.ones((9,9),bool)
        row=s.extent(np.zeros(ok.shape,int),ok)
        self.assertEqual(row['wide'],1)
        ok[0,4]=False
        self.assertEqual(s.extent(np.zeros(ok.shape,int),ok)['wide'],0)

    def test_cancellation(self):
        # Same pooled slope distribution, disjoint slopes within both parent settings.
        low=dict(n=[1,0,0,0,0,0,0],blocks='1')
        high=dict(n=[0,0,0,0,0,0,1],blocks='2')
        fields=dict(ref=dict(native={'000':low,'001':high}),
                    model=dict(native={'000':high,'001':low}))
        _,estimate=c.match(123,fields,'ref','native','parent',1)
        self.assertEqual(estimate['tv'],0)
        self.assertEqual(estimate['mean_tv'],1)
        self.assertEqual(estimate['blocks'],2)
        _,empty=c.match(123,fields,'ref','native','parent',2)
        self.assertNotIn('tv',empty)
        self.assertEqual(empty['cells'],0)

    def test_island_pack(self):
        # Full-support synthetic island summaries must reproduce the 384-grid code.
        y,x=np.indices((384,384))
        z=50+5*(x%17)+20*(y>200)
        v=np.ones_like(z,bool)
        a=s.angles(z.astype(float),60)
        r=islands.stats(z.astype(float),v,v,a)['native']
        for k,e in s.strata(z.astype(float),'native').items():
            self.assertEqual(r[k]['n'],e['n'])
            self.assertEqual(im.unpack(r[k]['blocks'],16),e['blocks'])
            for b,t in e['plane'].items():
                self.assertEqual(r[k]['plane'][b][:2],t[:2])
                self.assertEqual(im.unpack(r[k]['plane'][b][2],16),t[2])
        with self.assertRaises(ValueError):
            im.unpack(r[k]['blocks'],3)


if __name__=='__main__':
    unittest.main()
