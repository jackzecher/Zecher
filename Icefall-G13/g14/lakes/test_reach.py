import unittest
import numpy as np
from types import SimpleNamespace
from reach import paths,change,stats

class Reach(unittest.TestCase):
    def test_next_lake(self):
        # Two sources sharing an exit, a third entering one waterbody,
        # and a fourth passing straight to sea.
        g=SimpleNamespace(order=np.arange(7),rec=np.array([2,2,3,4,5,6,6]),
            members=np.array([-1,-1,-1,2,-1,-1,-1]),
            sea=np.array([False]*6+[True]),gauges=np.arange(6))
        a=SimpleNamespace(spill=np.array([0,0,4,1,6]),down=np.array([2,2,-1,2,-1]))
        times=np.ones((365,5))*np.arange(1,6)
        result=change(a,g,paths(a,g),times)
        np.testing.assert_array_equal(result[0],[3.,4.,7.,0.,3.,3.])
        a.down[0]=-1
        self.assertRaises(ArithmeticError,paths,a,g)

    def test_uncertainty(self):
        z=np.array([[0.,.008,.03],[.03,.03,0.]])
        info=stats(z,np.array([[1.e-15,1.e-15,0.],[0.,0.,0.]]))
        self.assertEqual(info['possible_zero'],2)
        self.assertEqual(info['certain_zero'],1)
        self.assertEqual(info['0.008']['uncertain'],1)
        self.assertEqual(info['0.03']['uncertain'],0)
        self.assertEqual(info['0.03']['days'],3)

if __name__=='__main__':unittest.main()
