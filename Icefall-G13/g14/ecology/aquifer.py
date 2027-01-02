"""E2. Independent steady subsurface transport diagnostic on G13's mesh.

All storage and surface discharge are read-only inputs. None of the fluxes
here can be added to river discharge. This tests one annual average, with
an excess-return boundary at terrain height and one-way drainage outlets.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numba import njit


@dataclass
class Network:
    p: np.ndarray
    nb: np.ndarray
    geometry: np.ndarray  # face width / distance, symmetric by construction
    bed: np.ndarray       # absolute head cap at free land and stage at drains
    saturated: np.ndarray  # transmissivity when saturated, m²/yr
    decay: np.ndarray     # exponential depth scale, m
    source: np.ndarray    # annual water supply, m³/yr already booked
    drain: np.ndarray     # 0=free, 1=ocean, 2=pond/lake, 3=channel


def recharge(total, fast, receiver, ocean):
    """Recover the increment of accumulated slow yield at each mesh node."""
    feed = total - fast
    m = len(receiver)
    ids = np.arange(m)
    land = ~ocean
    if np.any((ids == receiver) & land):
        raise ValueError('Unexpected inland terminal')
    incoming = np.bincount(receiver[land], weights=feed[land], minlength=m)
    supplied = np.where(land, feed - incoming, 0.)
    if supplied.min() < -1.e-5 or not np.isfinite(supplied).all():
        raise ValueError('Cannot recover nonnegative subsurface sources')
    supplied = np.maximum(0., supplied)
    np.testing.assert_allclose(supplied.sum(), incoming[ocean].sum(), atol=1.e-5, rtol=1.e-11)
    return supplied


def material(sediment):
    """Identical saturation transmissivity and depth scale to G13 head13."""
    thickness = np.maximum(sediment, .12)
    return (290. + 1600.*thickness + 9500.*np.maximum(0., thickness - 2.),
            np.minimum(1.55, .25 + .28*thickness))


@njit
def _legacy(p, nb, length, area, receiver, order, bed, capacity, decay, supply, drain):
    """Reconstruct G13 head13, including its single downslope receiver."""
    incoming = supply.copy()
    depth = np.zeros_like(supply)
    for i in order[::-1]:
        if drain[i]:
            continue
        slope = 0.
        for e in range(p[i], p[i+1]):
            slope += abs(bed[i]-bed[nb[e]]) / length[e]
        slope = max(.00025, slope / (p[i+1]-p[i]))
        transmit = capacity[i] * slope * np.sqrt(area[i])
        depth[i] = min(max(0., bed[i]), decay[i]*max(0., np.log(transmit / max(1.e-12, incoming[i]))))
        incoming[receiver[i]] += min(incoming[i], transmit)
    return depth


@njit
def _check_pairs(p, nb, geometry, conductance):
    for i in range(len(p)-1):
        for e in range(p[i], p[i+1]):
            j = nb[e]
            found = False
            for f in range(p[j], p[j+1]):
                if nb[f] == i:
                    if geometry[e] != geometry[f] or conductance[e] != conductance[f]:
                        return False
                    found = True
                    break
            if not found:
                return False
    return True


def network(island, folder=None, seed=None):
    """Build from a fully loaded island or read omitted fields from its archive."""
    if island.t != 0:
        raise ValueError('E2 requires modern sea level and G13 final hydrology')
    m, l, f = island.mesh, island.last, island.f
    if folder is None:
        rec, order, fast, width = l['rec'], l['ord'], l['Qfast'], m.fw
    else:
        with np.load(Path(folder) / str(seed) / 'stage6.npz', allow_pickle=False) as z:
            if int(z['seed']) != seed or z['t'] != 0:
                raise ValueError('Expected the matching modern state')
            rec, order, fast, width = z['l_rec'], z['l_ord'], z['l_Qfast'], z['fw']
    ocean = l['ocean'] == 1
    supply = recharge(l['Q'], fast, rec, ocean)
    trans, decay = material(f['sed'])
    beds = f['bed']
    drains = np.where(ocean, 1, np.where(l['w'] > beds+.05, 2,
                      np.where(l['Q'] > .15*3.156e7, 3, 0))).astype('u1')
    original = _legacy(m.p, m.nb, m.L, m.area, rec, order, beds,
                       trans, decay, supply, drains)
    delta = np.abs(original - f['wtdepth'])
    if not np.isfinite(delta).all() or delta.max() > 1.e-6:
        raise ValueError(f'Legacy water depth mismatch {delta.max()} m')
    surface = np.where(ocean, 0., np.where(drains == 2, l['w'], beds))
    if np.any(surface < 0):
        raise ValueError('Negative hydraulic stage')
    net = Network(m.p, m.nb, width / m.L, surface, trans, decay, supply, drains)
    return net, float(delta.max())


@njit
def _faces(p, nb, g, saturated):
    face = np.empty_like(g)
    for i in range(len(p)-1):
        for e in range(p[i], p[i+1]):
            j = nb[e]
            face[e] = g[e] * (2. / (1./saturated[i] + 1./saturated[j]))
    return face


@njit
def _sweep(p, nb, face, cap, depth, recharge, outlet, seq, heads, relative,
           active, iterations, tolerance):
    """Projected nonlinear Gauss-Seidel with diagonal Newton steps.

    At every face, flow is positive downslope in *head*. The donor's
    relative transmissivity multiplies a common harmonic face conductance.
    A fixed outlet cannot inject water. Each cell either seeps at the cap
    or balances flux at its unknown interior head.
    """
    count = 0
    for sweep in range(iterations):
        updates = 0
        for k in range(len(seq)):
            i = seq[k]
            if not active[i]:
                continue
            active[i] = False
            h = heads[i]
            residual = -recharge[i]
            slope = 0.
            for e in range(p[i], p[i+1]):
                j = nb[e]
                diff = h - heads[j]
                if diff >= 0:
                    g = relative[i] * face[e]
                    slope += g * (1. + diff / depth[i])
                elif not outlet[j]:
                    g = relative[j] * face[e]
                    slope += g
                else:
                    continue
                residual += g * diff
            if residual < 0 and h == cap[i]:
                continue
            if abs(residual) < tolerance * max(1., recharge[i]):
                continue
            if slope <= 0.:
                nh = cap[i]
            else:
                nh = min(cap[i], max(0., h - residual / slope))
            if nh == h:
                continue
            updates += 1
            heads[i] = nh
            relative[i] = np.exp((nh-cap[i]) / depth[i])
            active[i] = True
            for e in range(p[i], p[i+1]):
                active[nb[e]] = True
        count += updates
        if updates == 0:
            return sweep+1, count
    return iterations, count


@njit
def _ledger(p, nb, face, cap, supply, outlet, heads, relative):
    """Independent once-per-undirected-edge inventory of actual flux."""
    residual = supply.copy()
    routed = 0.
    for i in range(len(supply)):
        for e in range(p[i], p[i+1]):
            j = nb[e]
            if j <= i:
                continue
            a, b = (i, j) if heads[i] > heads[j] else (j, i)
            if not outlet[a]:
                q = face[e] * relative[a] * (heads[a] - heads[b])
                residual[a] -= q
                residual[b] += q
                routed += q
    totals = np.zeros(4)
    seepage = np.zeros_like(cap)
    for i in range(len(supply)):
        if outlet[i] or (cap[i] == heads[i] and residual[i] >= 0.):
            totals[outlet[i]] += residual[i]
            seepage[i] = residual[i]
            residual[i] = 0.
    return totals, residual, routed, seepage


def equilibrium(net, factor=1., *, tolerance=1.e-9, max_steps=5000, reverse=False):
    """Require local and global water closure before returning any ecology field."""
    n = len(net.source)
    if (not n or net.p.shape != (n+1,) or net.p[0] != 0 or net.p[-1] != len(net.nb)
            or np.any(np.diff(net.p) < 0) or np.any(net.nb < 0) or np.any(net.nb >= n)
            or net.geometry.shape != net.nb.shape or net.nb.ndim != 1
            or any(a.shape != (n,) for a in (net.bed, net.saturated, net.decay, net.source, net.drain))):
        raise ValueError('Inconsistent hydraulic mesh')
    if (not np.isfinite(factor) or not factor > 0 or np.any(net.drain < 0)
            or any(not np.isfinite(a).all() for a in (net.geometry, net.bed, net.saturated,
                                                      net.decay, net.source, net.drain))
            or np.any(net.geometry <= 0) or np.any(net.decay <= 0)
            or np.any(net.saturated <= 0) or np.any(net.source < 0)
            or np.any(net.bed < 0) or np.any(net.drain > 3)):
        raise ValueError('Invalid groundwater geometry, boundary or source')
    face = _faces(net.p, net.nb, net.geometry, net.saturated * factor)
    if not _check_pairs(net.p, net.nb, net.geometry, face):
        raise ValueError('The mesh must have paired symmetric conductances')
    mobile = np.flatnonzero(net.drain == 0)
    seq = mobile[np.argsort(-net.bed[mobile], kind='stable')]
    if reverse:
        seq = seq[::-1].copy()
    h = net.bed.copy()
    weight = np.ones_like(h)
    active = np.ones(h.size, dtype=bool)
    iterations, changes = _sweep(net.p, net.nb, face, net.bed, net.decay,
                                 net.source, net.drain, seq, h, weight,
                                 active, max_steps, tolerance)
    # Recompute independently, avoiding reuse of the iteration's weight cache.
    relative = np.exp((h - net.bed) / net.decay)
    losses, err, routed, seepage = _ledger(net.p, net.nb, face, net.bed, net.source,
                                           net.drain, h, relative)
    total = float(net.source.sum())
    report = dict(iterations=int(iterations), updates=int(changes),
                  supply_m3yr=total, total_face_traffic_m3yr=float(routed),
                  exports_m3yr=dict(zip(['land_seepage', 'ocean', 'pond', 'channel'],
                                         map(float, losses))),
                  closure=float(abs(losses.sum()-total)/max(1., total)),
                  absolute_residual=float(np.abs(err).sum()/max(1., total)),
                  worst_node=float(np.max(np.abs(err)/np.maximum(1., net.source))))
    if (not np.isfinite(h).all() or h.min() < 0 or np.any(h > net.bed)
            or not np.isfinite(report['worst_node']) or report['worst_node'] > 1.e-5
            or report['absolute_residual'] > 1.e-8 or report['closure'] > 1.e-8):
        raise ArithmeticError(f'Groundwater trial failed its conservation checks {report}')
    return net.bed - h, seepage, report
