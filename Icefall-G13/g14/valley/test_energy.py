import unittest
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from terrain import DEFAULT, Terrain
from energy import Energy

C = np.sqrt(8.*9.80665/27.)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solver = Energy(DEFAULT)

    def test_prisms(self):
        for h in [0.,.2,.8,1.]:
            x = [-1.,0.,1.]
            self.assertAlmostEqual(self.solver.strips(x,[0.,0.,0.],h),2.*C*h**1.5)
            self.assertAlmostEqual(self.solver.strips(x,[1.,0.,1.],h),.8*C*h**2.5)

    def test_transverse_integral(self):
        rng = np.random.default_rng(17)
        x = np.linspace(-2.,2.,11)
        for h in [.1,.3,.8,1.5]:
            z = rng.uniform(0.,1.,len(x))
            q = self.solver.strips(x,z,h)
            test = lambda y:C*max(0.,h-np.interp(y,x,z))**1.5
            ref = quad(test,-2.,2.,points=x[1:-1],epsabs=1.e-10,epsrel=1.e-11,limit=250)[0]
            self.assertAlmostEqual(q,ref,places=9)

    def test_pocket_and_inverse(self):
        x = np.array([[0,0],[5,0],[5,1],[0,1],[5,3],[0,3],[0,-3],[5,-3]],float)
        z = 1.-.1*x[:,0]+np.array([0.,0.,1.,1.,-1.,-1.,2.,2.])
        t = [[0,1,2],[0,2,3],[3,2,4],[3,4,5],[6,7,1],[6,1,0]]
        for angle,base in [(0.,0.),(.991,723.)]:
            c,s = np.cos(angle),np.sin(angle)
            p = x@np.array([[c,s],[-s,c]])
            with Terrain(p,z+base,t,[1,1,2,3,4,5,6,7],[1]*8) as tin:
                for q in [.008,2.,12.]:
                    r = self.solver.bound(tin,[0],[.5],np.array([[2.5]]),[q],False)[0,0]
                    self.assertAlmostEqual(min(r[1:3])-base,1.75)
                    self.assertGreater(r[5],r[6])
                    self.assertAlmostEqual(r[6],C*(1.+1.5)/2.5)
                    def capacity(H):
                        f = lambda y:C*max(0.,H-.75-np.interp(y,[-3.,0.,1.,3.],[2.,0.,1.,-1.]))**1.5
                        return quad(f,-2.5,2.5,points=[0.,1.],limit=100,epsabs=1.e-10)[0]
                    inverse = brentq(lambda h:capacity(h)-q,-1.,10.)
                    self.assertAlmostEqual(inverse,r[7]-base,places=7)

    def test_planar_sheet(self):
        x = np.array([[0.,0.],[1.,-1.],[1.,1.],[2.,0.]])
        with Terrain(x,4.-2.*x[:,0],[[0,1,2],[1,3,2]],[2,1,2,3],[1]*4) as tin:
            r = self.solver.bound(tin,[0],[.25],np.array([[.1]]),[1.],True)[0,0]
            np.testing.assert_allclose(r[1:5],r[0],atol=1.e-11)
            self.assertEqual(r[5],0.)
            self.assertEqual(r[6],0.)
            self.assertAlmostEqual(r[7]-r[0],(1./(.2*C))**(2./3.))

if __name__ == '__main__':
    unittest.main()
