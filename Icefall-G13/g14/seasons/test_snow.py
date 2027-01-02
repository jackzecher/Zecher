"""Snowpack, transport, support and weather controls."""
import unittest
import numpy as np
import snow,weather,storm_sequence
from daily import column
from audit import span

def slope(z):
    z=np.array(z,float)
    p=z.ravel()
    order,r,w,m,a=snow.connectivity(p,np.flatnonzero(p>0),z.shape[1],1.)
    return p,order,r,w,m,a

class Redistribution(unittest.TestCase):
    def test_uniform(self):
        p,o,r,w,m,a=slope(np.ones((3,3)))
        x=p.copy();net=p*0
        self.assertEqual(snow.shed(o,r,w,m,p,x,p*0,p,net),(0.,0.))
        np.testing.assert_array_equal(x,p)
        self.assertTrue(np.all(np.isinf(snow.retention(a,300.))))
    def test_bowl(self):
        p,o,r,w,m,a=slope([[1.,1.,1.],[1.,3.,1.],[1.,1.,1.]])
        x=p*0; x[4]=1.
        net=p*0;hold=p*0+.2
        before=x.copy()
        moved,work=snow.shed(o,r,w,m,p,x,hold,p*0+1.,net)
        self.assertAlmostEqual(x.sum(),1.)
        self.assertAlmostEqual(moved,.8)
        self.assertAlmostEqual(work,1.6)
        self.assertAlmostEqual(work,-p@net)
        self.assertAlmostEqual(x[3]/x[0],np.sqrt(2.))
        np.testing.assert_allclose(net,x-before)
    def test_chain(self):
        z=np.full((5,5),9.)
        z[1:5,2]=[6.,4.,3.,0.]
        p,o,r,w,m,a=slope(z)
        x=p*0;x[7]=1.
        net=p*0
        moved,work=snow.shed(o,r,w,m,p,x,p*0,p*0+1.,net)
        self.assertEqual((moved,work),(3.,6.))
        self.assertEqual(x[22],1.)
        self.assertEqual(net[22],1.)
    def test_profile(self):
        angles=np.array([24.,30.,45.,60.,75.,89.])
        hold=snow.retention(angles,300.)
        self.assertEqual(hold[-1],.05)
        self.assertTrue(np.isinf(hold[0]))
        self.assertTrue(np.all(np.diff(hold)<=0))
        np.testing.assert_allclose(hold[1:4]*np.cos(np.deg2rad(angles[1:4])),.3*np.array([3.08,1.11,.45]))
    def test_weather(self):
        x=weather.weather(5)
        np.testing.assert_array_equal(storm_sequence.persist(x,0.,20270101),x)
        y=storm_sequence.persist(x,.25,20270101)
        np.testing.assert_array_equal(x[:,2]>0.,y[:,2]>0.)
        np.testing.assert_array_equal(x[:,[0,1,3]],y[:,[0,1,3]])
        self.assertTrue((x[:,2]!=y[:,2]).any())
    def test_flat_daily(self):
        z=np.full((3,3),200.)
        p,o,r,w,m,a=slope(z)
        ice=np.full(9,2.)
        met=weather.weather(5)[:200]
        amp=(weather.HI-weather.LO)[met[:,0].astype(int)-1]/2
        source=np.full((len(weather.WEIGHTS),9),3.)
        l,h=snow.evolve(o,r,w,m,p,p-ice/.9,ice,source,met,amp,p*0,p*0,0,False,np.array([4]))
        x=y=0.;b=2.
        for i,(_,_,depth,T) in enumerate(met):
            x,b,*_=column(depth*3.,T-.0062*200.,amp[i],1.,x,b,0.,0.,0.,0.)
            np.testing.assert_allclose(h[i,0,:2],[x,b],atol=1.e-12)
            np.testing.assert_allclose(l[i,[6,8]],np.array([x,b])*9.,atol=1.e-12)
    def test_affine(self):
        nodes=np.array([[0,0],[3,0],[0,3],[3,3]],float)
        tri=np.array([[0,1,2],[3,1,2]])
        x=np.array([4.,3.,1.,0.])
        g=snow.raster(nodes,tri,x,4)
        y,x=np.indices(g.shape)
        np.testing.assert_allclose(g,4.-x/3.-y,atol=1.e-10)
    def test_runoff_lengths(self):
        self.assertEqual(span([False,False]),0)
        self.assertEqual(span([True,True,False,True,True,True]),3)

if __name__=='__main__':unittest.main()
