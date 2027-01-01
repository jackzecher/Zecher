"""Short regressions. Run controls.py separately for the full convergence matrix."""
import unittest
import numpy as np
from controls import grid,load,geometry_controls,debris,certified,test_wave
from model import Model,REAL,C,S,F,audit


class TestTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Model()

    def test_polygon_pressure_and_inlet_quadrature(self):
        geometry_controls(self.app)

    def test_stock_return_and_exhaustion(self):
        rows=debris(self.app)
        self.assertEqual([r['name'] for r in rows],
                         ['settling','resuspend','limited','bare','constant'])

    def test_stepped_constant_level(self):
        m=grid(6,3,irregular=True,height=lambda x,y:.12*x+.3*y)
        state=self.app.at_rest(m,.2)
        step=np.random.default_rng(44).uniform(0.,.25,m.t.shape)
        state[:,S.B0:S.B2+1]=m.area[:,None]*step/3.
        state[:,S.V]=self.app.geometry(np.c_[m.area,m.x[m.t,2]+step,
                                             np.full(len(m.t),.2)])[:,0]
        out=self.app.interval(m,state,1.,.05)
        certified(m,out,True)
        np.testing.assert_allclose(out.state,state,atol=1.e-11)
        self.assertLess(out.book['MaximumSpeed'],1.e-11)
        self.assertTrue((out.col[:,C.WetArea]==0.).any())
        self.assertTrue((out.col[:,C.WetArea]>0.).any())

    def test_translation(self):
        m,start,out=test_wave(self.app,40,.025,right=1.,periodic=True)
        certified(m,out,True)
        np.testing.assert_allclose(start,out.state,atol=1.e-13,rtol=1.e-13)

    def test_external_budget_on_closed_basin(self):
        m=grid(6,2,left=3)
        initial=self.app.at_rest(m,.4)
        for cap in (.35,.4,.405,1.):
            out=self.app.interval(m,initial,.5,.025,supply=1.,cap=cap,
                                  rough=0.,efficiency=0.)
            a,_=certified(m,out)
            delivered=out.book['Admitted']
            self.assertAlmostEqual(float(delivered+out.carry),.5,places=13)
            self.assertLessEqual(out.book['ArriveWork'],delivered*cap+1.e-12)
            self.assertGreaterEqual(a['balance'],-1.e-10)
            if cap<=.4:
                self.assertEqual(delivered,0.)
            elif cap<1.:
                self.assertGreater(delivered,0.)
                self.assertLess(delivered,.5)
            else:
                self.assertAlmostEqual(float(delivered),.5,places=10)

    def test_restart_with_backwater_and_external_stock(self):
        m=grid(6,2,left=3,right=1,irregular=True)
        initial=self.app.at_rest(m,.1)
        load(initial,[.3,0.],[.0004,.0001])
        conf=dict(dt=.025,supply=.8,cap=.12)
        total=self.app.interval(m,initial,.5,**conf)
        first=self.app.interval(m,initial,.175,**conf)
        second=self.app.interval(m,first.state,.325,carry=first.carry,
                                 reverse=first.reversed,**conf)
        self.assertTrue(first.reversed)
        self.assertGreater(first.carry,0.)
        np.testing.assert_array_equal(total.state,second.state)
        np.testing.assert_array_equal(total.timeline,np.vstack([first.timeline,second.timeline]))
        self.assertEqual(total.carry,second.carry)
        for run in (total,first,second):
            certified(m,run)
            a=audit(m,run)
            self.assertLess(max(abs(a['patch_error'])),1.e-10)
            self.assertLess(max(abs(a['cell_error'])),1.e-10)

    def test_ground_affects_next_exchange(self):
        m=grid(8,3,irregular=True,height=lambda x,y:.04*x+.06*y)
        init=load(self.app.at_rest(m,.4),[.8,.1])
        mobile=self.app.interval(m,init,.5,.025)
        fixed=self.app.interval(m,init,.5,.025,efficiency=0.)
        for r in [mobile,fixed]:
            certified(m,r,True)
        self.assertGreater(mobile.book['LiftCost'],0.)
        self.assertLessEqual(mobile.book['LiftCost'],.01*mobile.book['DragWork'])
        self.assertTrue((mobile.col[:,C.SandIn]>0.).any())
        self.assertFalse(fixed.state[:,S.B0:].any())
        self.assertGreater(abs(mobile.state[:,S.V]-fixed.state[:,S.V]).max(),0.)
        self.assertGreater(mobile.edge[:,F.PeakStep].max(),0.)


    def test_moving_profile_step(self):
        from survey import Section
        m=grid(1,1,width=2.,breadth=2.)
        p=Section(m,np.zeros(2),np.array([0.,-.5]))
        self.assertTrue(p.complete)
        axis,bank,crest=p.heights(np.array([[1.,1.,1.],[-1.,-1.,-1.]]))
        np.testing.assert_allclose(np.sort(axis),[-1.,1.])
        np.testing.assert_allclose(bank,[1.])
        self.assertAlmostEqual(crest,1.)
        outside=Section(m,np.zeros(2),np.array([0.,2.]))
        self.assertFalse(outside.complete)

    def test_connection_on_crossed_steps(self):
        from connectivity import components,near_edges,lower_sill
        m=grid(1,1,width=1.,breadth=1.,left=3,right=1)
        # The common sill on the diagonal is min(max(s,1-s)) = 1/2.
        z=np.array([[0.,0.,1.],[1.,0.,0.]])
        np.testing.assert_allclose(lower_sill(*(np.array([x]) for x in [0.,1.,1.,0.])),[.5])
        for right,groups,reaches in ((.5,2,0),(.50001,1,1)):
            D=np.array([.7,right])
            result=components(m,z,D,np.ones(2),np.zeros(m.boundary.sum(),bool),0.)
            self.assertEqual(result['groups'],groups)
            self.assertEqual(result['reaches'],reaches)
            self.assertEqual(result['remote'],reaches)
            self.assertEqual(result['source'],1. if reaches else .5)
        small=components(m,z,D,np.ones(2),np.zeros(m.boundary.sum(),bool),.001)
        self.assertEqual(small['reaches'],0)
        self.assertEqual(small['groups'],2)
        dry=components(m,z,np.zeros(2),np.zeros(2),None,0.)
        self.assertEqual(dry['groups'],0)
        self.assertIsNone(dry['largest'])
        # Native perimeter edges sharing a vertex with the left side
        # include its top and bottom neighbors and omit the right edge.
        self.assertEqual(int(near_edges(m,m).sum()),3)

    def test_triangle_minimum_costs(self):
        from paths import moments,energy
        z=np.array([[0.,1.,2.],[0.,0.,2.],[1.,1.,1.]])
        area=np.array([3.,2.,1.])
        H=np.array([1.,1.,1.])
        w,v,j=moments(z,area,H)
        np.testing.assert_allclose([w[0],v[0],j[0]],[1.5,.5,.125])
        np.testing.assert_allclose([w[1],v[1],j[1]],[1.5,5./6.,7./24.])
        np.testing.assert_allclose([w[2],v[2],j[2]],0.)
        d=energy(z,area,.5,H)
        self.assertAlmostEqual(float(d[0]),.1328125)
        np.testing.assert_allclose(d,.5*v-j+moments(z,area,.5)[2])
        np.testing.assert_allclose(energy(z,area,1.2,H),0.)
        D=energy(z,area,.2,np.full(3,4.))
        _,V,J=moments(z,area,4.)
        np.testing.assert_allclose(D,3.8*V-J+moments(z,area,.2)[2])

    def test_path_through_sloping_triangle(self):
        from paths import graph,distances,moments
        m=grid(1,1,width=1.,breadth=1.,left=3,right=1,
               height=lambda x,y:1.-((x<0.)&(y>0.)))
        z=m.x[m.t,2]
        i,j,elevation=graph(m,z)
        costs=moments(np.sort(z,axis=1).repeat(3,axis=0),
                      m.area.repeat(3),elevation)[1]
        bound=distances(m,i,j,costs)[m.bc==1]
        np.testing.assert_allclose(bound,[1./6.])


if __name__=='__main__':
    unittest.main()
