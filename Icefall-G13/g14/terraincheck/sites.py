"""Choose labelled sites without seeing a rendered image."""
import numpy as np
from scipy import ndimage as ndi

from terrain import AXES, MOUNTAINS, height_range, setback

CASES = ('summit', 'hollow', 'lowland', 'G13 cluster', 'F1 cluster')
SIDE = 51


def crop(a, rc, stride=1):
    r, c = rc
    h = SIDE//2
    return a[(r-h)*stride:(r+h+1)*stride, (c-h)*stride:(c+h+1)*stride]


def context(g):
    def count(a):
        return np.rint(ndi.uniform_filter(a.astype(float), SIDE) * SIDE**2).astype(int)
    return dict(height=g.z, span=height_range(g.z, SIDE),
                positive_60=count(g.z > 60)/SIDE**2,
                positive_2=count(g.z > 2)/SIDE**2,
                cuts=count(np.sum(g.cuts[:2] >= 60, axis=0) * g.high))


def pool(g, kind):
    full = setback(g.z.shape, SIDE//2)
    high = full & g.high
    if kind == 'summit':
        return np.argwhere(high & (g.lo >= 60))
    if kind == 'hollow':
        return np.argwhere(high[:, :, None] & (g.cuts[:2].transpose(1, 2, 0) >= 60))
    return np.argwhere(full & g.low if kind == 'lowland' else high)


def choose(g, ctx, kind, seed):
    rows = pool(g, kind)
    if not len(rows):
        return None
    rc = tuple(rows[:, :2].T)
    if kind in ('summit', 'hollow'):
        values = g.lo[rc] if kind == 'summit' else g.cuts[(rows[:, 2], *rc)]
        pick = np.argmin(abs(values - np.median(values)))
    elif kind == 'lowland':
        pick = np.random.Generator(np.random.PCG64(seed + 1300)).integers(len(rows))
    else:
        pick = np.argmax(ctx['cuts'][rc])
    return tuple(rows[pick])


def analogue(maps, stats, src, center, kind):
    keys = ('Haast',) if kind == 'lowland' else MOUNTAINS
    share = 'positive_2' if kind == 'lowland' else 'positive_60'
    best, match = np.inf, (None, None, None)
    for ref in keys:
        rows = pool(maps[ref], kind)
        if not len(rows):
            continue
        rc = tuple(rows[:, :2].T)
        losses = sum(((stats[ref][k][rc]-stats[src][k][center[:2]])/unit)**2
                     for k, unit in [('height', 200), ('span', 200), (share, .1)])
        j = np.argmin(losses)
        if losses[j] < best:
            best = losses[j]
            match = ref, tuple(rows[j]), float(best)
    return match


def records(maps, seeds, coord):
    stats = {k: context(g) for k, g in maps.items()}
    for seed in seeds:
        for kind in CASES:
            base, exp = f'G13-{seed}', f'F1-{seed}'
            source = exp if kind == 'F1 cluster' else base
            selected = choose(maps[source], stats[source], kind, seed)
            ref, obs, loss = (analogue(maps, stats, source, selected, kind)
                              if selected is not None else (None, None, None))
            for label, name, site in zip(('G13', 'F1', 'DSM'), (base, exp, ref),
                                         (selected, selected, obs)):
                row = dict(seed=seed, case=kind, selected=source, column=label, field=name,
                           loss=loss if label == 'DSM' else None)
                if site is not None:
                    rc = site[:2]
                    x, y = coord(name if name == ref else str(seed), *rc)
                    g = maps[name]
                    values, counts = np.unique(crop(g.z, rc), return_counts=True)
                    mode = np.argmax(counts)
                    row.update(mode_z=values[mode], mode_cells=counts[mode],
                               row=rc[0], col=rc[1], x_m=x, y_m=y,
                               **{k: v[rc] for k, v in stats[name].items()},
                               high=int(g.high[rc]), low=int(g.low[rc]), peak_m=g.lo[rc],
                               EW_m=g.cuts[0][rc], NS_m=g.cuts[1][rc],
                               axis=AXES[site[2]] if len(site) > 2 else None)
                yield row
