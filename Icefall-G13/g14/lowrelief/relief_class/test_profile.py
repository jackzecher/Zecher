"""Synthetic checks of the secondary analyses. No reference tiles or model runs."""
import unittest
import numpy as np
import envelope as e
import gridtest as g
import high as h
import match_high as m
import regroup as r
import stress


def table(v):
    a=[v]+[0]*5+[10-v]
    return {'n':a,'blocks':'1'}


def pair():
    return {'ref':{'native':{'000':table(0),'100':table(10)}},
            'arm':{'native':{'000':table(10),'100':table(0)}}}


class Profile(unittest.TestCase):
    def test_hull(self):
        points=((2.,1.),(4.,3.))
        self.assertAlmostEqual(e.hull(points,(2.,3.)),1)
        self.assertAlmostEqual(e.hull(points,(3.,2.)),0)
        self.assertAlmostEqual(e.hull(((3.,2.),),(6.,5.)),3)

    def test_triangular(self):
        points=((0.,0.),(4.,0.),(3.,3.))
        self.assertAlmostEqual(e.hull(points,(3.,1.)),0)
        self.assertAlmostEqual(e.hull(points,(0.,2.)),1)

    def test_symmetric_split(self):
        d=e.partition(4.,20.,8.,28.)
        f=e.partition(8.,28.,4.,20.)
        self.assertAlmostEqual(d['middle_term'],-1.5)
        self.assertAlmostEqual(d['low_term'],3.)
        self.assertAlmostEqual(d['delta'],1.5)
        for key in ('middle_term','low_term','delta'):
            self.assertAlmostEqual(d[key],-f[key])

    def test_components(self):
        z=np.zeros((96,96))
        z[:30,:30]=.51
        z[40:57,40:57]=.5
        with self.assertRaises(ValueError):
            h.islands.component(z)
        z[47,47]=.51
        z[48,48]=.51
        self.assertEqual(h.islands.component(z).sum(),2)
        self.assertEqual(g.largest(z).sum(),900)

    def test_phase_order(self):
        a=(np.arange(128*128).reshape(128,128)%128)+2.
        stats,starts=g.variations(a,a>0)
        self.assertEqual(stats['all']['n_origins'],256)
        self.assertEqual(stats['all']['min_deg'],stats['all']['max_deg'])
        self.assertEqual(stats['middle']['n_origins'],0)
        self.assertEqual(starts[0][0],64)
        self.assertEqual(starts[16][0],56)
        self.assertEqual(starts[255][0],49)

    def test_opposite_directions(self):
        fields=pair()
        q,values=r.fractions(fields,'ref','arm',1)
        self.assertEqual(q,1.)
        for step,result in ((None,0.),(0,1.),(1,0.),(2,0.)):
            a=list(r.collapse(values,step))
            self.assertEqual(sum(t['weight']*t['gap'] for t in a),result)
        estimates=m.estimate(281115,fields,'ref',False,1)
        self.assertEqual(estimates[-1]['tv'],0.)
        self.assertEqual(estimates[-1]['mean_tv'],1.)

    def test_empty_support(self):
        rows=m.estimate(281115,pair(),'ref',False,50)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['overlap'],0.)
        self.assertNotIn('gentle',rows[1])

    def test_disappearing_settings(self):
        fields=pair()
        fields['arm']['plateau_out']={'000':table(10)}
        _,values=r.fractions(fields,'ref','arm',1)
        lower,upper,removed=stress.trim(fields['arm'],values)
        self.assertEqual((lower,upper,removed),(.5,1.,.5))
        fields['arm']['plateau_out']['100']=table(3)
        with self.assertRaises(ValueError):
            stress.trim(fields['arm'],values)


if __name__=='__main__':
    unittest.main()
