"""Fast static regressions independent of any terrain integration."""
from itertools import permutations
import unittest
from cases import D,ONE,ZERO,GAPS,actual,fixed_controls,geometries,joint,lake,lake_reference
from moments import MODES,Jet,State,layers,matrix,stores,direct,check_trace
from quadrature import quadrature,sampled


class Arrival(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed,cls.history,_=actual()
        cls.path=fixed_controls(cls.observed)
        cls.samples=dict(geometries(cls.observed,cls.path))

    def same(self,a,b,epsilon='1e-32'):
        self.assertLess(abs(a-b),D(epsilon)*max(ONE,abs(b)))

    def test_archived_discontinuities(self):
        for tag in ('25','50'):
            state=self.path[tag]
            a=direct(state(ONE),'original')
            b=direct(state(ONE-GAPS[-1]),'original')
            self.assertGreater(a['potential']-b['potential'],D('.061'))
            self.same(b['potential'],self.history[tag,GAPS[-1]],'1e-14')

    def test_fixed_volume(self):
        for tag,state in self.path.items():
            end=state(ONE)
            first=direct(end,'primary')
            for gap in GAPS:
                x=state(ONE-gap)
                self.same(direct(x,'primary')['volume'],first['volume'])
                for v,w in zip(stores(x),stores(end)):
                    self.same(v,w)
            last=direct(state(ONE-GAPS[-1]),'primary')
            self.same(last['potential'],first['potential'],'1e-10')

    def test_permutations(self):
        for s in [self.samples['25-before'],self.samples['25-after'],self.samples['seeded-02']]:
            expected=direct(s,'primary')
            f=matrix(s.f)
            for p in permutations(range(3)):
                h=tuple(s.h[i] for i in p)
                z=tuple(s.z[i] for i in p)
                legs=tuple(f[p[i]][p[(i+j)%3]] for i in range(3) for j in (1,2))
                actual=direct(State(h,z,legs,s.area),'primary')
                for k in ('volume','potential'):
                    self.same(expected[k],actual[k])

    def test_empty_and_full(self):
        for name in ('dry','full'):
            t=self.samples[name]
            for mode in MODES:
                self.same(direct(t,mode)['volume'],sum(stores(t)))
                self.same(quadrature(t,mode)['area'],ONE if name=='full' else ZERO)

    def test_pressure_trace(self):
        for name in ('almost-full','25-after','50-before','seeded-03','seeded-01','pair'):
            for mode in MODES:
                errors=check_trace(self.samples[name],mode)
                self.same(max(errors.values()),ZERO)

    def test_stationary_power(self):
        for t in (D('.8'),ONE-GAPS[-1],D('1.2')):
            area,volume,work=lake_reference(t)
            r=quadrature(lake(Jet(t)),'primary',2)
            self.same(r['volume'],volume)
            self.same(r['potential'],work)
            self.same(r['gradient_volume'],area)
            self.same(r['gradient_potential'],t*area)

    def test_joint_derivative(self):
        eps=D('1e-13')
        for mode in MODES:
            p=direct(joint(0,0,ZERO),mode)['potential']
            slopes=[(direct(joint(x,y,eps),mode)['potential']-p)/eps
                    for x,y in [(1,0),(0,1),(1,1)]]
            target=ZERO if mode=='primary' else ONE/24
            self.same(slopes[2]-slopes[0]-slopes[1],target,'1e-10')

    def test_height_derivative(self):
        for name in ('25-before','25-after','seeded-02','seeded-03','pair-small-gap'):
            s=self.samples[name]
            def change(d):
                return State((d,*s.h[1:]),s.z,s.f,s.area)
            h=s.h[0]
            step=h*D('1e-14')
            q=quadrature(change(Jet(h)),'primary',2)
            a=direct(change(h-step),'primary')
            b=direct(change(h+step),'primary')
            for k in ('volume','potential'):
                self.same(q['gradient_'+k],(b[k]-a[k])/(2*step),'1e-20')

    def test_mesh_integral(self):
        t=self.samples['25-after']
        expected=direct(t,'primary')
        for n in (1,2,4,7):
            q=quadrature(t,'primary',n)
            self.same(q['volume'],expected['volume'])
            self.same(q['potential'],expected['potential'])
            self.assertGreater(sampled(t,'primary',n)['sampled']-expected['volume'],D('.02'))

    def test_reach_derivative_under_subdivision(self):
        """Hold the assigned corner amounts while the reach varies."""
        for name,build in self.path.items():
            for gap in (GAPS[0],GAPS[-1]):
                f=ONE-gap
                step=gap*D('1e-6')
                high=direct(build(f+step),'primary')
                low=direct(build(f-step),'primary')
                slope=(high['potential']-low['potential'])/(2*step)
                original=direct(build(f),'primary')
                for n in (1,2,4,7):
                    with self.subTest(case=name,gap=gap,n=n):
                        t=quadrature(build(Jet(f)),'primary',n)
                        self.same(t['volume'],original['volume'])
                        self.same(t['potential'],original['potential'])
                        self.same(t['gradient_volume'],ZERO,'1e-8')
                        self.same(t['gradient_potential'],slope,'1e-8')

    def test_centres_are_interior(self):
        for s in self.samples.values():
            for item in layers(s,'primary'):
                if item.index>=3:
                    self.assertGreater(min(item.peak),ZERO)
                    self.same(sum(item.peak),ONE)


if __name__=='__main__':
    unittest.main()
