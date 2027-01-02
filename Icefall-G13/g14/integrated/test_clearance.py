import unittest
import numpy as np
from clearance import contact,clusters,sections,G

class Clearance(unittest.TestCase):
    def walk(self,x,h,u=4.,height=.2):
        # A strip with one shared edge exactly on the trajectory.
        nodes=np.array([[a,b] for a in x for b in (-1.,0.,1.)])
        z=np.repeat(h,3)
        faces=[]
        for i in range(0,len(nodes)-3,3):
            for j in [i,i+1]:
                faces+=[[j,j+3,j+1],[j+3,j+4,j+1]]
        return contact(nodes[faces],z[faces],np.array([1.,0.]),height,u)

    def test_grade(self):
        c=self.walk([0.,.8,20.],[0.,-.8,-20.])
        alpha=G/32.
        self.assertAlmostEqual(c['range_m'],(1+np.sqrt(1+.8*alpha))/(2*alpha),12)
        self.assertAlmostEqual(c['flight_m'],.2+c['range_m'],12)

    def test_obstacle(self):
        c=self.walk([0.,.4,.5,.8,5.],[0.,-.3,.16,-1.,-1.])
        self.assertGreater(c['range_m'],.4)
        self.assertLess(c['range_m'],.5)
        d=self.walk([0.,1.],[0.,0.],height=0.)
        self.assertEqual(d['range_m'],0.)
        d=self.walk([0.,1.,4.],[0.,-1.,-4.],height=0.)
        self.assertAlmostEqual(d['range_m'],32/G,12)
        with self.assertRaises(ValueError):self.walk([0.,.02],[0.,0.])

    def test_merge(self):
        r=np.array([2,2,3,4,5,5])
        self.assertEqual(clusters([0,1,2,4],r),[[0,1,2],[4]])
        self.assertEqual(clusters([],r),[])

    def test_section(self):
        q=np.array([.05,.09])
        w,H,h,u=sections(q,q*.1,np.array([.1,1.]),np.array([20.,20.]),.5*q)
        self.assertTrue(np.all(h<H))
        np.testing.assert_allclose(w*np.sqrt(h/H)*2./3.*h*u,.5*q)

if __name__=='__main__':unittest.main()
