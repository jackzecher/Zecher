"""Observe bank support without changing widths, heights, routing or supply."""
import numpy as np
from terrain import YEAR, packed

OFFSETS = ('event_half_width', '1m', '5m', '20m')
QUANTILES = [.1, .5, .9, .99, 1.]


def stats(x):
    return np.quantile(x, QUANTILES) if len(x) else None


def same_cohort(tin, o, path):
    donors, knot, table = packed(path, o)
    src = np.repeat(donors, 3)
    t = np.tile([.25, .5, .75], len(donors))
    k = np.repeat(knot, 3)+(t >= .5)
    u = 2*t-(t >= .5).astype(float)

    def interp(key):
        return (1.-u)*table[key][k]+u*table[key][k+1]
    width = interp('rw')
    radii = np.ones((len(src),4))*[1.,1.,5.,20.]
    radii[:, 0] = width
    before, after = [tin.profiles(src, t, radii, use) for use in (False,True)]
    np.testing.assert_allclose(before.pos[:, 2],
                               (1.-t)*o.bed[src]+t*o.bed[o.rec[src]], atol=1.e-8, rtol=0.)
    datum = interp('rz')-before.pos[:, 2]
    report = dict(paired_stations=len(src), percentiles=np.array(QUANTILES)*100,
                  half_width_m=stats(width), old_datum_minus_bed_m=stats(datum),
                  station_move_m=stats(np.linalg.norm(after.pos[:, :2]-before.pos[:, :2], axis=1)),
                  stations_inside_new_face=int(np.sum(after.pos[:, 3])))
    for h, level in [('original', datum), ('raised10cm', .1*np.ones(len(src)))]:
        report[h] = {}

        def observe(p, index):
            z = p.pos[:, 2]+level
            gap = z[:, None]-p.end[:, index]
            exposed = gap.max(1) > .05
            accessible = p.high[:, index] <= z[:, None]+1.e-9
            open_bank = (accessible & (gap > .05)).any(1)
            return dict(exposed=exposed.sum(), both_sides=(gap.min(1) > .05).sum(),
                        exposed_without_intervening_crest=open_bank.sum(),
                        either_side_unenclosed=accessible.any(1).sum(),
                        both_sides_unenclosed=accessible.all(1).sum(),
                        worst_side_signed_gap_m=stats(gap.max(1))), exposed, open_bank, gap.max(1)
        for j, label in enumerate(OFFSETS):
            a, x, xa, old = observe(before, j)
            b, y, ya, new = observe(after, j)
            report[h][label] = dict(edge=a, planes=b, lost=(x & ~y).sum(), new=(y & ~x).sum(),
                                    open_lost=(xa & ~ya).sum(), open_new=(ya & ~xa).sum())
            if not j and h == 'original':
                actual = x
                if actual.sum() != {281115:4651, 321492:3954}[o.seed]:
                    raise AssertionError('support replay mismatch')

                def case(index):
                    return dict(donor=src[index], station=t[index], Q_m3s=o.Q[src[index]]/YEAR,
                                radius=width[index], original_gap_m=old[index], plane_gap_m=new[index],
                                original_xyz=before.pos[index,:3]-np.r_[o.origin, 0.],
                                new_xyz=after.pos[index,:3]-np.r_[o.origin, 0.],
                                new_side_rise_m=after.end[index,0]-after.pos[index,2],
                                new_max_rise_m=after.high[index,0]-after.pos[index,2])
                cases = {}
                for key, mask, priority in [('largest_original', x, old), ('highest_Q', x, o.Q[src]),
                                            ('largest_new', y & ~x, new), ('largest_remaining', y & x, new),
                                            ('largest_increase', y, new-old)]:
                    order = np.flatnonzero(mask)
                    cases[key] = [case(k) for k in order[np.argsort(-priority[order], kind='stable')[:3]]]
                report['cases'] = cases
    # Exact directional derivative at the edge. Extending it beyond a second
    # edge is deliberately an extrapolation whose failure rate is measured.
    grade = before.grade[:, 0]
    projected = grade*width[:, None]
    real = before.end[:, 0]-before.pos[:, 2, None]
    predict = (datum-projected.min(1)) > .05
    side_hit = (datum[:, None]-projected > .05) & (datum[:, None]-real > .05)
    no_break = before.breaks[:, 0] == 0
    one_plane = no_break.all(1)
    err = np.abs(projected-real)
    if np.max(err[no_break]) > 1.e-7:
        raise ArithmeticError('facet derivative mismatch')
    strict = (grade < -1.e-10).sum(1)
    report['decomposition'] = dict(
        predicted=predict.sum(), observed_and_predicted=(predict & actual).sum(),
        observed_same_side=side_hit.any(1).sum(),
        without_further_crossing=(side_hit & no_break).any(1).sum(),
        false_positive=(predict & ~actual).sum(), false_negative=(~predict & actual).sum(),
        stations_on_two_initial_faces=one_plane.sum(),
        disagreement_there=((predict != actual) & one_plane).sum(),
        max_side_error_on_initial_face_m=err[no_break].max(),
        by_downward_sides={str(k): dict(stations=(strict == k).sum(),
                             exposed=(actual & (strict == k)).sum()) for k in range(3)},
        exposed_by_fraction={str(f): (actual & (t == f)).sum() for f in (.25,.5,.75)},
        exposed_by_discharge={f'{q:g}': dict(stations=(o.Q[src] >= q*YEAR).sum(),
                            exposed=(actual & (o.Q[src] >= q*YEAR)).sum())
                              for q in (.008,.03,.15,.5,1.)})
    # The same local derivative at all three stations, up to roundoff.
    down = -grade.min(1).reshape(-1, 3)
    np.testing.assert_allclose(down[:, 1:], np.repeat(down[:, :1], 2, axis=1), atol=1.e-9, rtol=0.)
    return report, donors, down[:,0]


