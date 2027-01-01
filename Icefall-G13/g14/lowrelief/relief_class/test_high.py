"""L1f observer tests. No model, raster files or network required."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import high


class Check(unittest.TestCase):
    def test_table(self):
        # Linear plane, no sea. Slope is independent of block origin and support.
        y,x=np.mgrid[0:128,0:128]
        z=1.+3.*x+2.*y
        t,n=high.profile(z,z>0.)
        answer=round(float(np.rad2deg(np.arctan(np.hypot(3,2)/60))),2)
        for k in (60,120,240,480,960):
            self.assertEqual(t[str(k)]['all'],answer)
        self.assertEqual(n['960']['all'],[64,49,49,49])
        self.assertEqual(t['size'][1],636)
        self.assertEqual(t['size'][3],4*128)

    def test_threshold(self):
        self.assertIsNone(high.med(np.ones(19)))
        self.assertEqual(high.med(np.ones(20)),1.)
        a=np.arange(120.).reshape(10,12)
        b=high.box(a,3,1,2)
        self.assertEqual(b.shape,(3,3))
        self.assertEqual(b[0,0],a[1:4,2:5].mean())

    def test_edges(self):
        z=np.tile(np.arange(100,dtype=float)*10,(100,1))
        land=z>0
        d=high.local(z,land,high.s.angles(z,60.))['bands']
        self.assertEqual(d['low']['all'][0],19*100)
        self.assertEqual(d['low']['land'][0],18*98)
        self.assertEqual(d['low']['same'][0],17*98)
        self.assertEqual(d['middle']['same'][0],38*98)
        self.assertEqual(d['upper']['all'][0],40*100)

    def test_tile_bounds(self):
        t=list(high.tiles(high.HIGH['Secretary']))
        self.assertIn('Copernicus_DSM_COG_10_S46_00_E166_00_DEM.tif',t)
        self.assertIn('Copernicus_DSM_COG_10_S46_00_E167_00_DEM.tif',t)
        self.assertEqual(len(set(t)),len(t))


if __name__=='__main__':
    unittest.main()
