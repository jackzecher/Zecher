"""G13 read-only adapter. Distances are horizontal distances along the packed axis."""
from pathlib import Path
import sys
import numpy as np

from resistance import froude, solve_parabola
from geometry import event_check

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'g14'/'flow'))
from survey import load


def grain_image(h, data):
    offset = 0
    for field in h['fields']:
        n = int(np.prod(field['shape']))
        if field['name'] == 'g0':
            if field['enc'] != 'd8' or field['shape'] != [1280, 1280]:
                raise ValueError('expected original G13 grain plane')
            pixels = np.frombuffer(data, np.uint8, n, offset).reshape(field['shape'])
            return pixels.cumsum(axis=0, dtype=np.uint8).cumsum(axis=1, dtype=np.uint8)
        offset += n*{'d8': 1, 'd16': 2, 'f4': 4}[field['enc']]
    raise KeyError('missing texture g0')


def grains(pixels, x, y):
    """Bilinear interpolation of the stored log-size, with edge replication."""
    a = np.clip(x/20-.5, 0, pixels.shape[1]-1)
    b = np.clip(y/20-.5, 0, pixels.shape[0]-1)
    i, j = a.astype(int), b.astype(int)
    r, t = a-i, b-j
    k = np.minimum(i+1, pixels.shape[1]-1)
    m = np.minimum(j+1, pixels.shape[0]-1)
    encoded = (1-t)*((1-r)*pixels[j, i]+r*pixels[j, k]) + t*((1-r)*pixels[m, i]+r*pixels[m, k])
    return np.exp2(encoded*(14/255) - 13)


def native_state(a, h, raw, seed, pixels):
    """Map packed edge donors to saved native links and recompute the Dlow proxy."""
    from scipy.spatial import cKDTree
    donors = np.concatenate([np.arange(first, stop-1, 2) for first, stop, _ in h['rivers']])
    ids = np.r_[donors, donors+2]
    with np.load(raw, allow_pickle=False) as v:
        if int(v['seed']) != seed or v['t'] != 0:
            raise ValueError('incorrect state')
        xy = v['xy'] - np.asarray(h['origin'])
        dist, nodes = cKDTree(xy).query(np.c_[a['rx'][ids], a['ry'][ids]], workers=1)
        del xy
        src, dst = np.split(nodes, 2)
        rec, order = v['l_rec'], v['l_ord']
        discharge = v['l_Q'][src]/3.156e7
        if (dist.max() > .005 or not np.array_equal(rec[src], dst)
                or not np.allclose(discharge, a['rq'][donors], rtol=2e-7, atol=1e-10)):
            raise ValueError('source-state geometry or discharge mismatch')
        ocean, mode = v['l_ocean'], v['l_mode']
        ordinary = (mode == 0) & (ocean == 0)
        pair = ordinary[src] & ordinary[dst]
        wet = np.maximum(v['f_bed'], v['l_w'])
        length = v['l_len']
        slope = np.divide(wet-wet[rec], length, where=length>0, out=np.zeros_like(wet))
        area = v['area']*(ocean == 0)
        total = area*np.clip(slope, 0, 1.5)
        # land.cpp accum() traverses the stored receiver-first order in reverse.
        for i in order[::-1]:
            j = rec[i]
            if i != j:
                area[j] += area[i]
                total[j] += total[i]
        mean = total[src]/area[src]
        calibre = np.exp(np.interp(mean, [.38, .83, .95], np.log([.03, .3, .5])))
        # Cross-check the exact donor section equation before any width averaging.
        use = donors[pair]
        control = np.maximum(.00025, slope[src[pair]])
        u, w, cap = solve_parabola(a['rq'][use], control, 2*a['rw'][use],
                                   a['rbank'][use], a['rbend'][use])
        width = 2*a['rw'][use]*np.sqrt(a['rmean'][use]/a['rbank'][use])
        velocity = a['rq'][use]/(width*a['rmean'][use]*2/3)
        texture = grains(pixels, a['rx'][use], a['ry'][use])
        event = (discharge + 3*v['l_Qfast'][src]/3.156e7)[pair]
        if not np.allclose(2*a['rw'][use], 3.8*np.sqrt(event), atol=1e-6, rtol=2e-7):
            raise ValueError('event width mismatch')
        scenarios = event_check(discharge[pair], event, slope[src[pair]], 2*a['rw'][use],
                                a['rbank'][use], a['rmean'][use], a['rbend'][use],
                                calibre[pair], texture)
        qerr = np.abs(a['rq'][donors]/discharge-1)
        report = {
            'event_check': scenarios, 'native_links': len(donors), 'ordinary_links': int(pair.sum()),
            'max_match_m': dist.max(), 'max_relative_Q_difference': qerr.max(),
            'fixed_bank_n043_capacity_undershoot_gt_1ppm': int((cap < a['rq'][use]*(1-1e-6)).sum()),
            'fixed_bank_n043_finite_replay': int(np.isfinite(u).sum()),
            'fixed_bank_n043_max_relative_difference_U': np.nanmax(np.abs(u/velocity-1)),
            'fixed_bank_n043_max_relative_difference_W': np.nanmax(np.abs(w/width-1)),
        }
    channel = np.zeros(len(a['rx']), bool)
    d50 = np.full(len(channel), np.nan)
    for idx in [donors, donors+1]:
        channel[idx], d50[idx] = pair, calibre
    return channel, d50, report


