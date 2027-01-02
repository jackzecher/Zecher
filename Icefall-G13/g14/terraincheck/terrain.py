"""Open-label terrain observations only. No dependencies on the simulation."""
from dataclasses import dataclass
import numpy as np
from numba import njit
from scipy import ndimage as ndi
from scipy.signal import find_peaks

LEVELS = (30, 60, 120, 240)
AXES = ('EW', 'NS', 'SE', 'SW')
MOUNTAINS = ('Milford', 'Doubtful', 'Clinton')
SEEDS = (281115, 321492)


@njit
def _sweep(h, order, cols, edge_escape):
    """Descending superlevel filtration, elder summit as component root."""
    n = len(h)
    parent = np.full(n + 1, -1, np.int32)
    parent[n] = n  # artificial higher summit outside the observed frame
    drops = np.zeros(n)
    for i in order:
        if h[i] <= 0.0:
            break
        r, c = i // cols, i % cols
        edge = r == 0 or c == 0 or r == n//cols-1 or c == cols-1
        root = n if edge_escape and edge else i
        parent[i] = root
        for row in range(max(0, r-1), min(n//cols, r+2)):
            for col in range(max(0, c-1), min(cols, c+2)):
                t = row * cols + col
                if parent[t] == -1:
                    continue
                while parent[t] != t:
                    parent[t] = parent[parent[t]]
                    t = parent[t]
                if t == root:
                    continue
                if t == n or (root != n and
                              (h[t] > h[root] or (h[t] == h[root] and t < root))):
                    root, t = t, root
                drops[t] = h[t] - h[i]
                parent[t] = root
    for i in range(n):
        if parent[i] == i:
            drops[i] = h[i]  # connected only at the sea datum
    return drops


def prominence(z):
    h = np.asarray(z, float).ravel()
    order = np.argsort(-h, kind='stable').astype('i4')
    lo, hi = (_sweep(h, order, z.shape[1], e).reshape(z.shape) for e in (True, False))
    if (lo > hi).any():
        raise ValueError('frame bounds crossed')
    return lo, hi


def valley_cuts(z):
    """In order of increasing column, increasing row, SE, SW."""
    ids = np.arange(z.size).reshape(z.shape)
    h = z.ravel()
    result = np.zeros((4, z.size))
    for axis, rows in enumerate((ids, ids.T, ids, ids[:, ::-1])):
        # Use row/column scans on the first two axes and diagonals on the rest.
        dest = result[axis]
        lines = (rows.diagonal(k) for k in range(1-len(z), z.shape[1])) if axis >= 2 else rows
        for ix in lines:
            levels = h[ix]
            spans = np.flatnonzero(np.diff(np.r_[False, levels > 60, False]))
            for a, b in spans.reshape(-1, 2):
                if b-a < 3:
                    continue
                trough, props = find_peaks(-levels[a:b], prominence=0.)
                dest[ix[trough+a]] = props['prominences']
    return result.reshape((4,) + z.shape)


def setback(shape, cells):
    mask = np.zeros(shape, bool)
    mask[cells:shape[0]-cells, cells:shape[1]-cells] = True
    return mask


def lowland(z, dx):
    dy, du = np.gradient(z, dx)
    return (z >= 2) & (z <= 200) & (np.hypot(dy, du) < np.tan(np.radians(8.)))


def interiors(mask, eligible, dx):
    # Outside centers are too far away to change any registered indicator.
    d = ndi.distance_transform_edt(np.pad(mask, 1), sampling=dx)[1:-1, 1:-1]
    n = int((mask & eligible).sum())
    row = dict(lowland_cells=n, lowland_km2=n*(dx/1000.)**2)
    for radius in (120, 240, 480):
        kept = int(((d > radius) & eligible).sum())
        row[f'cells_{radius}'] = kept
        row[f'fraction_{radius}'] = kept/n if n else None
    return row


@dataclass
class Surface:
    z: np.ndarray
    high: np.ndarray
    low: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    cuts: np.ndarray


def observe(z, dx):
    if dx not in (20, 60) or z.shape != (23040//dx,)*2 or not np.isfinite(z).all() or z.min() < 0:
        raise ValueError('expected finite nonnegative 23.04 km square at 20 m or 60 m')
    interior = setback(z.shape, 960//dx)
    lo, hi = prominence(z)
    return Surface(z, interior & (z > 200), lowland(z, dx), lo, hi, valley_cuts(z))


def event_counts(g, level):
    yield 'summits_lower', g.lo >= level
    yield 'summits_upper', g.hi >= level
    for name, field in zip(AXES, g.cuts):
        yield name, field >= level


def rates(counts, exposure, dx):
    km = dx/1000
    def rate(n, size):
        return n/(exposure*size) if exposure else None
    rr = {k+'_per100km2': rate(counts[k], km**2/100)
          for k in ('summits_lower', 'summits_upper')}
    for i, k in enumerate(AXES):
        rr[k+'_per_km'] = rate(counts[k], km*(1 if i < 2 else np.sqrt(2)))
    rr['axial_per_km'] = rate(counts['EW'] + counts['NS'], 2*km)
    return rr


def summarize(g, dx):
    n = int(g.high.sum())
    for level in LEVELS:
        counts = {k: int((events & g.high).sum()) for k, events in event_counts(g, level)}
        heights = g.z[g.high & (g.lo >= level)]
        q = np.percentile(heights, [0, 25, 50, 75, 100]) if len(heights) else [None]*5
        yield dict(threshold_m=level, cells=n, area_km2=n*(dx/1000)**2, **counts,
                   **rates(counts, n, dx), **dict(zip(('min_z','q25_z','q50_z','q75_z','max_z'), q)))


def height_range(z, size):
    return ndi.maximum_filter(z, size) - ndi.minimum_filter(z, size)


def strata(g):
    v = np.column_stack([g.z[g.high]/250., height_range(g.z, 33)[g.high]/200.])
    keys, labels, n = np.unique(np.floor(v).astype(int), axis=0,
                                return_inverse=True, return_counts=True)
    tags = {tuple(k): i for i, k in enumerate(keys) if n[i] >= 50}
    return tags, labels, n


def condition(group, base):
    """For the common cells compare estimates standardized to G13 stratum area."""
    parts = {key: strata(g) for key, g in group.items()}
    common = sorted(set.intersection(*(set(x[0]) for x in parts.values())))
    base_i = [parts[base][0][k] for k in common]
    weights = parts[base][2][base_i].astype(float)
    if len(weights):
        weights /= weights.sum()
    for key, g in group.items():
        tags, labels, n = parts[key]
        which = [tags[k] for k in common]
        kept = n[which]
        for level in LEVELS:
            fractions = {}
            for e, events in event_counts(g, level):
                counts = np.bincount(labels[events[g.high]], minlength=len(n))[which]
                fractions[e] = weights @ (counts/kept)
            yield dict(base=base, field=key, threshold_m=level, bins=len(common),
                       retained_cells=kept.sum(), total_cells=n.sum(),
                       retained_fraction=kept.sum()/n.sum() if n.sum() else None,
                       **rates(fractions, int(bool(common)), 60))
