import unittest
from types import SimpleNamespace as NS
import numpy as np
from leak import solve,measure

class Controls(unittest.TestCase):
    def test_leak(self):
        # Fixed lake at 6 m, free mobile head subject to a 3 m ceiling, sea.
        n=NS(p=np.array([0,1,3,4,4]),nb=np.array([1,0,2,1]),drain=np.array([2,0,1,1],'u1'),
            source=np.array([.25,0.,0.,1.]),bed=np.array([6.,3.,0.,0.]),decay=np.ones(4))
        for leak in (False,True):
            a=solve(n,np.ones(4),np.array([0.,3.,0.,0.]),leak)
            np.testing.assert_allclose(a.h,[6.,3.*leak,0.,0.],atol=1.e-8)
            np.testing.assert_allclose(a.r,[.25-3.*leak,0.,3.*leak,1.],atol=1.e-8)
    def test_balance(self):
        # Pool 1 has need 4. It must not take any of pool 2's supply.
        x=NS(order=np.arange(7),rec=np.array([2,2,3,4,5,6,6]),sea=np.arange(7)==6)
        g=NS(members=np.array([0,0,-1,1,-1,-1,-1]),sill=np.array([2,4]),
             cap=np.ones(2),main=np.array([2,3,4,5]),down=np.array([1,-1]),
             part=np.array([0,0,1,1,-1,-1,-1]))
        trial=measure(x,g,np.array([3.,-7.,.25,1.,0.,0.,0.]))
        np.testing.assert_array_equal(trial.need,[4.,0.])
        np.testing.assert_array_equal(trial.q,[0.,0.,.25,0.,1.25,1.25,1.25])
    def test_closed(self):
        net=NS(p=np.zeros(3,int),nb=np.array([],int),drain=np.array([2,1],'u1'),
            source=np.array([.125,0.]),bed=np.array([4.,0.]),decay=np.ones(2))
        for leak in (False,True):
            x=solve(net,np.zeros(0),np.zeros(2),leak)
            np.testing.assert_array_equal(x.r,net.source)

if __name__=='__main__':unittest.main()
