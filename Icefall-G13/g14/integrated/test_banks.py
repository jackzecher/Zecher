"""Constructed paths and marker controls for the observer."""
import unittest
import numpy as np
from types import SimpleNamespace as NS
from scipy.spatial import cKDTree
from banks import bank,units,compare,path,OFFSETS

class Banks(unittest.TestCase):
    def test_topology(self):
        b=NS(l_rec=np.array([0,0,1,1,2,0]),l_len=np.arange(6.),
             l_ocean=np.array([1,0,0,0,0,0]))
        ids,d=path(b,np.array([1.,.8,.4,.4,.2,.2]))
        np.testing.assert_array_equal(ids,[1,2,4])
        np.testing.assert_array_equal(d,[0.,2.,6.])
    def test_gaps(self):
        x=units(np.array([5,5,6,7,8,9]),np.array([0,0,-1,0,1,1]))
        self.assertEqual(x,dict(any=[0,1],adjacent=[1]))
    def test_filters(self):
        n=len(OFFSETS)
        b=NS(f_sed=np.zeros(n),f_bed=np.full(n,10.))
        b.f_sed[2]=.05
        b.f_bed[3]=9.999
        ok=np.ones(n,bool)
        ok[4]=False
        marker=np.full(n,7)
        marker[5]=-1
        xy=np.stack([OFFSETS,np.zeros(n)],axis=1)
        row=bank(cKDTree(xy),b,np.zeros(2),np.array([1.,0.]),0.,ok,marker)
        np.testing.assert_array_equal(row['code'][:6],[7,7,-2,-3,-4,-1])
        self.assertEqual(row['adjacent'],[7])
    def test_control(self):
        rows=[dict(left=dict(any=[0,1]),right=dict(any=[0,1]),length_m=0.,node=1),
            dict(left=dict(any=[]),right=dict(any=[0]),length_m=1000.,node=2),
            dict(left=dict(any=[3]),right=dict(any=[1,2]),length_m=1250.,node=3)]
        r=compare(rows,'any')
        self.assertEqual((r['both'],r['alternatives']),(2,3))
        np.testing.assert_array_equal(r['direct'],[.5,.5])
        np.testing.assert_array_equal(r['shifted'],[.5,0.])
        self.assertIsNone(compare([],'any')['shifted'])

if __name__=='__main__':unittest.main()
