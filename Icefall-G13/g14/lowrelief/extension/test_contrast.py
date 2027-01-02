"""L1d arithmetic and absence tests use only fabricated numbers."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import contrast as t
import accounting as g


class TestContrast(unittest.TestCase):
    def test_difference(self):
        d=t.changes(dict(triple=.5,triple05=.25,triple02=.75,triplehalf=.4))
        self.assertTrue(d['nonmonotone'])
        self.assertEqual(d['triple02_minus_triple'],.25)
        self.assertAlmostEqual(d['triplehalf_minus_triple'],-.1)
        self.assertIsNone(d['tripleround_minus_triple'])
        for seq in ((.5,.5,.75),(.25,.5,.75),(.5,.25,.25)):
            self.assertFalse(t.changes(dict(zip(t.ARMS[:3],seq)))['nonmonotone'])

    def test_incomplete(self):
        for data in ({},{'triple02':.4},{'triple':.3},{'triple05':.3,'triple':.2}):
            self.assertTrue(all(t.changes(data)[key] is None
                                for key in ('nonmonotone','triple02_minus_triple')))

    def test_empty_support(self):
        datum=dict(seed=0,reference='test',minimum=50,overlap=0)
        items=list(t.contrasts([dict(**datum,field=f) for f in ('test',*t.ALL)]))
        self.assertEqual(len(items),5)
        self.assertTrue(all(row['triple'] is None and row['ref'] is None for row in items))

    def test_zero_overlap(self):
        def cells(n,k):
            return [k,0,0,0,0,0,n-k]
        a=dict(context=dict(counts=cells(20,12)),native={'001':dict(n=cells(10,4))})
        b=dict(context=dict(counts=cells(20,6)),native={'101':dict(n=cells(16,4))})
        v=g.decompose(g.split(a,(0,),False),g.split(b,(0,),False))
        self.assertIsNone(v['pair_change'])
        self.assertEqual(v['common_km2'],0)
        self.assertEqual(v['size_km2'],0)
        self.assertEqual(v['unmatched_km2'],0)
        self.assertAlmostEqual(v['edge_km2'],-6*.0036)

    def test_same_split(self):
        a=dict(n=[3,2,0,0,0,0,7])
        b=dict(context={'counts':a['n']},native={'211':a})
        x=g.split(b,(0,1),False)
        r=g.decompose(x,x)
        self.assertEqual(r['overlap'],1)
        self.assertEqual(r['pair_change'],0.)
        self.assertEqual(r['change_km2'],0.)

    def test_composition(self):
        def setting(n,k):
            return {'n':[k,0,0,0,0,0,n-k]}
        a=dict(context={'counts':setting(10,6)['n']},native={'000':setting(6,6),'010':setting(4,0)})
        b=dict(context={'counts':setting(10,4)['n']},native={'000':setting(4,4),'010':setting(6,0)})
        r=g.decompose(g.split(a,(0,),False),g.split(b,(0,),False))
        self.assertEqual(r['overlap'],.8)
        self.assertEqual(r['pair_change'],0.)
        self.assertAlmostEqual(r['unmatched_share'],-.2)
        r=g.decompose(g.split(a,(0,),True),g.split(b,(0,),True))
        self.assertEqual(r['overlap'],1.)
        self.assertEqual(r['unmatched_share'],0.)
        self.assertAlmostEqual(r['pair_change'],-.2)

    def test_one_setting(self):
        # A rare setting absent from one arm cannot re-enter on the basis of the others.
        x=dict(n=[1,0,0,0,0,0,0],blocks='1')
        y=dict(n=[0,0,0,0,0,0,1],blocks='2')
        d={k:{'native':{'000':x,'010':y}} for k in ('test',*t.ALL)}
        d['tripleround']['native'].pop('010')
        a=list(t.c.match(0,d,'test','native','parent',1))
        self.assertTrue(all(r['gentle']==1. and r['overlap']==.5 and r['strata']==1 for r in a))
        self.assertTrue(all(row['tripleround_minus_triple']==0. for row in t.contrasts(a)))


if __name__=='__main__':
    unittest.main()
