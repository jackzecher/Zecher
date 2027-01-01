"""Analytic repose fixtures and agreement with an independent grid solver."""
import unittest

import numpy as np
from mechanics import means
from continuous import settle


def comparisons(runs=40):
    from census import DEFAULT_OUT
    from section_ops import Operators
    rng = np.random.default_rng(351103)
    ops = Operators(DEFAULT_OUT/"section.so")
    for _ in range(runs):
        x = np.r_[0.,np.sort(rng.uniform(.05,5.95,8)),6.]
        r = rng.normal(size=len(x))
        mu = rng.uniform(.12,1.)
        h = np.maximum(0.,rng.normal(.2,.65,len(x)))
        X,H,m = settle(x,r,h,mu)
        discrepancies = []
        for n in [60,240,960]:
            bounds = np.linspace(0.,6.,n+1)
            dx=6./n
            expected = means(X,H,bounds)
            measured,_ = ops.settle(means(x,r,bounds),means(x,h,bounds),dx,mu)
            discrepancies.append(float(dx*np.sum(abs(measured-expected))))
        yield discrepancies


class ContinuousTest(unittest.TestCase):
    def test_ramp_built_from_slump(self):
        x = np.arange(5.)
        q,h,ledger = settle(x,0.*x,np.array([2.,0.,0.,0.,0.]),.5)
        np.testing.assert_allclose(h,np.maximum(0.,1.-.5*q),atol=1.e-9)
        self.assertAlmostEqual(np.trapezoid(h,q),1.)
        self.assertGreater(ledger["energy"],ledger["cost"])

    def test_dry_barrier_below_and_above_capacity(self):
        x = np.arange(6.)
        r = np.array([0.,2.,4.,0.,2.,4.])
        u = np.r_[1.,np.zeros(5)]
        q,h,_ = settle(x,r,u,0.)
        np.testing.assert_allclose(h,np.interp(q,x,u),atol=1.e-10)
        # Four square metres of capacity above the saddle. The fifth
        # square metre spreads into a hollow of side grades 4 and 2.
        q,h,ledger = settle(x,r,10.*u,0.)
        test = np.where(q<=2.,4.,np.sqrt(8./3.))
        profile = np.maximum(0.,test-np.interp(q,x,r))
        np.testing.assert_allclose(h,profile,atol=1.e-8)
        self.assertAlmostEqual(np.trapezoid(h,q),5.)

    def test_repose_with_intermediate_untouched_shoulder(self):
        # Mobile cover on a flat bed. The decline from 2 to 0 between
        # x=2 and x=3 spreads across a previously mild upslope interval.
        x = np.arange(7.)
        u = np.r_[1.,1.,2.,0.,0.,0.,0.]
        q,h,ledger = settle(x,0.*x,u,.8)
        i = np.flatnonzero(abs(h-np.interp(q,x,u))>1.e-8)
        self.assertGreater(len(i),0)
        self.assertAlmostEqual(h[0],u[0])
        self.assertAlmostEqual(np.trapezoid(h,q),np.trapezoid(u,x))

    def test_inserting_knots_and_changing_datum(self):
        x = np.array([0.,.65,1.,2.,3.,4.,6.])
        r = np.array([0.,-1.,.1,-2.,-3.,-3.,-3.])
        u = np.array([1.,.1,.5,.3,0.,.1,0.])
        q,h,_ = settle(x,r,u,.61)
        X = np.unique(np.r_[x,np.linspace(0.,6.,61)])
        Y,H,_ = settle(X-64.,np.interp(X,x,r)+823.,np.interp(X,x,u),.61)
        t = np.unique(np.r_[q,Y+64.])
        np.testing.assert_allclose(np.interp(t,q,h),np.interp(t,Y+64.,H),atol=1.e-7)

    def test_dry_control(self):
        x = np.arange(31.)
        _,h,m = settle(x,np.sin(x),0.*x,.01)
        np.testing.assert_allclose(h,0.,atol=1.e-12)
        self.assertAlmostEqual(m["cost"],0.)

    def test_reject_negative_stock(self):
        x = np.arange(8.)
        with self.assertRaises(ValueError):
            settle(x,x,-x,.9)

    def test_trial_event_and_stable_controls(self):
        from event import advance
        x = np.array([0.,10.,20.,50.,90.])
        r = np.r_[50.,32.,14.,14.,14.]
        h = .01*x
        def process(dip=.8, c=5000., reach=4):
            return advance(x,r,h,dip,82.5,50.,300.,32.,c,.68,reach)
        self.assertIsNone(process(c=2.e8))
        self.assertIsNone(process(dip=.13))
        self.assertIsNone(process(dip=3.))
        with self.assertRaises(ValueError):
            process(reach=len(x)+1)
        trial = process()
        self.assertLess(trial.rupture.fs,1.)
        self.assertGreater(trial.rupture.volume,1.)
        self.assertAlmostEqual(trial.ledger["rock_loss"],trial.rupture.volume)
        self.assertAlmostEqual(trial.ledger["deposit_gain"],trial.rupture.volume)
        self.assertGreaterEqual(trial.ledger["energy"],trial.ledger["cost"])
        # Advance never writes the source arrays.
        np.testing.assert_array_equal(r,[50.,32.,14.,14.,14.])
        np.testing.assert_array_equal(h,.01*x)

    def test_trial_origin_coalesces_remote_knots(self):
        from continuous import candidate
        x = np.array([0.,1.,2.,2.,4.])
        z = np.array([0.,1.,1.5,1.5,-2.])
        h = np.array([2.,1.,.2,.2,.5])
        with np.errstate(divide="raise",invalid="raise"):
            wet = candidate(x,z,z+h,.5)
            self.assertEqual(wet,candidate(x[[0,1,2,4]],z[[0,1,2,4]],(z+h)[[0,1,2,4]],.5))
        h[3]+=.01
        with self.assertRaises(ArithmeticError):
            candidate(x,z,z+h,.5)

    def test_forbid_crossing_a_rising_dry_barrier(self):
        # Nominally conservative and releases *more* energy than the
        # travel cost. All deposits below repose. Inertial traversal
        # would be necessary. The static solver must reject this.
        from continuous import check
        x = np.arange(6.)
        r = np.array([0.,0.,1.,-5.,-5.,-5.])
        initial = np.array([.5,0.,0.,0.,0.,0.])
        final = initial[::-1]
        with self.assertRaisesRegex(ArithmeticError,"stalled"):
            check(x,r,initial,final,.1)

    def test_no_second_remobilization(self):
        rng = np.random.default_rng(42109)
        for _ in range(8):
            x = np.arange(17.)
            r = rng.normal(size=len(x))
            h = np.maximum(0.,rng.normal(size=len(x)))
            a,b,balance = settle(x,r,h,.47)
            self.assertAlmostEqual(balance["work_error"],0.)
            q,H,_ = settle(a,np.interp(a,x,r),b,.47)
            np.testing.assert_allclose(H,np.interp(q,a,b),atol=1.e-7,rtol=0.)

    def test_refinement_against_stack(self):
        error = np.array(list(comparisons()))
        # Independent cell model should reduce total absolute error as
        # pitch decreases. Individual convergence can be nonmonotonic.
        means = np.mean(error,axis=0)
        self.assertTrue(np.all(means[1:]<means[:-1]),means)
        self.assertLess(means[-1],.01)


if __name__=="__main__":
    unittest.main()
