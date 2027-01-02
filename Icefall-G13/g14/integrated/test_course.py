"""Analytic valley forms, exact knots, profile truncation and gaps."""
import unittest
from types import SimpleNamespace as NS
import numpy as np
from course import Faces,section,describe,side

def lattice(x,func,sea=1.e6):
    v=np.array([[q,j] for q in x for j in (-10.,0.,10.)])
    t=[]
    for i in range(len(x)-1):
        for j in (0,1):
            k=3*i+j
            t.extend([[k,k+3,k+4],[k,k+4,k+1]])
    return NS(xy=v,tri=np.array(t),f_bed=func(v[:,0]),l_ocean=(v[:,0]>=sea).astype(int))

def view(b):
    return section(Faces(b).survey(np.zeros(2),np.array([1.,0.])),0.)

class Checks(unittest.TestCase):
    def test_forms(self):
        x=np.arange(-720.,721.,10.)
        a=view(lattice(x,lambda v:.4*abs(v)))
        b=view(lattice(x,lambda v:80*(v/400.)**2))
        np.testing.assert_allclose(a['widths_m'],[100,200,400])
        self.assertAlmostEqual(a['ratio'],.25)
        self.assertAlmostEqual(b['ratio'],.5)
        self.assertTrue(a['full'] and b['full'])
    def test_unequal(self):
        b=lattice(np.arange(-720.,721.,30.),lambda x:np.where(x>0,x*.5,-x*.25))
        q=view(b)
        np.testing.assert_allclose(q['left']['intercepts_m'],[40,80,160])
        np.testing.assert_allclose(q['right']['intercepts_m'],[80,160,320])
        self.assertTrue(q['full'])
    def test_narrow_crest(self):
        x=np.array([-720.,-400.,0.,75.77,75.78,75.79,150.,720.])
        z=np.array([100.,80.,0.,2.,83.,2.,-2.,110.])
        q=view(lattice(x,lambda v:np.interp(v,x,z)))
        self.assertLess(q['left']['intercepts_m'][2],75.79)
        self.assertTrue(q['full'])
    def test_low(self):
        x=np.array([-720.,-400.,0.,50.,100.,300.,720.])
        z=np.array([100.,80.,0.,28.,-5.,90.,110.])
        q=view(lattice(x,lambda v:np.interp(v,x,z)))
        self.assertIn('lower ground',q['flags'])
        self.assertEqual(q['left']['low_m'],-5.)
        self.assertFalse(q['full'])
    def test_ocean(self):
        b=lattice(np.arange(-720.,721.,20.),lambda v:.5*abs(v),sea=100.)
        a=view(b)
        self.assertEqual(a['left']['coast_m'],90.)
        self.assertEqual(a['widths_m'],[80.,160.,None])
        self.assertIsNone(a['ratio'])
    def test_spacing(self):
        q=side(np.array([[0.,0.,0.],[40.,80.,0.]]),0.)
        self.assertEqual(q['intercepts_m'],[10.,20.,40.])
        a=view(lattice(np.arange(-720.,721.,20.),lambda v:2.*abs(v)))
        self.assertFalse(a['full'])
    def test_gaps(self):
        rows=[dict(node=i,open=i!=2,q_ls=34.,widths_m=[1.,w,20.],full=i!=4)
              for i,w in enumerate([10.,11.,10.,14.,12.,15.])]
        a=describe(rows,False);b=describe(rows,True)
        self.assertEqual([a[k] for k in ('wider','narrower','same')],[1,1,1])
        self.assertEqual(len(b['pairs']),1)
    def test_skew(self):
        b=lattice(np.arange(-20.,21.,5.),lambda x:3*x)
        b.f_bed-=b.xy[:,1]
        p=Faces(b).survey(np.zeros(2),np.array([.6,.8]),10.)
        np.testing.assert_allclose(p[:,0],p[:,1],atol=1.e-12)
        c=Faces(b).survey(np.zeros(2),np.array([-.6,-.8]),10.)
        np.testing.assert_allclose(p[:,1],c[::-1,1],atol=1.e-12)

if __name__=='__main__':unittest.main()
