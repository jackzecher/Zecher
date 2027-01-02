import unittest
import numpy as np
from tributaries import branches,indicators,ordered_chains,disk,verify,target_matrix,rooted

class Tributaries(unittest.TestCase):
    def test_tree(self):
        # 0,1 -> 2. 3,4 -> 5. Both join 6. Incoming 7 does not change order 3.
        r=np.array([2,2,6,5,5,6,8,8,9,9])
        net=np.arange(10)
        sea=net==9
        self.assertTrue(np.all(rooted(r,net[::-1],sea)[:9]==8))
        v,f=branches(r,net,~sea,np.ones(10))
        self.assertEqual((v['reaches'],v['ends'],v['junctions']),(9,1,4))
        self.assertEqual([v['by_order'][j]['edges'] for j in (1,2,3)],[5,2,2])
        self.assertEqual(np.where(f)[0].tolist(),[2,5,6,8])
        use=~sea
        use[2]=False
        s,f=branches(r,net,use,np.ones(10))
        self.assertEqual((s['ends'],s['sources'],s['junctions']),(3,5,2))
        self.assertNotIn(3,s['by_order'])
        with self.assertRaises(ValueError):rooted(r,np.r_[net[:-1],8],sea)
        r[5]=5
        with self.assertRaises(ValueError):rooted(r,net[::-1],sea)

    def test_days(self):
        a=np.array([[0.,.008,.03,.3]]*365)
        a[60,2]=.0299999
        self.assertEqual(list(indicators(a,.03)),[0,0,364,365])
        self.assertEqual(list(indicators(a,0)),[0,365,365,365])
        with self.assertRaises(ValueError):indicators(a[1:],.008)

    def test_chain(self):
        r=np.array([1,3,1,-1])
        releases=np.array([[0.,4.,0.,0.],[0.,0.,3.,0.],[0.,7.,5.,0.]])
        active=np.ones(4,bool)
        s=ordered_chains(r,active,releases)
        self.assertEqual(s['potential'],[0,1,3])
        self.assertEqual(s['same_day'],[2,1,3])
        self.assertEqual(s['first_day_index'],2)
        v=(target_matrix(r[:3],4)@releases[:,:3].T).T
        self.assertTrue(np.all(v[:,1]==releases[:,2]))
        verify(v.sum(1)-releases.sum(1))
        v[0,1]+=.1
        with self.assertRaises(ArithmeticError):verify(v.sum(1)-releases.sum(1))
        self.assertFalse(ordered_chains(r,active,np.zeros_like(releases))['same_day'])
        r[3]=1
        with self.assertRaises(ValueError):ordered_chains(r,active,releases)

    def test_disk(self):
        xy=np.array([[[-200.,-200.],[200.,-200.],[0.,200.]]])
        z=.3*xy[:,:,0]-.4*xy[:,:,1]
        m=disk.relief(xy,z,60.)
        np.testing.assert_allclose(m,[[-30.,-36.,48.]],atol=1.e-10,rtol=0.)

if __name__=='__main__':unittest.main()
