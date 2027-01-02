"""E1. A directional storm turnover experiment on the G13 habitat observer.

The only change at a native site is extra loss of each woody layer. The wind
calculation has no access to cover, seed, lowland mask or acceptance criteria.
See PLAN.md for the hypothesis and README.md for limits on interpretation.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates
from scipy.special import roots_laguerre

from observer import Field, check, function_copy, habitat, world


# Mean annual counts of days exceeding 61 and 94 km/h respectively.
# Macara (2013), The climate and weather of Southland, NIWA, table 4.
DAYS = {'Puysegur Point': (210., 73.), 'South West Cape': (257., 120.),
        'Invercargill': (109., 15.), 'Manapouri': (15., .1)}


def fit(days61, days94):
    """Stationary daily maximum gust fit, shape and scale in m/s."""
    if not 0 < days94 < days61 < 365:
        raise ValueError('Gust counts must fall strictly with threshold')
    u, v = np.log(365 / np.array([days61, days94]))
    shape = np.log(v / u) / np.log(94 / 61)
    scale = (61 / 3.6) / u**(1 / shape)
    return float(shape), float(scale)


@dataclass(frozen=True)
class Scenario:
    station: str = 'Puysegur Point'
    onset: float = 42.        # reference equivalent gust, m/s
    efficiency: float = 1.    # scales canopy fraction lost per event
    shrub_height: float = 3.  # m above ground. 0 switches shrub loss off
    adjust: float = 1500.     # m, roughness response length
    spread: float = 15.       # degrees on either side of each storm sector
    rotation: float = 0.      # degrees added to the atmospheric rose
    exposure_dx: int = 60
    n_sector: int = 3

    def __post_init__(self):
        if self.station not in ('Puysegur Point', 'South West Cape'):
            raise ValueError('Expected an exposed reference station')
        if self.onset <= 0 or not 0 <= self.efficiency <= 1 or self.adjust <= 0:
            raise ValueError('Invalid damage or fetch parameters')
        if self.shrub_height != 0 and not .03 < self.shrub_height <= 10:
            raise ValueError('Shrub reference height outside log profile')
        if self.exposure_dx not in (30, 60, 120) or self.n_sector < 1:
            raise ValueError('Invalid spatial or angular resolution')


def winds(scenario):
    """Integrate over each sector using Gauss-Legendre points."""
    x, weights = np.polynomial.legendre.leggauss(scenario.n_sector if scenario.spread else 1)
    for towards, probability in world.Climate.ROSE:
        for delta, wt in zip(x, weights):
            yield towards + scenario.rotation + scenario.spread * delta, probability * wt * .5


def damage(shape, scale, onset):
    """Fraction lost in expectation per day.

    For gust v > onset the physical proxy is the relative excess of dynamic
    pressure, 1 - (onset/v)^2. With T = (v/scale)^shape ~ Exp(1), conditional
    excess above t = (onset/scale)^shape is exponential. Integrate that excess
    with Gauss-Laguerre quadrature. No draw, hard cap on gust, or event count.
    """
    t = (onset / np.asarray(scale))**shape
    x, w = roots_laguerre(24)
    fraction = 1. - (t[..., None] / (t[..., None] + x))**(2. / shape)
    return np.exp(-t) * np.dot(fraction, w)


@lru_cache(maxsize=32)
def injury_table(shape, onset):
    """Look up conditional daily loss on scales spaced 0.005 m/s."""
    scales = np.linspace(5., 30., 5001)
    return scales, damage(shape, scales, onset)


@njit
def _upwind(z, sea, col, row, dx, rough):
    """Bilinear upstream horizon and sea fraction. Rows run north to south."""
    n = z.shape[0]
    exposure = np.zeros_like(z)
    horizon = np.zeros_like(z)
    for i in range(n):
        for j in range(n):
            high = 0.
            marine = 0.
            for k in range(len(row)):
                x, y = j + col[k], i + row[k]
                # The G13 island is surrounded by open water on the full grid.
                if x < 0 or y < 0 or x >= n-1 or y >= n-1:
                    marine += rough[k]
                    continue
                a, b = int(x), int(y)
                wx, wy = x - a, y - b
                p = (1-wx) * (1-wy)
                q = wx * (1-wy)
                r = (1-wx) * wy
                s = wx * wy
                marine += rough[k] * (p*sea[b, a] + q*sea[b, a+1] +
                                      r*sea[b+1, a] + s*sea[b+1, a+1])
                d = (k + .5) * dx
                if d >= 240.:
                    obstacle = p*z[b, a] + q*z[b, a+1] + r*z[b+1, a] + s*z[b+1, a+1]
                    high = max(high, (obstacle - z[i, j]) / d)
            exposure[i, j] = marine
            horizon[i, j] = high
    return exposure, horizon


def exposure(z, sea, bearing, dx, adjust):
    """Direction in degrees counterclockwise from east, wind travels towards it."""
    steps = np.arange(4320 // dx, dtype=float)
    # Integrate a first-order roughness adjustment, renormalized at 4.32 km.
    rough = np.exp(-steps * dx / adjust) * (-np.expm1(-dx / adjust))
    angle = np.deg2rad(bearing)
    return _upwind(z, sea, -np.cos(angle)*(steps+.5), np.sin(angle)*(steps+.5),
                   dx, rough / rough.sum())


def local_scale(marine, horizon, station):
    """Only the scale varies in space. Shape is fixed by the exposed station."""
    inland = fit(*DAYS['Invercargill'])[1]
    sheltered = fit(*DAYS['Manapouri'])[1]
    coast = fit(*DAYS[station])[1]
    open_scale = inland + (coast - inland) * marine
    # Smooth finite shelter. 0.30 is the characteristic upwind slope in
    # the G13 aeolian solver. Ignore ridge acceleration and lee turbulence.
    return sheltered + (open_scale - sheltered) * np.exp(-horizon / .30)


class Weather:
    """Wind forcing defined on the entire domain, sampled on original nodes."""

    def __init__(self, island):
        self.xy, self.tri = island.mesh.xy, island.mesh.tri
        self.z = np.maximum(0., island.f['bed'] - world.sealevel(island.t))
        self.sea = island.last['ocean'] == 1
        self.surfaces = {}

    def grid(self, dx):
        if dx not in self.surfaces:
            n = round(world.W / dx)
            f = Field(self.xy, self.tri, origin=0., n=n, dx=dx)
            self.surfaces[dx] = f(self.z), f(self.sea)
        return self.surfaces[dx]

    def project(self, grid, dx):
        x, y = self.xy.T
        row = (world.W - y) / dx - .5
        col = x / dx - .5
        return map_coordinates(grid, (row, col), order=1, mode='nearest')

    def hazards(self, scenarios):
        """Yield yearly loss hazards. Reuse directional forcing within groups."""
        first = next(iter(scenarios.values()))
        dx = first.exposure_dx
        z, sea = self.grid(dx)
        sectors = list(winds(first))
        if not np.isclose(sum(w for _, w in sectors), 1.):
            raise ValueError('Unnormalized wind rose')
        totals = {}
        for name, case in scenarios.items():
            if case.exposure_dx != dx or list(winds(case)) != sectors:
                raise ValueError('Each group must share the same grid and sectors')
            totals[name] = np.zeros((2,) + z.shape)
        for angle, weight in sectors:
            for length in sorted({case.adjust for case in scenarios.values()}):
                marine, horizon = exposure(z, sea, angle, dx, length)
                scales = {}
                for name, case in scenarios.items():
                    if case.adjust != length or case.efficiency == 0:
                        continue
                    if case.station not in scales:
                        scales[case.station] = local_scale(marine, horizon, case.station)
                    scale = scales[case.station]
                    shape = fit(*DAYS[case.station])[0]
                    for index, height in enumerate((10., case.shrub_height)):
                        if height:
                            ratio = np.log(height / .03) / np.log(10. / .03)
                            loss = np.interp(scale, *injury_table(shape, case.onset / ratio))
                            totals[name][index] += weight * case.efficiency * loss
        for name in scenarios:
            # Over independent days, exp(-loss_year) = (1-loss_day)^365.
            t, s = totals.pop(name)
            yield name, (-365. * np.log1p(-self.project(t, dx)),
                         -365. * np.log1p(-self.project(s, dx)))


def succession(inputs, tree, shrub):
    """Insert annual wind hazards at the original competition equations.

    Bind only the four G13 closure calls in a private copy, fail on changed
    recruitment pairs and verify occupancy bounds. No edits to G13 globals.
    """
    calls = []

    def closure(rate, turnover, age):
        calls.append((rate, turnover))
        if len(calls) > 4:
            raise RuntimeError('Unrecognized habitat layout')
        extra = tree if len(calls) <= 2 else shrub
        return habitat.closure(rate, turnover + extra, age)

    output = function_copy(habitat.succession, closure=closure)(**inputs)
    if (len(calls) != 4 or calls[0][0] is calls[2][0] or
            any(x is not y for a, b in [(0, 1), (2, 3)] for x, y in zip(calls[a], calls[b]))):
        raise RuntimeError('Expected paired canopy and scrub calls')
    check(output, inputs)
    return output
