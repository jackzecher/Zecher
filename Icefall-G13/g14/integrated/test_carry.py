"""Independent sanity checks on accounting and event definitions."""
import unittest
import numpy as np
from carry import annual,mixed,residual,equal_since

class Tests(unittest.TestCase):
    def test_crossover(self):
        self.assertIsNone(equal_since([True,False],1))
        self.assertEqual(equal_since([True,True,False,True,True],1096),1099)
        self.assertEqual(equal_since([True,True],1096),1096)

    def test_dates(self):
        q=np.tile([0.,.008,.03,.3],(365,1))
        q[299,2]=0.
        np.testing.assert_array_equal(annual(q,[True,True,True,True]),
             [[0,0,0,0],[365,365,0,0],[364,364,364,0],[365,365,365,365]])
        np.testing.assert_array_equal(mixed(q),[False,False,True,False])
        with self.assertRaises(ValueError):annual(q[1:],[True]*4)

    def test_volume(self):
        z=np.array([0.,0.])
        one=z+1.
        self.assertEqual(residual(z,one,one*4,one,one*2),0.)
        with self.assertRaises(ArithmeticError):residual(z,one,one*4,one,one*2+np.array([.1,-.1]))

if __name__=='__main__':unittest.main()
