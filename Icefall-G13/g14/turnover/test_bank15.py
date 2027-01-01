"""Tests for finite-area retreat and retained width credit."""
from pathlib import Path
import os,unittest
from bank15 import library


@unittest.skipUnless(os.environ.get('BANK_BUILD'),'requires compiled bank')
class Sweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = library(Path(os.environ['BANK_BUILD']))

    def test_low_bank(self):
        self.assertEqual(self.lib.swept(.399,.99,.5),0.)

    def test_no_forcing(self):
        self.assertEqual(self.lib.swept(300.,.99999999,0.),0.)

    def test_limited_by_control(self):
        for q in (.7,1.,200.):
            self.assertAlmostEqual(self.lib.swept(101.1,.3,q),101.)

    def test_before_collapse(self):
        self.assertAlmostEqual(self.lib.swept(80.1,.5,.25),40.)

    def test_equal_total_width(self):
        for credit in (0.,.1,.95):
            w = 1.-credit
            a,b = .35*w,.19*w
            first = self.lib.swept(300.,credit,a)
            second = self.lib.swept(300.-first,credit+a,b)
            self.assertAlmostEqual(first+second,self.lib.swept(300.,credit,a+b),places=9)

    def test_substrate_is_not_height_cap(self):
        self.assertAlmostEqual(self.lib.swept(400.1,.3,.07),40.)
        self.assertAlmostEqual(self.lib.swept(1.1,.3,.07),.1)
