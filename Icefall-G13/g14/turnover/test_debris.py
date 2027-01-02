"""T12 checks against hand integration on columns with a single open face."""
import os,tempfile,unittest
from pathlib import Path
import numpy as np
import bar,debris
from test_bar import chain,apply


def cliffs(dx=100.,area=12000.,energy=1.):
    c = chain(h=4.,rock=4.,dx=dx,area=area,expo=energy,notch=0.)
    c[6][1] = .1
    return c


class Retention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'DEBRIS_BUILD' in os.environ:
            cls.folder = Path(os.environ['DEBRIS_BUILD'])
        else:
            cls.temp = tempfile.TemporaryDirectory()
            cls.folder = Path(cls.temp.name)/'debris'
            debris.build(cls.folder)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls,'temp'):
            cls.temp.cleanup()

    def kernel(self,f=1.,draw=0):
        return debris.Attack(self.folder/f'bar{draw}.so',f,1.)

    def test_analytic(self):
        # One millennium to collapse, 1,600 further years to remove 4 m
        # at 2.5 mm/year. 10 m cliff behind retreats at 20 mm/year.
        for draw in range(2):
            for dt in (0.,999.,1000.,1001.,1500.,2599.,2600.,3100.):
                c = cliffs()
                f = self.kernel(draw=draw)
                amount = apply(f,c,dt)
                depth = min(4.,max(0.,.0025*(dt-1000.)))
                self.assertAlmostEqual(amount,depth*12000.)
                self.assertAlmostEqual(c[8][1],4.-depth)
                self.assertAlmostEqual(c[9][1],0. if dt<1000. else 4.6-depth)
                self.assertAlmostEqual(c[7][2],max(0.,dt-2600.)*.0002)
                self.assertAlmostEqual(c[10][0],amount)
                self.assertEqual(c[4][1],int(dt>=2600.))
                self.assertEqual(f.rows[0][10],float(dt>=1000.))

    def test_half(self):
        c = cliffs()
        amount = apply(self.kernel(.5),c,1400.)
        # 2.3 m escapes at collapse, 1 m is then taken from the pile.
        self.assertAlmostEqual(amount,3.3*12000.)
        self.assertAlmostEqual(c[9][1],1.3)
        self.assertAlmostEqual(c[8][1],.7)
        self.assertEqual(c[7][2],0.)

    def test_multiturn(self):
        for f in (.5,1.):
            c,d = cliffs(),cliffs()
            apply(self.kernel(f),c,3100.)
            for dt in (500.,700.,300.,1400.,200.):
                apply(self.kernel(f),d,dt)
            for i in range(4,12):
                np.testing.assert_allclose(c[i],d[i],rtol=1.e-12,atol=1.e-8)

    def test_rescaling(self):
        for dx,area in ((50.,899.),(200.,1.8e5),(100.,600.)):
            c = cliffs(dx,area)
            amount = apply(self.kernel(),c,dx*18.)
            self.assertAlmostEqual(amount,area*2.)
            self.assertAlmostEqual(c[8][1],2.)

    def test_zero_energy(self):
        c = cliffs(energy=0.)
        self.assertEqual(apply(self.kernel(),c,5000.),0.)
        self.assertEqual(c[8][1],4.)
        self.assertEqual(c[7][1],0.)

    def test_old_sediment(self):
        c = cliffs()
        c[9][1] = 1.
        c[7][1] = 1.
        amount = apply(self.kernel(),c,400.)
        self.assertAlmostEqual(amount,12000.)
        self.assertAlmostEqual(c[8][1]-c[9][1],-.6)
        self.assertAlmostEqual(c[9][1],3.6)

    def test_disabled(self):
        for draw in range(2):
            f = self.kernel(0.,draw)
            g = bar.Attack(self.folder/f'bar{draw}.so',1.)
            for prepare in (chain,cliffs):
                for dt in (2.,500.,1450.,8500.):
                    c,d = prepare(),prepare()
                    self.assertEqual(apply(f,c,dt),apply(g,d,dt))
                    for a,b in zip(c,d):
                        np.testing.assert_array_equal(a,b)
                    np.testing.assert_array_equal(f.rows[-1][:10],g.rows[-1])

    def test_bad_fraction(self):
        for p in (-.1,1.1,np.nan):
            with self.assertRaises(ValueError):
                self.kernel(p)
