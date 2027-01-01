"""Small fixtures with exact answers, independent of the long runs."""
import unittest
import itertools
import numpy as np
from minimax import spill, flux_error
from trace import partition


class Minimax(unittest.TestCase):
    def test_saddle_inland_below_sea_and_detour(self):
        # Two routes from 3 to sea. The short one crosses the higher pass.
        u = np.array([0,0,1,2,3,4])
        v = np.array([1,2,3,4,4,5])
        z = np.array([-4.,6.,-1.,-2.,2.,1.])
        sea,h = spill(6,u,v,[1,0,0,0,0,0],z,0*z,0.)
        np.testing.assert_array_equal(sea,[1,0,1,0,0,0])
        np.testing.assert_array_equal(h,[0.,6.,0.,2.,2.,2.])

    def test_flotsam_and_ice(self):
        z = np.array([-3.,-1.,-4.])
        for ice,wet,w in [(1.1199,[1,1,1],[0.,0.,0.]),(1.12,[1,0,0],[0.,.12,.12])]:
            sea,level = spill(3,np.array([0,1]),np.array([1,2]),[1,0,0],
                              z,np.array([0.,ice,0.]),0.)
            np.testing.assert_array_equal(sea,wet)
            np.testing.assert_allclose(level,w,rtol=1.e-13)

    def test_no_outlet(self):
        with self.assertRaises(ValueError):
            spill(3,np.array([0]),np.array([1]),[1,0,0],np.zeros(3),np.zeros(3),0.)

    def test_all_paths(self):
        rng = np.random.default_rng(14)
        for _ in range(40):
            n = 6
            edges = [(i,j) for i,j in itertools.combinations(range(n),2)
                     if j==i+1 or rng.random()<.4]
            u,v = np.array(edges).T
            z = rng.integers(-6,9,n).astype(float)
            z[0] = -1.
            wet,level = spill(n,u,v,np.arange(n)==0,z,0*z,0.)
            def best(i,used):
                if i==0:
                    return -1.
                return max(z[i],min((best(j,used|{j}) for j in range(n)
                        if j not in used and (min(i,j),max(i,j)) in edges),default=np.inf))
            answer = np.array([best(i,{i}) for i in range(n)])
            np.testing.assert_array_equal(level,np.maximum(answer,0.))
            np.testing.assert_array_equal(wet,answer<0.)

    def test_categories(self):
        i,j = np.arange(6), np.arange(6,12)
        z = np.zeros(12)
        h = z.copy()
        h[1] = 6.
        sea = np.zeros(12,'u1')
        sea[6] = 1
        level = h.copy()
        level[[8,3]] = [.0501,.05]
        rec = np.arange(12)
        rec[5] = 11
        np.testing.assert_array_equal(partition(np,i,j,z,h,sea,level,rec),i)

    def test_flow_residual(self):
        r = np.array([2,2,3,3])
        src = np.array([2.,3.,7.,0.])
        self.assertEqual(flux_error(r,np.array([2.,3.,12.,12.]),src),(0.,0.))
        self.assertEqual(flux_error(r,np.array([2.,3.,11.,12.]),src),(1.,0.))


if __name__=='__main__':
    unittest.main()
