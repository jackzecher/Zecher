"""Numerical and geometric regression checks independent of island archives."""
from types import SimpleNamespace as NS
import unittest
from build import *
from contact import cells,spans,profiles,reaches,topology,graph,value
from facets import subdivision,integral,reach
from measure import audit
from reconcile import ledgers
import controls
import field


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Front()

    def test_split_edge(self):
        for x,y in [(.1,.2),(.5,.5),(.5,.75),(1.,1.),(1.,0.)]:
            pieces=list(spans(.4,.9,x,y))
            self.assertAlmostEqual(sum(d[1] for d in pieces),min(1.,x+y))
            self.assertAlmostEqual(sum(.5*w*(a+b) for _,w,a,b,*_ in pieces),.5*(.4*x+.9*y))

    def test_two_shores(self):
        h=np.array([1.,.5,0.])
        f=reach([.3,.4,.2,.4,0.,0.])
        separated=cells(h,f,0.)
        self.assertNotEqual(separated.root(0),separated.root(1))
        f[0,1]=.85
        joined=cells(h,f,0.)
        self.assertEqual(joined.root(0),joined.root(1))

    def test_independent_pressure_moments(self):
        rng=np.random.default_rng(594006)
        p=rng.uniform(.02,1.,(24,12))
        p[:5,6:]=1.
        p[5:9,6:9]=1.
        calculated=self.app.geometry(p)
        for v,row in zip(p,calculated,strict=True):
            pieces=subdivision(v[:3],reach(v[6:]))
            a=integral(pieces,v[3:6])
            np.testing.assert_allclose(a,[row[0],row[1],sum(row[2:]),1.],atol=1.e-12,rtol=1.e-12)

    def test_partial_lake_geometry(self):
        h=np.array([.8,.45,0.])
        z=np.array([0.,.35,1.])
        u=.8
        v=.45/.65
        states=np.r_[h,z,1.,u,v,1.,0.,0.]
        a=self.app.geometry([states])[0]
        area,volume=controls.reference(z,.8,1.)
        np.testing.assert_allclose([a[0],sum(a[2:])],[area,volume],rtol=1.e-13)
        self.assertGreater(a[1],0.)

    def test_reverse_and_rotation(self):
        for d in controls.rotate(self.app):
            self.assertLess(max(d[k] for k in ['depth','velocity','section','flux']),1.e-12)


class Hydraulics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Front()

    def test_pairing(self):
        self.assertEqual(read(OUT/'controls.json')['build'],self.app.build)
        old=read(BASE/'evidence/matrix.json')
        for v,w in zip(field.scenarios()['cases'],old['cases'],strict=True):
            self.assertTrue(all(v[k]==w[k] for k in v))

    def test_lake_stationary(self):
        m=grid(9,5,9.,5.,lambda x,y:.2*x-.3*np.cos(y),True)
        h=np.maximum(.6-m.x[:,2],0.)
        r=self.app.run(m,[0.,1.],initial(m,h))
        np.testing.assert_allclose(r.node[1,:,N.Depth],h,rtol=1.e-14,atol=1.e-14)
        self.assertLess(abs(r.node[1,:,N.Ux:N.Uy+1]).max(),1.e-13)
        self.assertLess(abs(r.tri[1,:,T.MomentumResidualX]).max(),1.e-13)
        self.assertGreater(r.book[1,B.FinalWet],0.)

    def test_ramp(self):
        m=grid(1,1,1.,1.,lambda x,y:x)
        x=m.x[:,0]
        m.bc[(x[m.conn[:,:2]]==1.).all(1)]=3
        state=initial(m,np.maximum(.01-x,0.))
        m.head=1.+1.e-12
        r=self.app.run(m,[0.,.05],state,head=m.head,rate=1.)
        q=r.budgets[1]
        self.assertEqual(q['DualWater'],0.)
        self.assertGreater(q['Admitted'],0.)
        self.assertLess(q['EnergyDefect'],1.e-20)
        self.assertAlmostEqual(q['FinalWet'],.010000327382878439)
        np.testing.assert_allclose(r.node[1,x==0.,N.Depth],.01,atol=1.e-14)
        f=reaches(m,r,1)
        self.assertLess(f[0,1]+f[1,0],1.)
        h,_=value(r.node[1],f,0,1,.5)
        self.assertEqual(h,0.)
        profiles(m,r,1)
        ledgers(m,r,1)

    def test_partial_wet_advance(self):
        m=grid(8,2,8.,2.)
        m.head=.05
        x=m.x[:,0]
        m.bc[(x[m.conn[:,:2]]==0.).all(1)]=3
        m.bc[(x[m.conn[:,:2]]==8.).all(1)]=1
        m.adjacent=(m.bc==3)
        r=self.app.run(m,[.01,.1,1.],head=m.head,rate=1.)
        self.assertEqual(np.count_nonzero(r.node[1,x>=1.,N.Volume]),0)
        self.assertEqual(r.book[-1,B.Exported],0.)
        for j in range(3):
            a=topology(m,r,j,0.)
            self.assertEqual(a.statistics['remote'],0)
            self.assertEqual(graph(m,profiles(m,r,j),a,'actual')[0]['bound'],0.)
            self.assertLess(abs(audit(r,j)['global_water']),1.e-13)

    def test_moving_front_budget(self):
        m=grid(12,4,12.,4.,perturbed=True)
        m.head=1.
        r=self.app.run(m,[0.,.4,1.],initial(m,np.where(m.x[:,0]<4.,.35,0.)),n=0.)
        self.assertEqual(r.book[:,B.ClosedBefore].sum()+r.book[:,B.ClosedAfter].sum(),0.)
        for j in (1,2):
            self.assertGreaterEqual(r.node[j,:,N.MinVolume].min(),0.)
            self.assertLess(abs(r.node[j,:,N.XResidual]).max(),1.e-12)
            self.assertLess(abs(r.node[j,:,N.WaterResidual]).max(),1.e-12)
            ledgers(m,r,j)
            profiles(m,r,j)
            self.assertGreater(abs(r.tri[j,:,T.VolumeResidual]).sum(),1.e-5)

    def test_incline(self):
        m=grid(8,4,8.,4.,lambda x,y:-.1*x,True)
        h=.01
        u=h**(2./3.)*np.sqrt(.1)/.043
        interior=(m.x[:,0]>0.)&(m.x[:,0]<8.)&(m.x[:,1]>0.)&(m.x[:,1]<4.)
        for n,acc in [(0.,.1*G),(.043,0.)]:
            r=self.app.run(m,[.001],initial(m,h,u),n=n)
            np.testing.assert_allclose((r.node[0,interior,N.Ux]-u)/.001,acc,atol=1.e-12)
            np.testing.assert_allclose(r.node[0,interior,N.Uy]/.001,0.,atol=1.e-12)

    def test_step(self):
        m=grid(8,2,8.,2.)
        x=m.x[:,0]
        m.sill[(x[m.conn[:,0]]<4.)!=(x[m.conn[:,1]]<4.)]=.5
        for h in [.4,.5,.6]:
            r=self.app.run(m,[.2],initial(m,np.where(x<4.,h,0.)))
            self.assertEqual(r.book[0,B.CrossStep],0.)
            self.assertEqual(r.book[0,B.PassStep]>0.,h>.5)
            self.assertEqual(r.node[0,x>=4.,N.Volume].sum()>0.,h>.5)


if __name__=='__main__':
    unittest.main()
