"""V1. Deterministic fractional patch succession, SI lengths and years.

No map survey, coordinates, draw or seed identifier enters the ecological
calculation. The four occupied states compete over one finite area. The
balance is unoccupied disturbance, substrate or excluded water.
"""
from dataclasses import dataclass
import math
import numpy as np
from numba import njit

GUILDS = ('forest', 'shrub', 'grass', 'wet')


@dataclass(frozen=True)
class Case:
    years: int = 300
    substeps: int = 1
    light: str = 'actual'      # no_snow changes access to warm days alone
    aeration: float = 1.       # zero removes root immersion cost, not wetland supply
    deep: bool = False         # allow rooting below the mapped sediment
    annual_head: bool = False  # substitute fixed equilibrium head only
    growth_forms: bool = False # grouped root profiles, approximated
    wind: bool = True
    history: bool = True
    midpoint: bool = False
    flood: bool = True
    dry: bool = True
    arrival: str = 'local'
    shade: bool = True
    salt: bool = True
    # Keep long-range colonization distinct from local seed supply.
    background: float = .025

    def __post_init__(self):
        if self.light not in ('actual', 'no_snow', 'uniform_rain', 'no_cold'):
            raise ValueError('unknown climatic treatment')
        if self.arrival not in ('local', 'background', 'saturated'):
            raise ValueError('unknown dispersal treatment')
        if not (0. <= self.aeration <= 1. and 0. <= self.background <= 1.):
            raise ValueError('invalid response')
        if self.years < 1 or self.substeps < 1:
            raise ValueError('invalid duration')


@njit
def neighbourhood(ids, area, ptr, adj, length, radius=20.):
    """Build a one-ring dispersal matrix on the native sites, including self.

    Unsuitable ground can receive propagules but does not produce them.
    Include open water in the denominator at the coast. No renormalization
    towards land where local seed is scarce.
    """
    if radius <= 0:
        raise ValueError('invalid dispersal kernel')
    index = np.full(len(area), -1, dtype=np.int32)
    for k, i in enumerate(ids):
        index[i] = k
    row = np.zeros(len(ids)+1, dtype=np.int32)
    for k, i in enumerate(ids):
        n = 1
        for p in range(ptr[i], ptr[i+1]):
            n += index[adj[p]] >= 0
        row[k+1] = row[k]+n
    nodes = np.empty(row[-1], dtype=np.int32)
    weight = np.empty(row[-1])
    for k, i in enumerate(ids):
        a = row[k]
        nodes[a] = k
        weight[a] = area[i]
        total = area[i]
        for p in range(ptr[i], ptr[i+1]):
            j = adj[p]
            mass = area[j]*math.exp(-.5*(length[p]/radius)**2)
            total += mass
            if index[j] >= 0:
                a += 1
                nodes[a] = index[j]
                weight[a] = mass
        for p in range(row[k], row[k+1]):
            weight[p] /= total
    return row, nodes, weight


def fraction(x, count):
    return np.divide(x, count, out=np.zeros_like(x, dtype=float), where=count > 0)


def thermal(days, mean, needed_days, needed_mean):
    """Smooth thermal envelope. No growth without a growing season."""
    duration = 1. / (1. + np.exp((needed_days-days)/15.))
    heat = 1. / (1. + np.exp((needed_mean-mean)/.6))
    return np.where(days > 0., duration*heat, 0.)


def equilibrium(site, beta):
    """Daily root expression evaluated at the annual atlas head."""
    z = np.minimum(1., site.sed)
    k = 100.*math.log(beta)
    y = -np.expm1(k*z)
    return np.maximum(0., fraction(y+np.expm1(k*site.depth), y))


