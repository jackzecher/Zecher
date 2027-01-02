"""Synthetic quadrature, transfer and location checks."""
from pathlib import Path
import sys
import unittest
import tempfile
import numpy as np

import tins as t


def setUpModule():
    global lib
    if 'lib' not in globals():
        directory = tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(directory.cleanup)
        lib = t.functions(t.build(Path(directory.name)))


def square(n):
    y,x=np.mgrid[:n+1,:n+1]
    xy=np.column_stack((x.ravel(),y.ravel()))/float(n)
    i=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()[:,None]
    tri=np.concatenate((i+np.array([0,1,n+2]),i+np.array([0,n+2,n+1]))).astype(np.int32)
    area=np.bincount(tri.ravel())/(6*n*n)
    return t.Mesh(xy,tri,area,1.)


class Triangles(unittest.TestCase):
    def test_plane(self):
        for n in (1,2,7,16):
            a=square(n)
            for m in (1,8,25):
                h=3*a.xy[:,0]+5*a.xy[:,1]+7
                outputs,_=a.integrate(lib,dict(z=h),m)
                yy,xx=(np.mgrid[:m,:m]+.5)/m
                np.testing.assert_allclose(outputs['z'],3*xx+5*yy[::-1]+7,rtol=0,atol=2e-11)

    def test_reconstruct(self):
        a=square(5)
        b=square(9)
        bed=a.xy[:,0]-a.xy[:,1]+3.
        stock=np.sin(a.xy[:,1])**2
        outputs,errs=t.transfer(lib,a,b,dict(bed=bed,sed=stock,overbank=np.ones(a.n)))
        np.testing.assert_allclose(outputs['bed'],b.xy[:,0]-b.xy[:,1]+3.,rtol=0,atol=1e-12)
        np.testing.assert_allclose(outputs['overbank'],1.,rtol=0,atol=1e-12)
        self.assertGreaterEqual(outputs['sed'].min(),0.)
        self.assertLess(max(map(abs,errs.values())),1e-12)
        self.assertAlmostEqual(stock@a.area,outputs['sed']@b.area)

    def test_diagonal(self):
        a=square(1)
        # h=|x-y|, exactly aligned to the diagonal. Each quadrilateral mean is known.
        values,_=a.integrate(lib,dict(z=np.array([0.,1.,1.,0.])),2)
        np.testing.assert_allclose(values['z'],[[.5,1/6],[1/6,.5]],rtol=0,atol=1e-12)

    def test_near_edge(self):
        a=square(1)
        # The other plane also fits an expanded simplex test, at an error of 1e-6.
        h=np.array([0.,1.,1.,0.])
        margin={}
        v=a.locate(lib,np.array([[.5,.5000005]]),dict(z=h),margin)
        self.assertAlmostEqual(v['z'][0],.0000005,places=12)
        self.assertAlmostEqual(margin['z'],.000001,places=12)

    def test_uncovered(self):
        a=square(5)
        with self.assertRaises(ValueError):
            a.locate(lib,np.array([[1.2,1.3]]),dict(z=np.ones(a.n)))

    def test_negative_orientation(self):
        a=square(2)
        a.tri[0]=a.tri[0,::-1]
        with self.assertRaises(ValueError):
            a.integrate(lib,dict(z=np.ones(a.n)),5)


if __name__=='__main__':
    lib=t.functions(Path(sys.argv.pop(1)))
    unittest.main()
