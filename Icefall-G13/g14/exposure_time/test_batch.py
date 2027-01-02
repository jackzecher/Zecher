"""Numerical checks on arbitrary moving arrays and static path thresholds."""
import unittest
import numpy as np
from scipy import ndimage as ndi

import batch
from forcing import integrate,sea
from frozen import barrier


class Arrays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=batch.compiled()
        cls.lib=cls.c.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None,None,None)

    def test_moving(self):
        rng=np.random.default_rng(24556)
        tests=[(-2725000,-2700000),(-5807438,-5745738),(-2721999,-2674224),
               (-1690140,-1656330),(-906100,-820000),(-735950,-692310),(-529980,-520030),
               (-427201,-424588),(-145970,-120707),(-138750,0)]
        for a,b in tests:
            x=rng.uniform(-150,30,(5,8))
            y=x+rng.uniform(-40,40,x.shape)
            # Co-moving profiles at the endpoint elevations and tangent controls.
            x[0,0],y[0,0]=sea(a),sea(b)
            out=batch.totals(self.lib,a,b,x,y)
            for i in np.ndindex(x.shape):
                e=integrate(a,b,x[i],y[i])
                self.assertLess(abs(e.years-out.years[i]),1e-4)
                self.assertLess(abs(e.head_m_years-out.head_m_years[i]),1e-6)
            self.assertTrue(np.all((out.years>=0)&(out.years<=b-a+1e-6)))
            self.assertTrue(np.all(out.head_m_years>=0))
            self.assertLess(out.unresolved_years.max(),.001)

    def test_cut_and_rejoin(self):
        for a,b in [(-11000000,-10975000),(-2710000,-2666000),(-945000,-899700),
                    (-532500,-524000),(-213820,-115300),(-75025,0)]:
            x=np.linspace(-146,23,200)
            y=np.linspace(11,-122,200)
            full=batch.totals(self.lib,a,b,x,y)
            c=a+(b-a)*.3
            mid=.7*x+.3*y
            split=batch.totals(self.lib,a,c,x,mid)
            end=batch.totals(self.lib,c,b,mid,y)
            np.testing.assert_allclose(split.years+end.years,full.years,rtol=0,atol=1e-4)
            np.testing.assert_allclose(split.head_m_years+end.head_m_years,full.head_m_years,
                                       rtol=0,atol=1e-6)

    def test_strict(self):
        e=batch.totals(self.lib,-7000,0,[0,-1,1],0.)
        np.testing.assert_array_equal(e.years,[0,7000,0])
        np.testing.assert_array_equal(e.head_m_years,[0,3500,0])
        e=batch.totals(self.lib,-130000,-119500,[4.9999999,5.,5.0000001])
        self.assertGreater(e.years[0],0.)
        self.assertTrue((e.years[1:]==0).all())

    def test_scalar_and_rejected(self):
        self.assertEqual(batch.totals(self.lib,-7000,0,1).years,0.)
        with self.assertRaises(ValueError):
            batch.totals(self.lib,-7000,0,np.nan)
        with self.assertRaises(ValueError):
            batch.totals(self.lib,-7000,0,0,tol=0.)

    def test_minimax(self):
        # Distinct source geometry and both direct and indirect routes.
        rng=np.random.default_rng(91931)
        for _ in range(20):
            z=rng.uniform(-30.,30.,(7,7))
            src=np.zeros_like(z,dtype=bool)
            src[0,0]=src[-1,-1]=True
            z[src]=-50.
            edges=[[] for _ in range(z.size)]
            for i in range(z.size):
                if i%7<6:
                    edges[i].append(i+1)
                    edges[i+1].append(i)
                if i<42:
                    edges[i].append(i+7)
                    edges[i+7].append(i)
            p=np.r_[0,np.cumsum(list(map(len,edges)))]
            flat=np.array([j for adj in edges for j in adj])
            mark=barrier(z.ravel(),src.ravel(),p,flat).reshape(z.shape)
            for threshold in z[~src]:
                np.testing.assert_array_equal(mark<threshold,
                                              ndi.binary_propagation(src,mask=z<threshold))


if __name__=='__main__':
    unittest.main()
