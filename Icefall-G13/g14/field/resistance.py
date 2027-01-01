"""Steady resistance counterfactuals. Units m, m²/s, m/s, slope rise/run.

Each input q is discharge per metre of *wetted* width. No bankfull surrogate
or imposed Froude threshold. See README.md for the scope of each relation.
"""
import numpy as np

G = 9.80665
N13 = 0.043
# Comiti et al. 2007, Table 1. Ratios from overlapping measurements.
RATIOS = np.array([41/14, 46/14, 33/15, 33/12, 46/19, 51/20, 43/18, 48/22, 47/15, 63/29])
LOW, MID, HIGH = float(min(RATIOS)), float(np.median(RATIOS)), float(max(RATIOS))


def positive(*args):
    vals = np.broadcast_arrays(*(np.asarray(x, float) for x in args))
    for v in vals:
        if not np.all(np.isfinite(v) & (v > 0)):
            raise ValueError("A downstream uniform-flow solution needs positive finite inputs")
    return vals


def froude(u, q):
    """q = Q/W. Comiti et al. (2007) Eq. 7, with mean depth q/U."""
    u, q = positive(u, q)
    return np.sqrt(u**3 / (G*q))


def manning(q, slope):
    """Wide section, uniform flow. d = q/U, R approximated by d."""
    q, slope = positive(q, slope)
    return (q**(2/3)*np.sqrt(slope)/N13)**(3/5)


def friction_velocity(r, slope, d84):
    """Ferguson (2007), Eq. 20 with Table 3 coefficients, SI."""
    x = r/d84
    return np.sqrt(G*r*slope) * 6.5*2.5*x / np.sqrt(6.5**2 + 2.5**2*x**(5/3))


def ferguson(q, slope, d84):
    """Solve Eq. 20 in dimensionless variables with d=q/U in place of R.

    q**² = x^5 / (1/2.5² + x^(5/3)/6.5²), x=d/D84.
    The larger single-term root is below the solution. Multiplying by two
    raises q**² by at least 2^(10/3), which brackets the joint solution.
    """
    q, slope, d84 = positive(q, slope, d84)
    y = q/np.sqrt(G*slope*d84**3)
    lo = np.maximum((y/2.5)**.4, (y/6.5)**.6)
    hi = 2*lo
    for _ in range(42):
        x = (lo + hi)*.5
        under = x**5 < y**2*(1/2.5**2 + x**(5/3)/6.5**2)
        lo, hi = np.where(under, x, lo), np.where(under, hi, x)
    return q/(d84*(lo + hi)*.5)


def roughness_layer(q, slope, sigma):
    """Yochum et al. (2012) Eq. 8. h/σz scaling with h=q/U."""
    q, slope, sigma = positive(q, slope, sigma)
    return (q**1.5*np.sqrt(G*slope)/sigma)**.4


def comiti(q, d84):
    """Pooled 2007 Eq. 11. A slope-insensitive empirical reference only."""
    q, d84 = positive(q, d84)
    return .92*np.sqrt(G*d84)*(q/np.sqrt(G*d84**3))**.66


def solve_parabola(discharge, slope, w, bank, skew, d84=None):
    """Exact wetted perimeter on a fixed, skewed parabolic bank envelope.

    Return speed, top width and bank capacity. Where a section cannot
    convey Q below the bank we return NaN for its unknown speed and width.
    """
    from sections import cross   # G13's analytic area and wetted perimeter
    Q, S, W, H = positive(discharge, slope, w, bank)
    skew = np.broadcast_to(np.asarray(skew, float), H.shape)
    if not np.all(np.isfinite(skew) & (np.abs(skew) < .5)):
        raise ValueError("folded section")
    if d84 is not None:
        d84, = positive(d84)

    def flux(rel):
        width = W*rel
        a, p = cross(width, H*rel**2, skew*rel)
        r = a/p
        if d84 is None:
            return a*r**(2/3)*np.sqrt(S)/N13
        return a*friction_velocity(r, S, d84)

    hi = np.ones_like(H)
    lo = np.zeros_like(H)
    cap = flux(hi)
    for _ in range(42):
        m = (hi+lo)*.5
        under = flux(m) < Q
        hi, lo = np.where(under, hi, m), np.where(under, m, lo)
    rel = np.where(cap >= Q, (lo+hi)*.5, np.nan)
    return Q/((2/3)*W*H*rel**3), W*rel, cap