def rates(site, exposure, case):
    """Open arrival and loss hazards per year, one row per soil site.

    No water is replenished or removed here. The alternative columns only
    perturb growing days, their temperature and soil moisture. Both sides
    use the same S1 groundwater stress conditional on the original season.
    """
    active = exposure['active']
    days, warmth, deficit = active, exposure['heat'], exposure['soil_deficit']
    if case.light == 'uniform_rain':
        days, warmth, deficit = (exposure[k] for k in ('flat_active', 'flat_heat', 'flat_deficit'))
    dry = fraction(deficit, days) if case.dry else 0.
    if case.light == 'no_snow':
        days, warmth = exposure['warm'], exposure['warm_sum']
    temp = fraction(warmth, days)
    tree_t = thermal(days, temp, 94., 6.4)
    shrub_t = thermal(days, temp, 70., 4.7)
    grass_t = thermal(days, temp, 45., 3.)
    if case.light == 'no_cold':
        tree_t = shrub_t = grass_t = 1.
    suffix = '_deep' if case.deep else ''
    tree, shrub, herb = (fraction(exposure[k+suffix], active) for k in ('tree', 'shrub', 'herb'))
    shallow = fraction(exposure['saturated'], active)
    if case.annual_head:
        tree, shrub, herb = (equilibrium(site, beta) for beta in (.977, .965, .943))
        shallow = (site.depth < .1).astype(float)
    if case.growth_forms:
        tree, shrub, herb = ((5.*tree + 7.*shrub)/12., tree, (9.*shrub + 13.*herb)/22.)
    tree, shrub, herb = (case.aeration*x for x in (tree, shrub, herb))
    salt = site.spray if case.salt else 0.
    flood = site.flood if case.flood else 0.
    wind_f, wind_s = site.wind if case.wind else (0., 0.)
    wet = 1.-(1.-shallow)*(1.-flood)
    moisture = 1.-dry
    r = np.zeros((len(days), 8))
    # Upper limits on substrate support, combined with the available
    # terrestrial area in site.capacity. Missing moisture precludes recruitment.
    r[:, 0] = (tree_t * (-np.expm1(-site.sed/.38)) * moisture**3 *
               (1.-salt)**2 * (1.-tree)**1.3 / 40.)
    r[:, 1] = (shrub_t * (-np.expm1(-site.sed/.18)) * moisture**2 *
               (1.-salt) * (1.-shrub) / 10.)
    r[:, 2] = grass_t * moisture * (1.-.70*salt) * (1.-herb) / 2.
    r[:, 3] = grass_t * moisture * (1.-.70*salt) * wet / 2.
    # Rates partly inherited from habitat.py. They describe turnover of
    # occupied patches, NOT death rates for individual plants.
    r[:, 4] = (1./300. + .027*tree + .012*dry**2 + .030*salt + .21*flood +
               wind_f + .03*(1.-tree_t)**2)
    r[:, 5] = (1./50. + .018*shrub + .034*dry + .015*salt + .65*flood +
               wind_s + .03*(1.-shrub_t)**2)
    r[:, 6] = 1./20. + .12*herb + .10*dry + .04*salt + .80*flood + .10*(1.-grass_t)**2
    r[:, 7] = 1./20. + .12*(1.-wet) + .10*dry + .04*salt + .10*flood + .10*(1.-grass_t)**2
    if not np.isfinite(r).all() or r.min() < 0:
        raise ArithmeticError('invalid recruitment or turnover')
    return r


@njit(inline='always')
def pressure(local, background):
    """Saturating response to mature source area plus regional seed rain."""
    u = local+background
    return u/(u+.125)*(1.125+background)/(1.+background)


@njit(inline='always')
def transfer(rate, dt):
    """Integrated probability per unit hazard until the first event or dt."""
    return -math.expm1(-rate*dt)/rate if rate > 0. else dt


@njit
def pulse(x, scar, burial, age):
    """Loss at the latest recorded slide or burial. All age units are years."""
    for i in range(len(x)):
        if scar[i] == age:
            for k in range(4):
                x[i, k] = 0.
        elif burial[i] == age:
            x[i, 0] *= math.exp(-.05/.30)
            x[i, 1] *= math.exp(-.05/.15)
            x[i, 2] *= math.exp(-.05/.05)
            x[i, 3] *= math.exp(-.05/.05)


