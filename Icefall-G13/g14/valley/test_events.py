import unittest
import numpy as np
from events import trace,units,volume


class Tests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(units(np.nextafter(0.,1.)),1)
        self.assertEqual(units(1.),1<<1074)
        for a in [1.,-.7,1.e-309,-1.e120]:
            self.assertEqual(volume(units(a)),a)

    def test_unrepresented_debit(self):
        p = float(2**54)
        events = np.array([[0,1,.5,p,0.,p,.5],[1,-1,.5,.5,0.,0.,.5]])
        got = trace([p,0.],[p,0.],[.5],events)
        self.assertEqual(got['unchanged_counts'],[1,0,0])
        self.assertEqual(got['exact_residual'],-.5)
        self.assertEqual(got['unexplained_units'],0)
        self.assertEqual(got['shadow_minimum_m3'],0.)

    def test_missing_prior_update(self):
        with self.assertRaisesRegex(ArithmeticError,'unobserved'):
            trace([3.,0.],[2.,.5],[],np.array([[0.,1.,.5,2.5,0.,2.,.5]]))


if __name__=='__main__':
    unittest.main()