def profiles(html, seed, cache, raw=None):
    """Control station vertex values and donor-held interval data, in SI."""
    h, data, a = load(html, seed, cache)
    pixels = grain_image(h, data)
    del data
    links = np.array(h['rivers'])
    end = links[:, 1]-1
    if (links[0, 0] != 0 or links[-1, 1] != len(a['rx'])
            or (links[1:, 0] != links[:-1, 1]).any()
            or ((end-links[:, 0]) % 2 != 0).any()):
        raise ValueError('expected paired G13 chain segments')
    p = a['ctlOffset'].astype(int)
    if (p[0] != 0 or p[-1] != len(a['ctlArea'])-1 or (np.diff(p) <= 0).any()
            or not np.array_equal(p, a['ctlOffset'])):
        raise ValueError('invalid spacing table')
    s = np.arange(p[-1]+1)
    seg = np.repeat(np.arange(len(p)-1), np.diff(p))
    keep = np.ones(len(p), bool)
    keep[end] = False
    valid = keep[seg]
    length = np.hypot(np.diff(a['rx']), np.diff(a['ry']))
    dx = (length/np.diff(p))[seg]
    if (dx[valid] <= 0).any() or dx[valid].max() > 1.000001:
        raise ValueError('expected up to 1 m plan spacing')
    q, area = a['rq'][seg], a['ctlArea']
    if (q[valid] <= 0).any() or (area <= 0).any():
        raise ValueError('nonpositive discharge or tabulated area')
    def field(name):
        return np.interp(s, p, a[name])
    mean, hbank, width = field('rmean'), field('rbank'), 2*field('rw')
    if (np.any(mean <= 0) or np.any(mean > hbank+1e-6)
            or np.any(width <= 0) or np.any(a['ctlRise'] < -1e-6)):
        raise ValueError('invalid ideal parabola')
    top = width*np.sqrt(mean/hbank)
    stage = mean + a['ctlRise']
    nominal = top*mean*(2/3)
    effective_top = width*np.sqrt(np.minimum(stage/hbank, 1))
    grains_m = grains(pixels, field('rx'), field('ry'))
    ordinary = valid.copy()
    d50_formation = None
    report = {}
    if raw is not None:
        base, d50, report = native_state(a, h, raw, seed, pixels)
        ordinary &= base[seg]
        d50_formation = d50[seg]
    report.update({'chains': len(links), 'length_m': dx[valid].sum(),
                   'retained_m': dx[ordinary].sum(), 'n_subsegments': int(ordinary.sum()),
                   'max_dx_m': dx[ordinary].max(), 'max_ctl_area_m2': area.max(),
                   'min_ctl_area_m2': area.min()})
    knots = np.zeros(len(s), bool)
    for i, stop, _ in links:
        knots[p[i:stop:2]] = True
    z = field('rz')
    return dict(knots=knots, valid=ordinary, dx=dx, Q=q, W=effective_top, bankW=width, bankH=hbank,
                skew=field('rbend'), A=area, W0=top, A0=nominal, bed=z-mean, z=z,
                eta=z+a['ctlRise'], grain=grains_m, donor=d50_formation, over=stage > hbank,
                report=report)


def mid(v):
    return .5*(v[:-1]+v[1:])


def windows(track, keep, length, offset=0):
    """Equal horizontal windows wholly inside continuous valid chains."""
    if not (length > 0 and 0 <= offset < length):
        raise ValueError('bad window spacing')
    start, stop = np.flatnonzero(np.diff(np.r_[False, keep, False])).reshape(-1, 2).T
    counts = np.maximum(0, np.floor((track[stop]-track[start]-offset)/length).astype(int))
    positions = np.arange(counts.sum()) - np.repeat(counts.cumsum()-counts, counts)
    x0 = np.repeat(track[start]+offset, counts)+positions*length
    return x0, x0+length


