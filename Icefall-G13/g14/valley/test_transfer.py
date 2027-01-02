import unittest
import numpy as np
from scipy.optimize import minimize_scalar
from terrain import DEFAULT
from transfer import Transfer

G = 9.80665


def straight_area(x,z,c,h):
    if h<=z[c]:
        return 0.
    total = 0.
    for step in (-1,1):
        i = c
        while 0 <= i+step < len(x):
            j = i+step
            a,b = h-z[i],h-z[j]
            length = abs(x[j]-x[i])
            if b<=0.:
                total += .5*a*length*a/(a-b)
                break
            total += .5*(a+b)*length
            i = j
    return total


def numeric(x,z,c,E):
    edge = min(max(z[:c+1]),max(z[c:]),E)
    if edge<=z[c]:
        return 0.
    steps = sorted(set([z[c],edge]+[v for v in z if z[c]<v<edge]))
    best = 0.
    def negative(h):
        return -straight_area(x,z,c,h)*np.sqrt(2.*G*(E-h))
    for a,b in zip(steps,steps[1:]):
        fine = np.linspace(a,b,9)
        for lo,hi in zip(fine,fine[1:]):
            r = minimize_scalar(negative,bounds=(lo,hi),method='bounded',options={'xatol':1.e-12})
            best = max(best,-r.fun,-negative(hi),-negative(np.nextafter(lo,hi)))
    return best


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Transfer(DEFAULT)

    def test_v(self):
        for E in [0.,.02,.5,.91,1.1,2.,5.]:
            x = np.array([-1.,0.,1.])
            z = abs(x)
            depth = min(.8*E,1.)
            area,maxq,loose = self.s.probe(x,z,1,.5,E)
            self.assertAlmostEqual(area,.25)
            self.assertAlmostEqual(maxq,depth**2*np.sqrt(2.*G*(E-depth)))
            self.assertLessEqual(maxq,loose+1.e-12)

    def test_box(self):
        x = [-1.0000000001,-1.,0.,1.,1.0000000001]
        z = [3.,0.,0.,0.,3.]
        A,Q,U = self.s.probe(x,z,2,1.,.75)
        self.assertAlmostEqual(A,2.,places=9)
        self.assertAlmostEqual(Q,2.*np.sqrt(8.*G/27.)*.75**1.5,places=9)
        self.assertLessEqual(Q,U+1.e-12)

    def test_threshold(self):
        x = [-2.,-1.,0.,1.,2.]
        z = [-2.,1.,0.,1.,-4.]
        a,q,u = self.s.probe(x,z,2,1.,3.)
        self.assertEqual(a,1.)
        self.assertAlmostEqual(q,np.sqrt(4.*G))
        above,_,_ = self.s.probe(x,z,2,1.+1.e-7,3.)
        self.assertGreater(above,4.)

    def test_sweep(self):
        rng = np.random.default_rng(14)
        for _ in range(36):
            x = np.cumsum(rng.uniform(.2,1.5,11))
            z = rng.uniform(-.4,2.,11)
            z[5] = 0.
            E = rng.uniform(.1,3.)
            H = rng.uniform(.05,2.)
            A,Q,U = self.s.probe(x,z,5,H,E)
            self.assertAlmostEqual(A,straight_area(x,z,5,H),places=11)
            self.assertAlmostEqual(Q,numeric(x,z,5,E),places=7)
            self.assertLessEqual(Q,U+1.e-9)

if __name__ == '__main__':
    unittest.main()
