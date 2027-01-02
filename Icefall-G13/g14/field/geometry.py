"""Counterfactual event and mean hydraulic geometry at fixed native donor nodes."""
import numpy as np

from resistance import (LOW, MID, HIGH, N13, positive, solve_parabola,
                        friction_velocity, froude)


def discharge_at_bank(w, h, s, skew, d84):
    from sections import cross
    a, p = cross(w, h, skew)
    r = a/p
    u = r**(2/3)*np.sqrt(s)/N13 if d84 is None else friction_velocity(r, s, d84)
    return u*a


def invert_event(q, event, width, slope, skew, d84=None):
    """Uniform-flow bound. H and h vary, event width and skew remain fixed."""
    from sections import cross
    Q, E, W, S = positive(q, event, width, slope)
    skew = np.broadcast_to(np.asarray(skew, float), Q.shape)
    if d84 is not None:
        d84, = positive(d84)
    if np.any(E < Q) or not np.all(np.isfinite(skew) & (np.abs(skew) < .5)):
        raise ValueError('invalid event state')
    lo, hi = np.zeros_like(E), np.ones_like(E)
    for _ in range(32):
        short = discharge_at_bank(W, hi, S, skew, d84) < E
        if not short.any():
            break
        hi = np.where(short, 2*hi, hi)
    else:
        raise ArithmeticError('cannot bracket event depth')
    for _ in range(42):
        m = (hi+lo)*.5
        short = discharge_at_bank(W, m, S, skew, d84) < E
        lo, hi = np.where(short, m, lo), np.where(short, hi, m)
    hbank = hi
    u, top, capacity = solve_parabola(Q, S, W, hbank, skew, d84)
    if not np.all(np.isfinite(u)):
        raise ArithmeticError('event did not contain the mean state')
    h = hbank * (top/W)**2
    section_area, p = cross(top, h, skew*top/W)
    r = section_area/p
    normal = r**(2/3)*np.sqrt(S)/N13 if d84 is None else friction_velocity(r, S, d84)
    closure = np.max(np.abs(np.r_[normal*section_area/Q-1., capacity/E-1.]))
    return dict(H=hbank, h=h, W=top, U=u, R=r, relative_closure=closure)


def quantiles(values):
    return np.quantile(values, [.1, .5, .9]).tolist()


def event_check(Q, event, slope, width, H, h, skew, supply, texture):
    """Contrasts at native donors, without rerouting or reconstructing the terrain."""
    sections = {}
    ns = (.02 <= slope) & (slope <= .21)
    rc = (.08 <= slope) & (slope <= .21) & (.08 <= Q) & (Q <= 1.86)
    for name, mask in [('S02_21', ns), ('S08_21_Q', rc)]:
        if not mask.any():
            sections[name] = {'N': 0}
            continue
        q, e, s, w, hbank, hm, bend = [v[mask] for v in (Q, event, slope, width, H, h, skew)]
        w0 = w*np.sqrt(hm/hbank)
        u0 = q/(2/3*hm*w0)
        row = dict(N=len(q), event_over_mean=quantiles(e/q), original_mean_depth_m=quantiles(hm),
                   original_bank_depth_m=quantiles(hbank), original_crest_width_m=quantiles(w))
        scenarios = [('n043', None)]
        for kind, grain in [('supply', supply), ('export', texture)]:
            scenarios += [(kind+'_'+suffix, grain[mask]*r) for suffix, r in
                          [('low', LOW), ('mid', MID), ('high', HIGH)]]
        for label, d84 in scenarios:
            v = invert_event(q, e, w, s, bend, d84)
            cap = discharge_at_bank(w, hbank, s, bend, d84)
            fr = froude(v['U'], q/v['W'])
            result = dict(original_bank_fails_mean=int((cap<q).sum()),
                          original_bank_fails_event_gt_1ppm=int((cap<e*(1-1e-6)).sum()),
                          maximum_relative_Q_error=v['relative_closure'],
                          H_over_original=quantiles(v['H']/hbank),
                          h_over_original=quantiles(v['h']/hm),
                          mean_depth_change_m=quantiles(v['h']-hm),
                          U_over_original=quantiles(v['U']/u0), U_mps=quantiles(v['U']),
                          Fr=quantiles(fr), Fr_gt1=int((fr>1).sum()))
            if d84 is not None:
                result.update(R_D84=quantiles(v['R']/d84),
                              R_D84_lt_0p1=int((v['R'] < .1*d84).sum()),
                              R_D84_gt_30=int((v['R'] > 30*d84).sum()),
                              D84_exceeds_top_width=int((v['W'] < d84).sum()))
            else:
                result['max_h_relative_diff'] = np.abs(v['h']/hm-1).max()
                result['max_H_relative_diff'] = np.abs(v['H']/hbank-1).max()
            row[label] = result
        sections[name] = row
    return sections
