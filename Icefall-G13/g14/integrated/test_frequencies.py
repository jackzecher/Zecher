"""P1 units, coverage, missingness and agreement with frozen development observers."""
import sys,unittest
from pathlib import Path
import numpy as np
from scipy.stats import binom
from audit import SEEDS
from gauge import read
import frequencies as f

def check_development(w):
    p=Path(__file__).resolve().parent/'i5'
    for seed in SEEDS:
        root=w/'audits'/str(seed)
        r={k:read(root/((k if k!='grid' else 'screens')+'.json'))
           for k in ('summits','state','pair','grid','fine','valleys','cover','sites')}
        main=read(p/f'{seed}.json')
        for k in ('summits','pair','valleys'):
            assert r[k]==read(p/f'{seed}-{k}.json'),k
        for k in ('screens','mixed','ledgers','flow'):
            b=r['grid'][k].copy()
            if k=='flow':b.pop('outlets',None)
            assert b==main[k],k
        assert r['cover']==main['cover']
        prior=read(p/f'{seed}-sites.json')
        for k in ('area','stratified','missing'):assert r['sites'][k]==prior[k],k
        assert all(x in prior['worst'] for x in r['sites']['worst'])
        old=read(p/f'{seed}-fine.json')
        for k in ('sites','detail','result','reference','source'):assert r['fine'][k]==old[k],k
        assert r['state']['water']==main['surveys'][-1]['local_annual']
        assert r['state']['closing']==main['surveys'][-1]['current']
        calls=f.classify(r)
        print('development observations only',seed,calls,flush=True)
        assert all(len(x)==1 for x in calls.values())
        r['grid']['land_nodes_outside_b1']=1
        holes=f.classify(r)
        for k in ('5','19','166','167','166+167'):assert holes[k]==[0,1,2]
        assert holes['4']==calls['4'] and holes['10']==calls['10']

class Limits(unittest.TestCase):
    def test_inversion(self):
        for n in range(1,7):
            for k in range(n+1):
                for m in (1,30):
                    a,b=f.exact(k,n,m)
                    if k>0:self.assertAlmostEqual(binom.sf(k-1,n,a),.025/m,places=13)
                    else:self.assertEqual(a,0)
                    if k<n:self.assertAlmostEqual(binom.cdf(k,n,b),.025/m,places=13)
                    else:self.assertEqual(b,1)
        self.assertIsNone(f.exact(0,0))
    def test_simultaneous(self):
        self.assertEqual(f.MULTIPLE,30)
        for n in range(1,7):
            p=np.linspace(0.,1.,1001)
            coverage=np.zeros_like(p)
            for k in range(n+1):
                l,u=f.exact(k,n,30)
                coverage+=binom.pmf(k,n,p)*((l<=p)&(p<=u))
            self.assertGreaterEqual(coverage.min(),1-.05/30-1e-12)
    def test_logical(self):
        self.assertEqual(f.observation(True),[2])
        self.assertEqual(f.observation(False),[0,1])
        self.assertEqual(f.observation(None,False),[0])
        self.assertEqual(f.observation(None,True),[1,2])
        self.assertEqual(f.observation(False,True),[1])
        with self.assertRaises(ValueError):f.observation(True,False)
        self.assertFalse(f.both(False,None))
        self.assertIsNone(f.both(True,None))
    def test_unknowns(self):
        rows=[[2],[2],[1],[0],[0],[0,1,2]]
        r=f.one(rows,'given_setting')
        self.assertEqual((r['positive'],r['observed'],r['unknown'],r['excluded']),(2,3,1,2))
        self.assertEqual(r['bounds'],(.5,.75))
        self.assertEqual(r['marginal95'],(f.exact(2,4)[0],f.exact(3,4)[1]))
        self.assertEqual(f.one(rows,'whole')['bounds'],(2/6,3/6))
        self.assertEqual(f.one(rows,'setting')['bounds'],(3/6,4/6))
        self.assertEqual(f.one([[0],[0]],'given_setting')['bounds'],None)
        self.assertEqual(f.one([[0],[1,2]],'given_setting')['bounds'],(0.,1.))
        self.assertEqual(f.one([[0],[0,1]],'given_setting')['empty_possible'],True)
        result=f.summarize({})
        for question in result['results'].values():
            for entry in question.values():
                self.assertIsNone(entry['known_rate'])
                self.assertEqual(entry['bounds'],(0.,1.))
                self.assertEqual(entry['unknown'],6)
    def test_seed_leak(self):
        for s in [*SEEDS,720101,812401]:
            with self.assertRaises(ValueError):f.summarize({s:{'seed':s}})
        with self.assertRaises(ValueError):f.summarize({f.ROSTER[0]:{'seed':SEEDS[0]}})

if __name__=='__main__':
    if len(sys.argv)==2:check_development(Path(sys.argv.pop()))
    unittest.main()
