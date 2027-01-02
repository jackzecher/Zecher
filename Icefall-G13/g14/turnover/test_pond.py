"""Independent constraints on the T3 branch, rates, clock and material change."""
from math import expm1, sqrt
from decimal import Decimal as D, localcontext
import unittest
import numpy as np
from pond import Tree, Failed
from pulse import advance, budget, panel


def sill(q=50.):
    # Pond area 1000 m², starting depth 0.1 m. A 2 cm rise in ten years
    # demands exactly 20 m³. Derive the forcing at the desired endpoint.
    H = 10.
    d = .02
    Q = 1050.-1000.*d/H
    Ks = 2.e-5
    Kt = 4.e-6
    drive = sqrt(Q)*(-expm1(-Q/500.))*(1.+d)/100.
    incoming = Kt*Q*(d/Ks/H+drive)+10000.*d/H
    return dict(n=2,name='sill',receiver=[1,2],initial=[.9,1.,0.],
                q=[q,1050.,1050.],supply=[0.,incoming],cover=[.2,.2],
                area=[1000.,10000.],length=[100.,100.],qc=[500.,500.],
                Ks=[Ks,Ks],Kr=[Ks/5,Ks/5],Kt=Kt,m=.5,dt=H)


class Backwater(unittest.TestCase):
    def test_exact_demand(self):
        t = Tree(sill())
        a = t.propose(t.start,t.duration)
        np.testing.assert_allclose(a.state.z,[.9,1.02],rtol=0.,atol=2.e-13)
        np.testing.assert_allclose(a.flow,[48.,1048.],rtol=0.,atol=2.e-10)
        self.assertAlmostEqual(t.inventory(a.state.z).sum(),120.,places=8)
        self.assertAlmostEqual(a.solid[1]+200.,10.*t.add[1],places=8)
        self.assertLess(max(budget(t,t.start,a,10.,True)),1.e-7)

    def test_no_water(self):
        t = Tree(sill(q=1.))
        with self.assertRaises(Failed):
            t.propose(t.start,10.)

    def test_displaced_water_returns(self):
        x = sill()
        x['supply'] = [0.,0.]
        t = Tree(x)
        a = t.propose(t.start,10.)
        self.assertGreater(a.flow[0],t.q0[0])
        self.assertLess(t.inventory(a.state.z).sum(),100.)
        self.assertLess(max(budget(t,t.start,a,10.,True)),1.e-7)

    def test_zero_feedback_is_detected(self):
        t = Tree(sill())
        a = t.propose(t.start,10.,False)
        self.assertGreater(budget(t,t.start,a,10.,False)[0],19.)
        with self.assertRaises(Failed):
            budget(t,t.start,a,10.,True)

    def test_derivative(self):
        t = Tree(sill())
        # A dry cross term of order 0.1 is lost when differencing work
        # of order 5e5 in binary64. Keep the 1 µm probe and use a second
        # implementation of this two-reach balance in decimal arithmetic.
        def f(d):
            z = [D(float(a))+v for a,v in zip(t.start.z,d)]
            rise = max(D(0),z[1]-z[0])-(D(float(t.start.z[1]))-D(float(t.start.z[0])))
            water = [D(float(q))-100*rise for q in t.q0]
            grains = -1000*d[0]
            flux = [grains,grains+10*D(float(t.add[1]))-10000*d[1]]
            gap = [max(D(0),z[0]-z[1]),z[1]]
            return [dz/D(float(t.Ks[i]))+q.sqrt()*(1-(-q/500).exp())*gap[i]/10
                    -flux[i]/(D(t.Kt)*q) for i,(dz,q) in enumerate(zip(d,water))]
        for x in [np.array([.001,.01]),np.array([.12,.01])]:
            with localcontext() as ctx:
                ctx.prec = 50
                eps = D('1e-6')
                cols = []
                for i in range(2):
                    left,right = list(map(D,x)),list(map(D,x))
                    left[i] -= eps
                    right[i] += eps
                    cols.append([float((a-b)/(2*eps)) for a,b in zip(f(right),f(left))])
                numerical = np.column_stack(cols)
            np.testing.assert_allclose(t.system(t.start,10.,x)[1],numerical,rtol=5.e-8,atol=2.e-6)

    def test_pulse_allocates_remainder(self):
        t = Tree(panel()[0])
        a = advance(t,4,'event')
        self.assertTrue(0<a['events'][0]['year']<t.duration/64.)
        self.assertGreater(a['accepted'],4)
        self.assertAlmostEqual(a['runoff_m3'],a['outflow_m3']+a['water_store_m3'],places=6)
        self.assertGreater(a['warning_links'],0)


if __name__=='__main__':
    unittest.main()
