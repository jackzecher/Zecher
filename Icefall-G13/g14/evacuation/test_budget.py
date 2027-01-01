from budget import solve, K
import numpy as np
import unittest
class TestBudget(unittest.TestCase):
    def check(self,b,h,cut,r=None,water=1.e10,mode='pure',w=None):
        n=len(h)
        if r is None:r=np.maximum(np.arange(n)-1,0)
        return solve(np.arange(n),np.array(r),np.array(h)>5,np.array(b,float),np.array(h,float),
            np.array(w if w is not None else b,float),np.full(n,water,dtype=float),np.ones(n),np.array(cut,float),.1,mode)
    def test_good(self):
        y,t=self.check([0,1,2],[0,10,20],[0,1,1]);self.assertEqual(sum(y),2.)
        self.assertEqual(t['pure_post'][0],0.)
        self.assertAlmostEqual(t['pure_post'][-1],2.7)
    def test_no_exits(self):
        y,t=self.check([4,5,1,4],[0,22,24,32],[0,3,2,4])
        self.assertEqual(y[3],0.)
        self.assertEqual(y[2],0.)
    def test_false_alternative(self):
        for mode in ['air','pure','hydraulic']:
            y,t=self.check([0.,20.,1.,24.],[0.,10.,29.1,30.],[0.,0.,1.,1.],mode=mode)
            self.assertEqual(sum(y),0.)
        y,t=self.check([0.,20.,1.,24.],[0.,10.,29.1,30.],[0.,0.,1.,1.],mode='original')
        self.assertAlmostEqual(t['hydraulic_pre'][0],1.8)
    def test_larger_H_downstream(self):
        y,t=self.check([0,2,13],[0,21,11],[0,0,4])
        self.assertAlmostEqual(y[-1],11.-.917*10.)
    def test_exit(self):
        y,t=self.check([-30,0],[0,10],[0,5],w=[9,10])
        self.assertEqual(sum(y),0.)
    def test_thermal(self):
        out=[self.check([0.,7.,1.],[0,10,20],[0,0,1.],mode=k)[0][-1] for k in ('air','pure','hydraulic')]
        self.assertGreater(out[1],out[0]);self.assertGreater(out[2],out[1])
    def test_load(self):
        for neighbors in ([0,0,1,1],[0,0,1,2]):
            y,t=self.check([0.,1.,2.,2.],[0,9,12,14],[0,4,1,1],neighbors,water=.10)
            self.assertAlmostEqual(y[1],1.+9*K['pure']/(1.+1.65*5.4/.1))
            self.assertEqual(t['pure_post'][1],0.)
    def test_dry(self):
        y,t=self.check([0,1,2],[0,20,40],[0,4,1],water=0)
        self.assertEqual(sum(y),0)
    def test_tie(self):
        y,t=self.check([0,2,2],[0,20,20],[0,1,2])
        self.assertEqual(y[-1],0)
    def test_cycle(self):
        with self.assertRaises(ValueError):self.check([0,1,2],[0,20,40],[0,4,1],[0,2,1])
if __name__=='__main__':unittest.main()
