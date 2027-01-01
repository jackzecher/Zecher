"""Independent hydraulic and geometric regressions. No island archives needed."""
import unittest
import numpy as np
from model import B,N,T,E,G,REAL,EVIDENCE,grid,domain,initial,read
from extended import Extended
from controls import rotate
from field import pack,unpack,scenarios
from witness import exact,section,graph,contact
from pond_capacity import mean_capacity
from reconcile import ledgers
from scales import part,true_area
from shore import one


class Analytic(unittest.TestCase):
    def test_registered_population(self):
        records=scenarios()['cases']
        self.assertEqual(len(records),74)
        self.assertEqual(sum(v['registered'] for v in records),70)
        self.assertEqual({v['upstream'] for v in records if v['role']=='pond'},{93178,193556,594006})

    def test_integral(self):
        # Change variable to the square root of the available velocity head.
        # A four-point Gaussian rule integrates the transformed quartic exactly.
        nodes,w=np.polynomial.legendre.leggauss(4)
        rng=np.random.default_rng(193556)
        for a,b,h,k in [(1.,1.,.1,.2),(1.,-2.,.1,0.),(-2.,-1.,.3,.5),
                        *rng.uniform([-1.,-1.,0.,0.],[1.,1.,1.,1.],(130,4))]:
            if max(a,b)<=0.:
                target=0.
            elif a==b:
                target=.5*(h+k)*np.sqrt(2.*G*a)
            else:
                low,high=np.sqrt(np.maximum(0.,sorted((a,b))))
                v=.5*((high-low)*nodes+(low+high))
                t=(v**2-a)/(b-a)
                integrand=np.sqrt(2.*G)*(h*(1.-t)+k*t)*v*v
                target=(high-low)*w@integrand/abs(a-b)
            self.assertAlmostEqual(exact(a,b,h,k),target,places=11)
            if a!=b:
                self.assertEqual(exact(a,b,h,k),exact(b,a,k,h))
            self.assertLessEqual(target,mean_capacity(a+h,b+k)+1.e-11)

    def test_threshold_area(self):
        self.assertEqual(part(2.,[1.,1.,1.],1.),(0.,0.))
        self.assertEqual(part(2.,[1.,1.,1.],.6),(2.,2.))
        np.testing.assert_allclose(part(1.,[0.,0.,1.],.5),[.25,1./6.])
        np.testing.assert_allclose(part(1.,[0.,1.,1.],.5),[.75,7./12.])

    def test_exact_archive(self):
        tiny=np.finfo(REAL).smallest_subnormal
        raw=np.array([[REAL(1.),tiny,-tiny],[0.,-0.,REAL(1.)+np.finfo(REAL).eps]],REAL)
        decoded=unpack(pack(raw))
        np.testing.assert_array_equal(raw,decoded)
        np.testing.assert_array_equal(np.signbit(raw),np.signbit(decoded))
        self.assertGreater(decoded[0,1],0.)


