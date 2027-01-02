"""Small adverse examples. Run independently of any engine build."""
from unittest import TestCase, main
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as obs

class Controls(TestCase):
    def setUp(self):
        # Two branches converge above one mouth. A second basin drains to
        # the same marine vertex, with no supply at the intermediate vertex.
        self.x=dict(l_rec=np.array([0,0,1,1,0,4],np.int32),l_ord=np.arange(6,dtype=np.int32),
                    l_ocean=np.array([1,0,0,0,0,0],np.uint8),area=np.ones(6),
                    l_Q=np.array([9.,6.,4.,1.,3.,3.]),l_run=np.array([0.,1.,4.,1.,0.,3.]),
                    l_len=np.array([1.,2.,3.,4.,5.,6.]))
    def test_annual(self):
        book,d,b=obs.equations(self.x)
        self.assertEqual(book['delivered_m3yr'],9)
        np.testing.assert_array_equal(d,0)
        np.testing.assert_array_equal(b,[0,1,1,1,4,4])
        path=obs.maximum_source_path(self.x,b)
        self.assertEqual(path['ids'],[2,1])
        self.assertEqual(path['length_to_marine_vertex_m'],5)
    def test_two_local_errors_cancel(self):
        self.x['l_Q'][2]+=2
        book,d,_=obs.equations(self.x)
        self.assertEqual(book['basin_max_abs_m3yr'],0)
        self.assertEqual(book['local_max_abs_m3yr'],2)
        self.assertEqual(d[1],-d[2])
    def test_missing_terminus(self):
        for edge in (1,2,-1,6):
            self.x['l_rec'][1]=edge
            with self.assertRaises(ValueError):obs.equations(self.x)
    def test_bad_order(self):
        self.x['l_ord'][3]=2
        with self.assertRaises(ValueError):obs.equations(self.x)
    def test_dry_grade(self):
        z=np.array([-1.,1.,.9,1.1,0.,.3])
        mode=np.zeros(6,int)
        def grade():return obs.grades(z,self.x['l_ocean']>0,mode,self.x['l_rec'],self.x['l_Q'])[0]
        self.assertEqual(grade()['over_8cm'],1)
        self.assertEqual(grade()['flow_weighted'],.5)
        mode[2]=2
        self.assertEqual(grade()['over_8cm'],0)
    def test_pond_can_hide_a_grade(self):
        from check_water import bed_rises
        z=np.array([-3.,2.,1.,2.2,1.,1.1])
        mode=np.array([0,0,2,0,0,0])
        x=dict(self.x,f_bed=z,l_w=np.array([0.,2.,2.,2.2,1.,1.1]),
               xy=np.zeros((6,2)),l_H=np.zeros(6))
        land=x['l_ocean']==0
        q=x['l_Q']*obs.YEAR
        dry=obs.grades(z,~land,mode,x['l_rec'],q)[0]
        self.assertEqual(dry['over_8cm'],0)
        all_modes=bed_rises(x,q,x['l_rec'],mode,~land,closing=True)
        self.assertEqual(all_modes['adverse_links'],1)
        self.assertEqual(all_modes['pond_only'],1)
        self.assertEqual(all_modes['largest_rise']['rise_m'],1.)
    def test_impossible_supply(self):
        from check_water import supply
        x=dict(self.x,f_bed=np.zeros(6),f_gw=np.zeros(6),f_sed=np.zeros(6),
               l_H=np.zeros(6),xy=np.zeros((6,2)),R=np.zeros((160,160)))
        # This mesh is exactly conserved, but dry soil and zero rain cannot feed it.
        self.assertEqual(obs.equations(x)[0]['local_max_abs_m3yr'],0.)
        with self.assertRaises(ArithmeticError):supply(x,0.)
        x['l_run']=np.zeros(6)
        self.assertEqual(supply(x,0.)['annual_run_m3'],0.)
    def test_ice_blocks_ocean(self):
        x=dict(f_bed=np.array([-10.,-8.,-8.,-5.]),l_H=np.array([0.,10.,0.,0.]),
               rim=np.array([1,0,0,0]),p=np.array([0,1,3,5,6]),nb=np.array([1,0,2,1,3,2]))
        np.testing.assert_array_equal(obs.ocean_test(x,0)[0],[1,0,0,0])
        x['l_H'][1]=6.
        np.testing.assert_array_equal(obs.ocean_test(x,0)[0],[1,1,1,1])

if __name__=='__main__':main()
