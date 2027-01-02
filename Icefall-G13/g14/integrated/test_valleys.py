import unittest
import numpy as np
from valleys import NS,arcs,ring,downstream,drainage,rainfall

class Tests(unittest.TestCase):
    def test_fan(self):
        tri=np.array([[1,2,0],[2,0,3],[0,3,4],[1,4,0],[1,2,5]])
        b=NS(f_bed=np.array([5.,1.,8.,3.,6.,0.]),l_ocean=np.zeros(6),
             xy=np.array([[0.,0.],[1.,1.],[0.,1.],[-1.,-1.],[1.,0.],[1.,2.]]))
        r=ring(0,tri)
        self.assertEqual(arcs(b,0,r),('saddle',[1,3]))
        self.assertIsNone(ring(0,tri[1:]))
        b.f_bed[4]=1.
        self.assertEqual(arcs(b,0,r)[0],'low_arcs_1')
        b.f_bed[1]=5.
        self.assertEqual(arcs(b,0,r)[0],'tie')
        b.f_bed=np.array([5.,1.,8.,3.,6.,2.])
        b.xy[5]=[.2,.25]
        self.assertEqual(arcs(b,0,np.array([1,5,2,3,4])),('saddle',[5,3]))
    def test_meeting(self):
        b=NS(f_bed=np.array([200.,190.,180.,130.,140.,120.,0.]),
             xy=np.zeros((7,2)),l_rec=np.array([1,3,4,5,5,6,6]),l_ocean=np.arange(7)==6)
        owners=np.full(7,5)
        wet=~b.l_ocean
        q=np.array([0.,0.,0.,.008,.008,.3,.3])
        observe=lambda:downstream(0,[1,2],b,wet,q,owners)
        a=observe()
        self.assertEqual(a['meet'],5)
        self.assertEqual(a['both'],['8_25','8_50'])
        wet[1]=False
        self.assertEqual(observe()['both'],[])
        wet[1]=True
        b.f_bed[2]=139.
        self.assertEqual(observe()['arms'][1]['reason'],'bed rise')
        b.f_bed[2]=180.
        b.l_rec[2]=3
        self.assertEqual(observe()['both'],[])
    def test_coast(self):
        b=NS(l_rec=np.array([1,2,2,4,5,5]),l_ord=np.array([2,1,0,5,4,3]),
             area=np.array([10000.,90000.,5.,4000.,6000.,10.]),l_ocean=np.array([0,0,1,0,0,1]))
        owner,s=drainage(b,b.l_ocean==0,np.zeros(6))
        np.testing.assert_array_equal(owner,[1,1,2,4,4,5])
        self.assertEqual(s['marine_exits']['0.01']['n'],2)
        self.assertEqual(s['marine_exits']['0.1']['n'],1)
        self.assertEqual(s['land_m2'],110000.)
    def test_rain(self):
        y,x=np.mgrid[:3,:3]
        z=3.+x+2*y
        np.testing.assert_allclose(rainfall(z,np.array([[240.,360.],[120.,600.],[1200.,0.]])),[5.5,7.,5.])

if __name__=='__main__':unittest.main()
