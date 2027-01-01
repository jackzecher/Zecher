import unittest
import numpy as np
from test_water import disk
from water import Water,divide,area,fan
from inlet import measure,pool,release


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = Water()

    @staticmethod
    def setup(m):
        m.center=0
        m.area=area(m.x,m.tri)
        m.fan=fan(m.x,m.tri,0)
        m.q=m.area.sum()/120.
        m.old=m.ray=m.x[:2,:2]
        m.old_ok=m.ray_ok=True
        m.reach_widths=np.array([.1])
        return m

    def test_flat(self):
        m = self.setup(disk())
        V = m.q*120.
        for energy in [.49,.51]:
            ref = dict(pulse=dict(input_m4=V*energy,stored=[V]),source_peak_excess_m=1.1)
            o,init = measure(self.w,m,.5,ref,1.1)
            self.assertAlmostEqual(o['depth'],1.)
            self.assertAlmostEqual(o['pool_potential'],V*.5)
            self.assertTrue(o['connected'])
            self.assertEqual(o['eligible'],energy>.5)
            self.assertTrue(o['within_archive'])
        a = release(self.w,m,.5,init,V)
        self.assertTrue(a['closed'])
        self.assertGreater(a['export_fraction'][0],.9)
        self.assertGreater(a['released_energy'],0.)
        np.testing.assert_allclose(a['balance'],0.,atol=1.e-12)

    def test_unconnected(self):
        m = disk()
        m.x[0,2] = 1.
        self.setup(m)
        V = m.area.sum()/3.
        active,sill,h,v,error = pool(self.w,m,V)
        self.assertLess(h,1.)
        np.testing.assert_allclose(sill[:,0],2.*m.area[active]/3.)
        m.q = V/120.
        ref = dict(pulse=dict(input_m4=V*4,stored=[V]),source_peak_excess_m=10.)
        info,_ = measure(self.w,m,.5,ref,3.)
        self.assertFalse(info['eligible'])
        self.assertFalse(info['enough_at_120'])

    def test_slope(self):
        m = disk()
        m.x[:,2] = 2.+m.x[:,0]
        self.setup(m)
        base = None
        for level in range(4):
            active,sill,h,v,_ = pool(self.w,m,1.)
            if not level:
                base = sill[:,0].sum()
            self.assertAlmostEqual(sill[:,0].sum()*8**level,base)
            self.assertAlmostEqual(v[:,0].sum(),1.)
            m.x,m.tri = divide(m.x,m.tri)
            self.setup(m)


if __name__ == '__main__':
    unittest.main()
