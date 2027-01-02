"""Small, hand-computed controls for connectivity and observer attribution."""
import unittest
import numpy as np
from mouths import partition, contacts, FOUR, E, ocean, xy

class Tests(unittest.TestCase):
    def test_adjacency(self):
        ground=np.zeros((11,11),bool)
        land=ground.copy()
        ground[5,1]=True
        land[5,2:5]=True
        land[6,5]=True
        land[3,6]=True
        sites=np.array([[0.,-20.],[-20.,0.]])
        edge=contacts(land,ground,sites,20,FOUR)
        diag=contacts(land,ground,sites,20,E)
        self.assertEqual(edge['bank_attached_m2'],1200)
        self.assertEqual(diag['bank_attached_m2'],1600)
        self.assertEqual(diag['shared_contact_m2'],1600)
        self.assertEqual(edge['touches'][0]['components'],0)
        self.assertEqual(edge['touches'][1]['components'],1)
        self.assertEqual(diag['bank_and_mouth_m2'],1600)

    def test_empty(self):
        zero=np.zeros((20,20),bool)
        self.assertEqual(contacts(zero,zero,np.zeros((0,2)),10,E)['patches'],0)
        ids,n=partition(np.zeros((3,2)),np.zeros((0,2)))
        np.testing.assert_equal(ids,[-1,-1,-1])
        self.assertEqual(n,0)

    def test_offshore(self):
        points=np.array([[0.,0.],[500.,0.],[501.,0.],[-501.,0.]])
        out,n=partition(points,np.array([[0.,0.],[740.,0.]]))
        np.testing.assert_equal(out,[0,1,1,-1])
        self.assertEqual(n,1)
        out,n=partition(points,np.array([[0.,0.]]))
        np.testing.assert_equal(out,[0,0,-1,-1])
        self.assertEqual(n,0)

    def test_connectivity(self):
        z=np.ones((9,9))
        idx=np.arange(4);z[idx,idx]=0.
        z[5,5]=-4.
        self.assertEqual(ocean(z).sum(),4)
        np.testing.assert_equal(xy(ocean(z),40)[0],[-160,160])

if __name__=='__main__':unittest.main()
