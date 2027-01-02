from pathlib import Path
import numpy as np, unittest
from build import edit,stage
import math
from types import SimpleNamespace as NS

def power(q,a):
    # conditional continuous tail
    return (250.**(-a)+q*(12000.**(-a)-250.**(-a)))**(-1/a)

class Evidence(unittest.TestCase):
    def setUp(self):
        self.raw=(stage.BASE/'engine/world.py').read_text()
        self.trial=edit(self.raw)
    def test_limits(self):
        for a in [.88,1.88]:
            x=power(np.linspace(0,1,1001),a)
            self.assertAlmostEqual(x[0],250.)
            self.assertAlmostEqual(x[-1],12000.)
            self.assertTrue((np.diff(x)>0.).all())
            np.testing.assert_allclose((x**(-a)-12000.**(-a))/(250.**(-a)-12000.**(-a)),np.linspace(1,0,len(x)),atol=1e-12)
    def test_samples(self):
        q=np.arange(.5,10000)/10000.
        self.assertTrue((power(q,1.88)<power(q,.88)).all())
        for a in [1.88,.88]:
            prob=(5000.**(-a)-12000.**(-a))/(250.**(-a)-12000.**(-a))
            self.assertLess(abs((power(q,a)>5000.).mean()-prob),1.e-4)
    def test_only_exponent(self):
        src=lambda t:[s.strip() for s in t.splitlines() if not s.strip().startswith('#')]
        self.assertEqual(src(self.raw.replace('l1=1.88,250.','l1=2.88,250.')),src(self.trial))
        with self.assertRaises(RuntimeError):edit(self.trial)
        with self.assertRaises(RuntimeError):edit(self.raw*2)

if __name__=='__main__':unittest.main()