@njit
def step(x, y, capacity, row, nodes, weight, hazard, dt, background, arrival, shade):
    """One competing-risks step with synchronous dispersal.

    Each outgoing area is assigned once. Mortality frees substrate. The
    kernel uses the old state everywhere, so the sweep has no direction.
    The first-event approximation is tested at half the exposure period.
    """
    for i in range(len(x)):
        if capacity[i] == 0.:
            y[i, 0] = y[i, 1] = y[i, 2] = y[i, 3] = 0.
            continue
        # Regional pressure alone, local plus regional, or a saturating flux.
        a = b = c = d = 0.
        if arrival == 1:
            for p in range(row[i], row[i+1]):
                j = nodes[p]
                w = weight[p]
                a += w*x[j, 0]
                b += w*x[j, 1]
                c += w*x[j, 2]
                d += w*x[j, 3]
        elif arrival == 2:
            a = b = c = d = 1.
        h = hazard[i]
        rf = h[0]*pressure(a, background)
        rs = h[1]*pressure(b, background)
        rg = h[2]*pressure(c, background)
        rw = h[3]*pressure(d, background)
        forest, shrub, grass, wet = x[i]
        open_ = capacity[i] - forest - shrub - grass - wet
        from_open = max(0., open_) * transfer(.55*rf + rs + rg + rw, dt)
        t, s = (rf, rs) if shade else (0., 0.)
        from_shrub = shrub * transfer(t+h[5], dt)
        from_grass = grass * transfer(.2*t+.6*s+h[6], dt)
        from_wet = wet * transfer(.25*t+.25*s+h[7], dt)
        f = (forest*math.exp(-h[4]*dt) + from_open*.55*rf +
             (from_shrub+.2*from_grass+.25*from_wet)*t)
        s2 = (shrub - from_shrub*(t+h[5]) + from_open*rs +
              (.6*from_grass+.25*from_wet)*s)
        g = grass - from_grass*(.2*t+.6*s+h[6]) + from_open*rg
        m = wet - from_wet*(.25*t+.25*s+h[7]) + from_open*rw
        if not (min(f, s2, g, m) >= 0. and f+s2+g+m <= capacity[i]+1.e-12):
            raise ArithmeticError('occupied fraction outside available area')
        y[i, 0], y[i, 1], y[i, 2], y[i, 3] = f, s2, g, m


def clocks(site, case):
    def age(value):
        age_ = np.rint(value).astype(np.int64)
        if np.any(age_ < 0):
            raise ValueError('negative elapsed time')
        if case.midpoint:
            age_[age_ == 0] = 200
        return age_
    scar = age(site.scar)
    burial = age(site.burial)
    burial[~site.deposited] = -1
    return scar, burial


def simulate(site, case=Case(), keep=0):
    """Return area fractions on the native soil support, plus optional history.

    The cycle ends with actual S1 year 5. At the t=0 snapshot, a scar age
    of zero is applied after the final growth year. No event is invented
    for clocks older than the simulation.
    """
    if not 0 <= keep <= case.years:
        raise ValueError('invalid snapshot count')
    n = len(site.capacity)
    x = np.zeros((n, 4))
    y = np.empty_like(x)
    history = np.empty((keep, n))
    matrices = [rates(site, exposure, case) for exposure in site.exposures]
    arrival = {'background': 0, 'local': 1, 'saturated': 2}[case.arrival]
    scar, burial = clocks(site, case)
    if case.history:
        pulse(x, scar, burial, case.years)
    for years_left in range(case.years-1, -1, -1):
        h = matrices[(-1-years_left) % len(matrices)]
        for _ in range(case.substeps):
            step(x, y, site.capacity, *site.kernel, h, 1./case.substeps,
                 case.background, arrival, case.shade)
            x, y = y, x
        if case.history:
            pulse(x, scar, burial, years_left)
        if years_left < keep:
            history[keep-1-years_left] = x[:, 2]
    return x, history
