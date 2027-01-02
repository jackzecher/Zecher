import ctypes as ct
import unittest
import numpy as np
from terrain import DEFAULT,HERE,Terrain,compile_library,digest
from side import sides


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = compile_library('side',DEFAULT/digest(HERE/'rays.cpp')[:10])
        cls.lib.ray_error.restype = ct.c_char_p

    def measure(self,width,mask):
        x = [[0,0],[4,0],[0,4],[0,-8],[4,4]]
        z = [4,2,8,12,-15]
        t = [[0,1,2],[1,0,3],[2,1,4]]
        f = np.array([.5])
        r = np.array([width],dtype=float)
        tags = np.array(mask,dtype='i4')
        with Terrain(x,z,t,[1,1,2,3,4],tags==0) as tin:
            obs = tin.profiles([0],f,r[:,None],True)
            return sides(self.lib,tin,1,np.array([0]),f,r,obs,tags)

    def test_past_the_mesh(self):
        with self.assertRaisesRegex(ArithmeticError,"mesh boundary"):
            self.measure(5,[0,0,0,0,0])

    def test_tie(self):
        e = self.measure(1,[0,0,0,4,2])
        self.assertEqual(e['side'][0],0)
        self.assertEqual(e['first'][0],4)
        self.assertEqual(e['covered'][0],1.)
        self.assertEqual(e['tags'][0],4)

    def test_behind_ridge(self):
        for mask in ([0,0,0,0,0],[0,0,0,4,2]):
            e = self.measure(3,mask)
            self.assertEqual(e['side'][0],1)
            self.assertEqual(e['first'][0],0)
            self.assertEqual(e['tags'][0],mask[-1])
            self.assertAlmostEqual(e['covered'][0],float(mask[-1]!=0))
            self.assertEqual(e['breaks'][0],1.)
            self.assertAlmostEqual(e['grade'][0],1.)
            self.assertAlmostEqual(e['end'][0],.75)
            self.assertAlmostEqual(e['crest'][0],5.)

if __name__ == '__main__':
    unittest.main()