def roughness(z):
    """RMS residual about a fitted line on equally spaced profiles, one per row."""
    x = np.arange(z.shape[1], dtype=float)-(z.shape[1]-1)*.5
    centered = z-z.mean(1, keepdims=True)
    slope = (centered @ x)/(x @ x)
    return np.sqrt(np.mean((centered-slope[:, None]*x)**2, axis=1))


def aggregate(t, length, offset=0, bounds=None):
    """Integrate linearly sampled cross-section area over each disjoint window.

    For constant donor discharge per control interval, travel time is exactly
    the integral of A(x)/Q. Interval averages use exact partial end integrals.
    """
    valid = t['valid']
    dx = np.where(valid, t['dx'], 1.)
    x = np.r_[0., dx.cumsum()]
    lo, hi = windows(x, valid, length, offset) if bounds is None else bounds
    if not np.allclose(hi-lo, length, rtol=0, atol=1e-8):
        raise ValueError('unexpected support')
    a = np.searchsorted(x, lo, side='right')-1
    b = np.searchsorted(x, hi, side='left')-1
    gaps = np.r_[0, np.cumsum(~valid)]
    if np.any(gaps[b+1] != gaps[a]):
        raise ValueError('window touches invalid segments')
    def average(v, divisor=1.):
        # Include only retained intervals. Hidden lengths do not enter integrals.
        v0 = np.where(valid, v[:-1], 0.)
        v1 = np.where(valid, v[1:], 0.)
        if not np.isscalar(divisor):
            divisor = np.where(valid, divisor, 1.)
        v0, v1 = v0/divisor, v1/divisor
        F = np.r_[0., (.5*(v0+v1)*dx).cumsum()]
        def integral(j, point):
            r = point-x[j]
            return F[j] + r*(v0[j] + .5*r/dx[j]*(v1[j]-v0[j]))
        return (integral(b, hi)-integral(a, lo))/length
    def piecewise(v):
        F = np.r_[0., np.where(valid, v*dx, 0.).cumsum()]
        return (np.interp(hi, x, F)-np.interp(lo, x, F))/length
    def drop(v):
        return (np.interp(lo, x, v)-np.interp(hi, x, v))/length
    Q = t['Q']
    high = np.array([np.max(Q[i:j+1]) for i, j in zip(a, b)])
    low = np.array([np.min(Q[i:j+1]) for i, j in zip(a, b)])
    # Without flow exchange or dispersion, passive travel follows harmonic speed.
    U, U0 = 1/average(t['A'], Q), 1/average(t['A0'], Q)
    W, W0 = average(t['W']), average(t['W0'])
    u_local = Q/mid(t['A'])
    fr_local = froude(u_local, Q/mid(t['W']))
    stations = lo[:, None]+np.arange(length+1)
    z = np.interp(stations.ravel(), x, t['bed']).reshape(stations.shape)
    knots = x[t['knots']]
    count = np.searchsorted(knots, hi, 'left')-np.searchsorted(knots, lo, 'right')
    out = dict(x0=lo, n_knots=count, S=drop(t['bed']), surface=drop(t['eta']), datum=drop(t['z']),
               Q=piecewise(Q), hi=high, lo=low, W=W, U=U, U0=U0, W0=W0,
               Wbank=average(t['bankW']), H=average(t['bankH']), skew=average(t['skew']),
               capA=average(2/3*t['bankW']*t['bankH']),
               sigma=roughness(z), d50=np.exp(average(np.log(t['grain']))),
               local_super=piecewise(fr_local > 1), average_velocity=piecewise(u_local),
               mean_area=average(t['A']))
    if t['donor'] is not None:
        out['supply'] = np.exp(piecewise(np.log(t['donor'])))
    return out


def matched(t, large, select):
    """Identical 80 m reaches divided into exact 40 m and 20 m subreaches."""
    start = large['x0'][select]
    if not start.size:
        return {'N': 0}
    result = {'N': len(start)}
    for length in (20, 40, 80):
        n = 80 // length
        lo = (start[:, None] + np.arange(n)*length).ravel()
        a = aggregate(t, length, bounds=(lo, lo+length))
        total = (length/a['U']).reshape(-1, n).sum(1)
        result[str(length)] = {
            'Fr_gt1_pct': 100*np.mean(froude(a['U'], a['Q']/a['W']) > 1),
            'max_relative_time_error': np.max(np.abs(total*large['U'][select]/80-1)),
            'median_U': np.median(a['U']),
        }
    return result
