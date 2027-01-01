import unittest
from path import step,emergence,SECOND
import numpy as np
class Pressure(unittest.TestCase):
    def setUp(self):
        self.r=np.array([2,2,3,3,4]);self.order=np.arange(5)
        self.dry=np.zeros(5,bool);self.t=np.zeros(5,'i4')
        self.z=np.zeros(5);self.one=np.ones(5)
        self.src=np.array([400.,200.,0.,0.,50.])
    def call(self,w,v,src):
        return step(self.order,self.r,self.dry,w,v,self.one,self.one,self.z,src,self.t)[0]
    def test_origin(self):
        q=self.call(self.z.copy(),self.z,self.src)
        np.testing.assert_array_equal(self.t,[3,3,3,3,4])
        np.testing.assert_array_equal(q,[400.,200.,600.,600.,50.])
    def test_avulsion(self):
        self.r[1]=4
        q=self.call(self.z.copy(),self.z,self.src)
        self.assertEqual(q[4],250.)
        np.testing.assert_array_equal(self.t,[3,4,3,3,4])
    def test_capacity(self):
        w=self.z.copy();v=self.z.copy();v[2]=500.
        q=self.call(w,v,self.src)
        self.assertTrue(99.<q[2]<100.)
        self.assertAlmostEqual(q[3]+q[4]+w.sum(),self.src.sum())
        remain=w.sum();q=self.call(w,self.z,self.z)
        self.assertAlmostEqual(q[3]+w.sum(),remain)
        self.assertEqual(w.sum(),0.)
    def test_hidden(self):
        q=np.array([.01,.01,.02,.02,0.])*SECOND
        sea=self.order>=3; ice=self.order<2
        def flag():return emergence(self.r,q,ice,sea,np.arange(0),np.zeros(0))
        np.testing.assert_array_equal(flag(),[0,0,1,0,0])
        ice[0]=False
        np.testing.assert_array_equal(flag(),[1,0,0,0,0])
        np.testing.assert_array_equal(emergence(self.r,q,ice,sea,np.array([0]),np.array([.008*SECOND])),self.dry)
    def test_dry(self):
        w=self.z.copy()
        q=self.call(w,self.one,self.z)
        self.assertEqual(q.sum()+w.sum(),0.)
if __name__=='__main__':unittest.main()
