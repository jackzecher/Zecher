"""Small deterministic geometry and support fixtures independent of the islands."""
import unittest
import tempfile
from pathlib import Path
import hashlib
import numpy as np

import anchor
import oblique
from edges import transect, difference
from holds import area, coasts, KM2
from flanks import fit, wings
from footprint import ray, pick
from support import render as support, audit, summarize
from shore import areas, groups
from legacy import SOURCE, archive
from sight import Surface, STEPS


def ridge(x, z):
    """Extrude a piecewise-linear profile across y in [-1,1]."""
    n = len(x)
    xyz = np.column_stack((np.repeat(x,2),np.tile([-1.,1.],n),np.repeat(z,2)))
    faces = np.array([(k,k+1,k+2) for k in range(2*n-2)])
    return Surface(xyz,np.zeros(2*n,bool),faces)


class Controls(unittest.TestCase):
    def test_historical_archive(self):
        oblique.TEMP.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=oblique.TEMP) as t:
            folder = Path(t)
            dest = folder/'replay'
            name = 'Icefall-Relief-281115.html'
            files = ['range.js','range.css']
            new = b'0'.join((SOURCE/k).read_bytes() for k in files)
            old = b'0'.join((SOURCE/'replay'/('original-'+k)).read_bytes() for k in files)
            sha = hashlib.sha256(old).hexdigest()
            (folder/name).write_bytes(new)
            for model in ('F1','G13'):
                for ext in ('json','gz'):
                    (folder/f'{model}-281115.{ext}').write_bytes(b'sample')
            with self.assertRaises(ValueError):
                archive(folder,'281115','mismatch',dest)
            self.assertFalse(dest.exists())
            archive(folder,'281115',sha,dest)
            self.assertEqual((dest/name).read_bytes(),old)
            self.assertEqual((folder/name).read_bytes(),new)
            with self.assertRaises(FileExistsError):
                archive(folder,'281115',sha,dest)

    def test_shade_signed_plane(self):
        r,c = np.indices((51,51))
        z = oblique.STEP*(.3*c+.1*r)
        for az in (45.,315.):
            a,b = np.radians([az,40.])
            normal = np.array([-.3,.1,1.])
            light = [np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)]
            expected = int(45+202*np.dot(normal,light)/np.linalg.norm(normal))
            for reverse in (True,False):
                for _,shade,visible,*_ in oblique.raw(z,az,reverse,180):
                    self.assertTrue((shade==expected).all())
                    self.assertTrue(visible.all())

    def test_behind_hill(self):
        z = np.zeros((51,51))
        self.assertLess(oblique.rise(z),0)
        z[26,25] = 50.
        self.assertAlmostEqual(oblique.rise(z),50.-60.*np.tan(np.radians(35.)))
        z[26,25],z[24,25] = 0.,50.
        self.assertLess(oblique.rise(z),0)

    def test_apex_registration(self):
        for f in [anchor.FOCUS,anchor.FOCUS*1.05]:
            x,y,depth = anchor.project(anchor.PEAK[:,None,None],anchor.CAMERA,f)
            self.assertAlmostEqual(x.item(),596.)
            self.assertAlmostEqual(y.item(),96.)
            self.assertGreater(depth.item(),1000)