class Hydraulic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Extended()
        cls.ref=read(EVIDENCE/'extended'/'controls.json')

    def test_build(self):
        self.assertEqual(self.app.build,self.ref['build'])

    def test_partial_lake(self):
        m=grid(5,4,5.,4.,lambda x,y:.2*x+.06*y,True)
        state=initial(m,np.maximum(0.,.56-m.x[:,2]))
        r=self.app.run(m,[0.,.5],state)
        np.testing.assert_allclose(r.node[1,:,N.Depth],state[:,0],atol=1.e-14,rtol=1.e-14)
        self.assertLess(abs(r.node[:,:,N.Ux:N.Uy+1]).max(),1.e-13)
        true_area(m,r,1)
        self.assertLess(abs(r.tri[1,:,T.MomentumResidualX]).max(),1.e-13)

    def test_identical_traces(self):
        for d in rotate(self.app):
            self.assertLess(max(d[k] for k in ['depth','velocity','section','flux']),2.e-13)

    def test_wall(self):
        m=grid(6,2,6.,2.)
        x=m.x[:,0]
        wall=(x[m.conn[:,0]]<3.)!=(x[m.conn[:,1]]<3.)
        m.sill[wall]=.5
        for h in [.4,.5,.6]:
            state=initial(m,np.where(x<3.,h,0.))
            r=self.app.run(m,[.1],state)
            self.assertEqual(r.book[0,B.CrossStep],0.)
            self.assertEqual(r.book[0,B.PassStep]>0.,h>.5)
            self.assertEqual((r.node[0,x>=3.,N.Volume]>0.).any(),h>.5)

    def test_incline(self):
        m=grid(7,4,7.,4.,lambda x,y:-.1*x,True)
        h=.01
        u=h**(2./3.)*np.sqrt(.1)/.043
        interior=(m.x[:,0]>0)&(m.x[:,0]<7)&(m.x[:,1]>0)&(m.x[:,1]<4)
        dt=.001
        for n,expected in [(0.,.1*G),(.043,0.)]:
            r=self.app.run(m,[dt],initial(m,h,u),n=n)
            ax=(r.node[0,interior,N.Ux]-u)/dt
            np.testing.assert_allclose(ax,expected,atol=1.e-11)
            self.assertLess(abs(r.node[0,interior,N.Uy]).max()/dt,1.e-11)

    def test_control_volume(self):
        m=grid(9,4,9.,4.,perturbed=True)
        r=self.app.run(m,[0.,.01,.8],initial(m,np.where(m.x[:,0]<4.,.5,0.)))
        self.assertGreaterEqual(r.node[:,:,N.MinVolume].min(),0.)
        self.assertEqual(r.book[:,B.ClosedAfter].sum(),0.)
        for j in [1,2]:
            ledgers(m,r,j)
            self.assertLess(abs(r.node[j,:,N.WaterResidual]).max(),1.e-13)
            self.assertLess(abs(r.node[j,:,N.XResidual]).max(),1.e-13)
            self.assertLess(abs(r.tri[j,:,T.VolumeResidual].sum()),1.e-13)
            self.assertGreater(abs(r.tri[j,:,T.VolumeResidual]).sum(),1.e-5)

    def test_wet_width_and_critical_flow(self):
        m=grid(6,2,6.,2.)
        m.bc[m.boundary]=1
        m.bc[(m.x[m.conn[:,:2],0]==0.).all(1)]=3
        m.head=1.5
        m.adjacent=m.boundary&~(m.x[m.conn[:,:2],0]==6.).all(1)
        for h in [1.,.00001,0.]:
            r=self.app.run(m,[0.],initial(m,h))
            s=section(m,r,0)
            d=graph(m,s,'actual')
            c=graph(m,s,'critical')
            self.assertAlmostEqual(c.bound,2.*np.sqrt(G) if h else 0.)
            self.assertAlmostEqual(d.bound,2.*h*np.sqrt(2.*G*(1.5-h)))
            self.assertEqual(contact(m,r,0,0.)['remote'],2 if h else 0)
            self.assertEqual(contact(m,r,0,.001)['remote'],2 if h>.001 else 0)

    def test_discontinuous_shore(self):
        record=one(self.app)
        self.assertGreater(record[4]['limit_per_m3'],.24)
        m=grid(1,1,1.,1.,lambda x,y:x)
        x=m.x[:,0]
        m.bc[(x[m.conn[:,:2]]==1.).all(1)]=3
        r=self.app.run(m,[.05],initial(m,np.maximum(.01-x,0.)),head=1.+1.e-12,rate=1.)
        b=r.budgets[0]
        self.assertEqual(b['DualWater'],0.)
        self.assertGreater(b['Admitted'],0.)
        self.assertLess(b['Admitted'],1.e-18)
        self.assertGreater(b['EnergyDefect'],1.5e-5)
        self.assertAlmostEqual(b['FinalWet'],1.)


if __name__=='__main__':
    unittest.main()
