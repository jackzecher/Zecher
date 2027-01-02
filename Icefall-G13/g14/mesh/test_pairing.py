"""Small negative controls and optional two-island integrity replay."""
from pathlib import Path
import json,unittest,sys
import numpy as np
from pairing import check

class Pairing(unittest.TestCase):
    def setUp(self):
        self.hd={'origin':[3.,-7.],'rivers':[(0,5,-1)]}
        self.a={'rx':np.arange(5.),'ry':np.zeros(5),'rq':np.array([1.,1.,2.,2.,2.])}
        self.z={'xy':np.c_[[3.,5.,7.],[-7.,-7.,-7.]],'l_rec':np.array([1,2,2]),
                'l_Q':3.156e7*np.array([1.,2.,4.])}
    def test_shift(self):
        self.z['xy'][1,1]+=.001
        self.assertEqual(check(self.hd,self.a,self.z)['links'],2)
        self.z['xy'][1,1]+=.01
        with self.assertRaisesRegex(ValueError,'locations'):check(self.hd,self.a,self.z)
    def test_flow(self):
        self.a['rq'][1]=1.0001
        with self.assertRaisesRegex(ValueError,'flow'):check(self.hd,self.a,self.z)
    def test_routing(self):
        self.z['l_rec'][1]=0
        with self.assertRaisesRegex(ValueError,'routing'):check(self.hd,self.a,self.z)

def archives(folder,html):
    import pack
    for seed in (281115,321492):
        hd,data,a=pack.survey.load(html,seed,pack.ROOT/'runs/g14-pair')
        with np.load(folder/str(seed)/'stage6.npz',allow_pickle=False) as z:
            print(seed,json.dumps(check(hd,a,z)),flush=True)
if __name__=='__main__':
    if len(sys.argv)==3:archives(*map(Path,sys.argv[1:]))
    else:unittest.main()