class Camera(unittest.TestCase):
    def test_linear_plane(self):
        s = ridge([-2.,50.,110.],[11.,37.,67.])
        for angle in [89.8,90.,90.2]:
            u,z = transect(s,0.,0.,angle,100.)
            np.testing.assert_allclose(z,12.+.5*u*np.sin(np.radians(angle)))
            d = difference(u,z,30.,100./np.cos(np.radians(30.)))
            self.assertLess(d['max_excess_m'],0.)
            self.assertEqual(d['peak_px'],0.)

    def test_missed_peak(self):
        t = 9.
        d = 100./np.cos(np.radians(t))
        peak = 50*(STEPS[34]+STEPS[35])
        s = ridge([-1.,peak-1.,peak,peak+1.,110.],[6.,6.,31.,6.,6.])
        h,v,points,z = s.sight(0.,0.,d,90.,t)
        self.assertEqual(h,6.)
        self.assertAlmostEqual(v,100.*np.tan(np.radians(t)))
        miss = max(z-v*points)
        self.assertAlmostEqual(miss,25.-peak*np.tan(np.radians(t)))
        u,w = transect(s,0.,0.,90.,100.)
        a = difference(u,w,t,d)
        self.assertAlmostEqual(a['max_excess_m'],miss)
        self.assertGreater(a['hit_offset_m'],peak)
        self.assertGreater(a['peak_px'],1.)
        # A corrected angle preserves range and clears this obstruction.
        tilt = np.degrees(np.arctan(25./peak+.015))
        q,r = transect(s,0.,0.,90.,d*np.cos(np.radians(tilt)))
        self.assertLess(difference(q,r,tilt,d)['max_excess_m'],0.)

    def test_flat_returns(self):
        center = np.array([0.,0.,5.])
        s = ridge([-12.,100.],[5.,5.])
        for v in (-.001,0.,.001):
            eye,d = ray(center,90.,30.,100.,(.001,v))
            point = pick(s,eye,d,100.)
            np.testing.assert_allclose(point,eye+d*(5.-eye[2])/d[2],atol=1.e-11)
        s.xyz[:,2] = -3.
        s.wet[:] = True
        eye,d = ray(np.zeros(3),90.,30.,100.,(0.,0.))
        np.testing.assert_allclose(pick(s,eye,d,100.),np.zeros(3),atol=1.e-11)

    def test_visible_triangles(self):
        m = ridge([-1.,1.],[10.,10.])
        for sea in (False,True):
            if sea:
                m.xyz[:,2]=-1.
                m.wet[:]=True
            center = np.array([0.,0.,0. if sea else 10.])
            pose = m,center,15.,74.,2.,.001
            faces,d = support(*pose)
            self.assertTrue((faces<0 if sea else faces>0).all())
            self.assertEqual(audit(*pose,d)[0],9)
            out = summarize(m,faces)
            self.assertEqual(out['faces'],2)
            self.assertEqual(out['to_half'],1)
            self.assertEqual(out['largest_face_plan_m2'],2.)

    def test_collinear_edge(self):
        s = ridge([-1.,50.,110.],[2.,3.,2.])
        u,z = transect(s,0.,-1.,90.,100.)
        self.assertAlmostEqual(z.max(),3.)
        self.assertAlmostEqual(u[z.argmax()],50.)


class Shore(unittest.TestCase):
    def test_tidal_boundary(self):
        pts = np.array([[0.,0.,-1.],[1.,0.,1.],[0.,1.,1.]])
        np.testing.assert_allclose(areas(pts,np.array([1,0,0],bool)),[.125,.125,.125,0.])
        pts[1:,2] = 0.
        sub,sea,*_ = areas(pts,np.array([1,0,0],bool))
        self.assertEqual(sub,.5)
        self.assertAlmostEqual(sea,.5*(.999**2))

    def test_land_bridge(self):
        for divide in (0.,1.,-1.):
            s = ridge([0,1,2,3,4],[-1.,-1.,divide,-.5,-.3])
            s.wet[:2]=True
            _,_,inland,linked = groups(s)
            self.assertTrue(inland[-1])
            self.assertEqual(linked[-1],divide<0.)

    def test_cardinal_sections(self):
        z = np.tile(np.arange(12.)*80.-750.,(12,1))
        w = dict(wings(z))
        self.assertEqual({k:len(v) for k,v in w.items()},{'W':6,'E':0,'N':0,'S':0})
        self.assertAlmostEqual(fit(w['W'])['gradient'],1.)
        self.assertAlmostEqual(fit(w['W'])['rms_m'],0.)
        self.assertEqual(fit(w['E'])['gradient'],'')

    def test_sea_step(self):
        z = np.ones((5,5))
        z[2,2]=-1.
        self.assertEqual(coasts(z>=0.),(16,KM2))
        self.assertAlmostEqual(area(z,1.),24*KM2)
        z[0,0]=z[1,1]=-1.
        self.assertEqual(coasts(z>=0.),(15,0.))
        self.assertEqual(area(z,1.01),0.)


if __name__=='__main__':
    unittest.main()