def emitters(o, donors, cross_grade):
    exposed_ring = o.dry.copy()
    touched = o.tri[~o.dry[o.tri].all(1)].ravel()
    exposed_ring[touched] = False
    good = exposed_ring[donors] & o.dry[o.rec[donors]]
    ids = np.flatnonzero(good)
    ids = ids[np.argsort(donors[ids], kind='stable')]
    i = donors[ids]
    j = o.rec[i]
    q = o.Q[i]/YEAR
    length = np.linalg.norm(o.xy[j]-o.xy[i], axis=1)
    slope = (o.bed[i]-o.bed[j])/length
    grade = cross_grade[ids]
    rng = np.random.default_rng([o.seed, 14, 44])
    pick = list(rng.choice(len(i), size=4, replace=False, p=length/length.sum()))
    low = (slope > 0.) & (slope < .02)
    if not low.any():
        raise ValueError('no eligible low-gradient donor')
    pick += [np.argmax(q), np.argmax(grade), np.argmax(grade*q), np.argmax(np.where(low, q, -1.))]
    names = ['draw1', 'draw2', 'draw3', 'draw4', 'peakQ', 'peakCross', 'peakProduct', 'lowSlope']
    return dict(eligible=len(i), length_km=length.sum()/1000., sites=[
        dict(label=names[k], donor=i[a], receiver=j[a], q=q[a], grade=slope[a],
             cross_grade=grade[a], xyz=np.r_[o.xy[i[a]]-o.origin, o.bed[i[a]]])
        for k, a in enumerate(pick)])


def changed_cohort(tin, o, graph, planes):
    """Fixed distances on both complete mapped ordinary networks after rerouting.

    Q times path length is additive when two paths share part of a fold.
    The unweighted station count therefore has different spatial support.
    """
    j = graph.a
    i = np.flatnonzero((graph.flow[:,0] >= .008*YEAR) & (~o.ocean) & (o.mode == 0)
                       & (~o.ocean[j]) & (o.mode[j] == 0))
    t = np.tile([.25,.5,.75], len(i))
    r = np.repeat(i, 3)
    radii = np.broadcast_to([1.,5.,20.], (len(r),3))
    p = tin.profiles(r, t, radii, planes)
    if planes:
        length = graph.length[i]
    else:
        length = np.linalg.norm(o.xy[j[i]]-o.xy[i], axis=1)
    weight = np.repeat(graph.flow[i,0]/YEAR*length/3., 3)
    result = dict(donors=len(i), discharge_length_m4s=weight.sum(),
                  fraction_on_faces=weight[p.pos[:,3] > 0].sum()/weight.sum())
    for k, offset in enumerate(OFFSETS[1:]):
        gap = p.pos[:,2]-p.end[:,k].min(1)
        opened = p.high[:,k].min(1) <= p.pos[:,2]+.1+1.e-9
        result[offset] = dict(weighted_exposure=weight[gap > .05].sum()/weight.sum(),
                              weighted_unenclosed_at_10cm=weight[opened].sum()/weight.sum())
    return result
