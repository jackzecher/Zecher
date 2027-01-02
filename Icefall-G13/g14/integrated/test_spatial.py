import unittest
from types import SimpleNamespace as NS
import numpy as np
from scipy.sparse import csr_matrix
from spatial import away,enclosed,winding

class Spatial(unittest.TestCase):
    def test_radius(self):
        xy=np.array([[0.,0.],[3.,0.],[6.,0.],[3.,1.],[9.,0.],[3.,1.01],[-1.,0.]])
        edge=np.array([[[0.,0.],[6.,0.]],[[4.,-4.],[4.,-1.]]])
        out,lo=away(xy,edge,1.)
        np.testing.assert_array_equal(out,[False,False,False,False,True,True,False])
        p,q=away(xy,edge[::-1,::-1],1.)
        np.testing.assert_array_equal(p,out)
        np.testing.assert_allclose(lo,q)

    def test_ring(self):
        # Wheel with four outer vertices, a center and a
        # complete four-node wet ring around node zero.
        r=[0,0,0,0,1,2,3,4,1,2,3,4]
        c=[1,2,3,4,5,6,7,8,2,3,4,1]
        g=csr_matrix((np.ones(len(r)),(r,c)),shape=(9,9))
        g=g+g.T
        b=NS(nb=g.indices,p=g.indptr,area=np.ones(9),rim=np.arange(9)>4,l_H=np.zeros(9))
        members=np.array([-1,0,0,0,0,-1,-1,-1,-1])
        h=np.zeros(9)
        wet=members>=0
        def count():return enclosed(b,wet,members,h,np.array([1.]))['enclaves']
        self.assertEqual(count(),0)
        h[0]=1.1
        self.assertEqual(count(),1)
        wet[1]=False
        self.assertEqual(count(),0)

    def test_chord(self):
        b=NS(xy=np.array([[0,0],[200,0],[200,200],[400,200]]),l_rec=np.array([1,2,3,3]),
             l_len=np.array([200.,200.,200.,0.]),f_bed=np.array([3.,2.,1.,0.]),f_sed=np.array([1.,.02,.02,1.]))
        use=np.arange(4)<3
        s=winding(b,use,np.ones(4))
        self.assertEqual(s[150]['thin']['n'],1)
        self.assertAlmostEqual(s[300]['all']['ratio']['median'],600./np.hypot(200.,400.))
        self.assertAlmostEqual(s['marsh_km'],.6)
        use[1]=False
        s=winding(b,use,np.ones(4))
        self.assertEqual(s[300]['all']['n'],0)
        self.assertEqual(s[150]['all']['n'],2)

if __name__=='__main__':unittest.main()
