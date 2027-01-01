import math
import os
from pathlib import Path
import unittest
from platform_w1 import Kernel, cap, PITCH, RATE, T, WET, exact, ray_set


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.k=Kernel(Path(os.environ['LANDSO']))

    def test_rays(self):
        rows=ray_set(self.k)
        self.assertEqual(len(rows),1056)
        self.assertTrue(all(x['incident']==1. for x in rows if x['width']==0 or x['depth']>=8.))

    def test_open(self):
        for dx in PITCH:
            for rate in RATE:
                c=self.k.transect(dx,rate,1)
                self.assertAlmostEqual(c['advance_m'],T*rate,places=7)

    def test_event(self):
        for dx in PITCH:
            for rate in RATE:
                # Sum times exactly to successive crossings at the same depth.
                t=0.;x=0.
                while t<T:
                    velocity=rate*(1. if x==0 else cap(WET))
                    horizon=min(T,t+dx/velocity)
                    x+=velocity*(horizon-t)
                    t=horizon
                e=exact(dx,rate)
                self.assertAlmostEqual(x,e['first_face_m'],places=7)
                self.assertLessEqual(x-e['continuum_m'],dx+1.e-8)

    def test_frozen(self):
        for dx in PITCH:
            for r in RATE:
                for n in (1,4,8,64,256):
                    # The opening deep-water value is carried through
                    # three grid cells and to the end of that interval.
                    dt=T/n
                    time_at_full=min(T,dt*math.ceil((3*dx/r)/dt-1.e-10))
                    ref=r*(time_at_full+(T-time_at_full)*cap(.6))
                    obs=self.k.transect(dx,r,n,False)
                    self.assertAlmostEqual(obs['advance_m'],ref,places=7)
                    self.assertLess(obs['relative_error'],1.e-10)
