import unittest
import numpy as np
from breaking import Storm,Shelf,TIDE
from rays import traverse
from transect import tables,march,STEPS,SAMPLE,reference


class AlongPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lookup=tables()
        s=Storm()
        cls.par=(*cls.lookup,s.flux(),s.gamma,s.period)

    def test_flat(self):
        for depth in (.25,1.65,4.75,9.,32.):
            for sat in (True,False):
                r=Shelf(Storm(),depth+TIDE,'saturated' if sat else 'surplus',147*SAMPLE)
                for step in STEPS:
                    e,l,d=march(np.full(148,depth),step,sat,*self.par)
                    self.assertAlmostEqual(e+l+d,1.,places=12)
                    self.assertLess(abs(e-r.at(147*SAMPLE)[0]),1.e-7)

    def test_reef(self):
        for h in [np.array([0.,.8,2.,20.,40.,.4,50.]),np.linspace(0.,51.,31)]:
            for sat in (True,False):
                result=march(h,1,sat,*self.par)
                np.testing.assert_allclose(result,reference(h,sat,Storm()),rtol=0.,atol=1.e-7)

    def test_bad(self):
        for h in [[0.],[0.,-10.],[0.,float('nan')]]:
            with self.assertRaises(ValueError):march(np.array(h),1,True,*self.par)
        self.assertEqual(march(np.array([0.,50.]),1,True,*self.lookup,0.,.73,10.),(0.,0.,0.))

    def test_geometry_and_masks(self):
        xy=np.array([[0.,0.],[150.,0.],[150.,150.],[0.,150.]])
        tri=np.array([[0,1,2],[0,2,3]])
        z=31.-xy[:,0]
        links=np.array([[0,1],[3,2],[1,0]])
        nd,datum,d=traverse(links,xy,tri,z,0.)
        np.testing.assert_array_equal(nd,[20,20,-1])
        np.testing.assert_allclose(d[0,:21],np.arange(21)*SAMPLE)
        np.testing.assert_allclose(datum[:2,0],31.)
        self.assertEqual(traverse(links,xy,tri,z*.01,0.)[0][0],-2)

    def test_partial(self):
        h=np.linspace(.1,5.1,12)
        # Constant profile with a partial final cell is already tested above.
        # Here a one-cell representation uses the trapezoidal mean.
        for sat in (True,False):
            np.testing.assert_allclose(march(h,96,sat,*self.par),
                  march(np.full(len(h),2.6),96,sat,*self.par),atol=1.e-13)


if __name__=='__main__':
    unittest.main()
