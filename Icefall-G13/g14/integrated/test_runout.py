import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from runout import Relax

solver=Relax(Path(sys.argv.pop(1)))

def fixture(wet=False):
    xy=np.array([[0.,0.],[1.,0.],[0.,1.],[2.,2.]])
    faces=np.array([[0,1,2],[1,3,2]],np.int32)
    return NS(xy=xy,tri=faces,z=np.array([4.,0.,0.,0.]),stock=np.ones(4),
       deficit=np.zeros(4),wet=np.array([False,False,False,wet]))

def prism():
    cells=np.zeros((1,10))
    cells[0,5]=.5
    return cells

class Runout(unittest.TestCase):
    def test_support(self):
        m=fixture()
        a,d=solver.settle(m,1,prism(),ratio=0.)
        self.assertAlmostEqual(a['net_cut'],1./6.,11)
        self.assertAlmostEqual(a['net_deposition'],1./6.,11)
        self.assertEqual(a['receipt'],0.)
        self.assertAlmostEqual(a['max_rise'],.25,11)
        self.assertAlmostEqual(a['work'],(4.-.5-.125)/6.,10)
        self.assertGreater(a['work'],a['friction'])
        self.assertTrue(np.isfinite(d['rows']).all())

    def test_stop(self):
        m=fixture()
        a,d=solver.settle(m,1,prism(),mode=0)
        self.assertEqual(a['work'],0.)
        self.assertFalse(len(d['rows']))
        m.z[:]=0.
        self.assertEqual(solver.settle(m,1,prism())[0]['net_cut'],0.)
        a,d=solver.settle(m,1,prism()[:0])
        self.assertFalse(len(d['rows']))
        m.stock[:]=0.
        with self.assertRaises(ArithmeticError):solver.settle(m,1,prism())

    def test_pending(self):
        m=fixture(True)
        a,d=solver.settle(m,1,prism())
        self.assertAlmostEqual(a['pinned'],1./3.,11)
        self.assertAlmostEqual(a['receipt'],1./6.,11)
        self.assertAlmostEqual(a['work'],3.5/6.,11)
        self.assertAlmostEqual(d['receipts'][:,4].sum(),1./6.,11)
        m.wet[:]=True
        a,d=solver.settle(m,1,prism())
        self.assertEqual(a['pinned'],.5)
        self.assertEqual(a['net_cut'],0.)

    def test_mobility(self):
        m=fixture()
        m.z[0]=.45
        self.assertEqual(solver.settle(m,1,prism(),ratio=0.)[0]['net_cut'],0.)
        self.assertGreater(solver.settle(m,1,prism())[0]['net_cut'],0.)
        m.deficit[:]=1.
        self.assertEqual(solver.settle(m,1,prism())[0]['net_cut'],0.)

if __name__=='__main__':unittest.main()
