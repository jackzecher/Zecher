"""Where can no water level both carry the assigned flow and stay between the banks? Read only.

Diagnostic only. Its locations must not become a list of places to edit.
Sections are the registered sample of banks.py: 20,000 positions drawn by channel length, so a share of sections is a share of length.
The bed is the viewer's own, stones included, out to three nominal half-widths. For each section, relative to the clear-water level:
  need    lowest level whose conveyance, sum of depth^(5/3) inside the nominal banks, equals that of the clear design section (G13's rule)
  spill   lower of the two side crests, each the highest bed between 1 and 2 half-widths. Above it, water leaves that side
  works   need <= spill + 5 cm, the exposed-edge tolerance used in every earlier report
  works at or above clear-water level    also spill >= -5 cm, because the solver never goes below that level
Two checks are more generous. "wide" also counts conveyance over ground outside the banks that is connected and below the crests.
"far crest" looks for the crest out to 3 half-widths. A section that fails both is called robust.
Standing water: where water is drawn beyond the banks and outside every channel, out to 3 half-widths, the river is in or beside a lake or the sea.
Missing banks are normal there, so these sections are counted apart. Channel water is only drawn inside a channel, so drawn water elsewhere is standing.
Joining channel: on the side with the lower crest, ground between 1.2 and 2 half-widths belongs to another channel, or to a bend of the same one. Water that
leaves there enters a river. These are counted apart as well. What remains is a side that is open to dry ground.
Beside: the lowest bed within 2 half-widths lies outside the nominal banks, so the channel sits next to the low ground.
"Carries" in the level tables means at least 90% of the flow, as in flow.py. "Stays" allows 5 cm over the lower crest.
Conveyance compares sections at equal slope and roughness. It knows nothing of backwater, and sections are not joined into a profile.

Run:  python feasible.py OUTPUT_STEM STATE.npz SAME_BED_OLD_LEVELS.html SAME_BED_NEW_LEVELS.html SEED
Writes OUTPUT_STEM.json and OUTPUT_STEM.csv.gz. The latter has every failing section and 1,000 random working ones, with positions.
"""
import csv, gzip, hashlib, io, json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import banks
from banks import survey, held, trace

N, RNG, GAP, FINE = banks.N, banks.RNG, banks.GAP, 120
KEYS = ('rx', 'ry', 'rz', 'rw', 'rq', 'rbank', 'rmean', 'rbend', 'ctlOffset', 'ctlRise')


def digest(path):
    with open(path, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def carried(u, bed, mean, bank, level, crest):
    """Share of the clear section's conveyance at `level`, inside the nominal banks and over all connected ground below the crest."""
    du = u[1] - u[0]; inner = np.abs(u) <= 1 + 1e-9; e = np.ones(inner.sum()); e[[0, -1]] = .5
    want = (np.maximum(0, mean[:, None] - bank[:, None] * u[inner] ** 2) ** (5 / 3) * e).sum(1)
    k = np.maximum(0, level[:, None] - bed) ** (5 / 3); inside = (k[:, inner] * e).sum(1)
    right, left = (u > 1 + 1e-9) & (u <= crest + 1e-9), (u < -1 - 1e-9) & (u >= -crest - 1e-9)
    add = lambda c: (c * np.cumprod(c > 0, 1)).sum(1)                       # outward from the bank to the first dry sample
    return inside / want, (inside + add(k[:, right]) + add(k[:, left][:, ::-1])) / want


def wide_need(u, bed, mean, bank, crest):
    """Lowest level that carries the flow when connected ground outside the banks helps."""
    lo, hi = bed.min(1), np.maximum(0, bed.max(1)) + 8
    for _ in range(45):
        mid = .5 * (lo + hi); short = carried(u, bed, mean, bank, mid, crest)[1] < 1
        lo, hi = np.where(short, mid, lo), np.where(short, hi, mid)
    return hi


def selftest():
    u = np.linspace(-3, 3, 2 * FINE + 1); mean, bank = np.array([.2]), np.array([.35]); own = bank * u ** 2 - mean
    for name, side, expect in (('channel with level ground at its banks', np.full_like(u, bank[0] - mean[0]), True), ('channel perched on a ridge', bank[0] - mean[0] - .6 * np.maximum(0, np.abs(u) - 1), True),
                               ('bank missing on one side', np.where(u > 0, -.3, .15), False)):
        bed = np.where(np.abs(u) <= 1, np.minimum(own, side), side)[None]; need, spill = held(u, bed, mean, bank, 2.)   # the viewer's floor is the lower of ground and design
        assert (not expect or abs(need[0]) < 1e-6) and (need[0] <= spill[0] + GAP) == expect, (name, need, spill)
        assert abs(carried(u, bed, mean, bank, need, 2.)[0][0] - 1) < 1e-9 and wide_need(u, bed, mean, bank, 2.)[0] <= need[0] + 1e-9
    return 'level ground, ridge and missing bank pass'


def sections(A, rivers):
    seg = np.array([(i, a, e, c) for a, e, c in rivers for i in range(a, e - 1)]); i, a, e, c = seg.T
    dx, dy = A['rx'][i + 1] - A['rx'][i], A['ry'][i + 1] - A['ry'][i]; d = np.hypot(dx, dy); edge = np.r_[0, np.cumsum(d)]
    pos = np.random.default_rng(RNG).uniform(0, edge[-1], N); k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1); t = np.minimum(1, (pos - edge[k]) / d[k])
    along = np.zeros(len(A['rx'])); turn = np.zeros(len(A['rx'])); near = np.full(len(A['rx']), np.inf)
    joins = np.unique([c for _, _, c in rivers if c >= 0])
    for s, f, c in rivers:
        n = np.arange(s, f); along[n] = np.r_[0, np.cumsum(np.hypot(np.diff(A['rx'][n]), np.diff(A['ry'][n])))]
        h = np.arctan2(np.diff(A['ry'][n]), np.diff(A['rx'][n])); turn[n[1:-1]] = np.degrees(np.abs((np.diff(h) + np.pi) % (2 * np.pi) - np.pi))
        at = along[n[np.isin(n, joins)]]; at = np.r_[at, along[f - 1]] if c >= 0 else at                 # distance along this reach to a junction on it
        if len(at): near[n] = np.abs(along[n][:, None] - at).min(1)
    i, d, dx, dy = i[k], d[k], dx[k], dy[k]; L = lambda q: A[q][i] + t * (A[q][i + 1] - A[q][i])
    return dict(i=i, t=t, x=L('rx'), y=L('ry'), tx=dx / d, ty=dy / d, rz=L('rz'), w=L('rw'), q=A['rq'][i], mean=L('rmean'), bank=L('rbank'),
                bend=np.where(t < .5, turn[i], turn[i + 1]), grade=(A['rz'][i] - A['rz'][i + 1]) / d, junction=np.where(t < .5, near[i], near[i + 1]))


def level(A, s):
    o = A['ctlOffset'][s['i']].astype(int); n = A['ctlOffset'][s['i'] + 1].astype(int) - o; j = np.minimum(n - 1, np.floor(s['t'] * n).astype(int)); f = s['t'] * n - j
    return (1 - f) * A['ctlRise'][o + j] + f * A['ctlRise'][o + j + 1]


def joins(side, bed, u):
    """Another channel on the side whose crest is the lower one."""
    crest = np.stack((bed[:, (u >= 1 - 1e-9) & (u <= 2 + 1e-9)].max(1), bed[:, (u <= -1 + 1e-9) & (u >= -2 - 1e-9)].max(1)), 1)
    return side[np.arange(len(side)), crest.argmin(1)]


def footprint(line):
    """Is a point inside any channel? Nearest axis points are searched per width class, so a small channel cannot hide a wide one beside it."""
    from scipy.spatial import cKDTree
    k = np.round(np.log2(line[:, 2]) * 2).astype(int); trees = [(cKDTree(line[k == j, :2]), line[k == j, 2]) for j in np.unique(k)]
    def inside(xy, scale, extra):
        hit = np.zeros(len(xy), bool)
        for t, w in trees:
            d, m = t.query(xy); hit |= d <= scale * w[m] + extra
        return hit
    return inside


def main(stem, state, old, new, seed):
    rep = dict(seed=seed, selftest=selftest(), rng=RNG, sections=N, identity=dict(state_sha256=digest(state), old_levels_viewer_sha256=digest(old), new_levels_viewer_sha256=digest(new))); got = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        for name, viewer in (('old', old), ('new', new)):
            p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True); p.set_default_timeout(600000)
            p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
            p.goto(Path(viewer).resolve().as_uri()); p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            A = {k: np.array(v, float) for k, v in p.evaluate("k=>Object.fromEntries(k.map(k=>[k,Array.from(ISL.D.A[k])]))", list(KEYS)).items()}
            s = sections(A, p.evaluate('()=>ISL.D.h.rivers')); u = np.linspace(-3, 3, 2 * 3 * FINE // 2 + 1)
            P = lambda off: np.stack((s['x'][:, None] - s['ty'][:, None] * off, s['y'][:, None] + s['tx'][:, None] * off), -1)
            xy = P(s['w'][:, None] * u); v = np.concatenate([survey(p, xy[j:j + 1000]) for j in range(0, N, 1000)]); got[name] = dict(s=s, bed=v[..., 0] - s['rz'][:, None], ground=v[..., 2] - s['rz'][:, None], level=level(A, s))
            if name == 'new':
                from scipy.spatial import cKDTree
                own = np.array([q for a, e, _ in p.evaluate('()=>ISL.D.h.rivers') for q in range(a, e - 1)]); f = np.linspace(0, 1, 9)
                line = np.stack([(A[q][own, None] + f * (A[q][own + 1] - A[q][own])[:, None]).ravel() for q in ('rx', 'ry', 'rw')], 1); near = cKDTree(line[:, :2])
                inside_any = footprint(line); side = np.flatnonzero(np.abs(u) >= 1.2 - 1e-9)[::6]; at_ = xy[:, side].reshape(-1, 2); clear = ~inside_any(at_, 1.1, .1).reshape(N, -1)
                other = inside_any(at_, 1., 0.).reshape(N, -1) & (np.abs(u[side]) <= 2 + 1e-9); got['joining_side'] = np.stack((other[:, u[side] > 0].any(1), other[:, u[side] < 0].any(1)), 1)
                got['standing'] = (clear & (v[:, side, 1] - v[:, side, 0] > .004)).any(1)
                S, bed, u_ = got['new']['s'], got['new']['bed'], u
                need, spill = held(u_, bed, S['mean'], S['bank'], 2.); bad = (need > spill + GAP) & ~got['standing'] & ~joins(got['joining_side'], got['new']['bed'], u_); pick = np.random.default_rng(1).choice(np.flatnonzero(bad), min(300, int(bad.sum())), replace=False)
                lat0, plan, h = 14, [0, 0, 0], .25                            # does water at the needed level, following gravity, get 5 m clear of every channel?
                for q in pick:
                    la = np.arange(-S['w'][q] - lat0, S['w'][q] + lat0 + h / 2, h); lo = np.arange(-5, 30 + h / 2, h); lo, la = np.meshgrid(lo, la, indexing='ij')
                    Q = np.stack((S['x'][q] + S['tx'][q] * lo - S['ty'][q] * la, S['y'][q] + S['ty'][q] * lo + S['tx'][q] * la), -1); z = survey(p, Q)[..., 0] - S['rz'][q]
                    dist, m = near.query(Q.reshape(-1, 2)); out_by = (dist - line[m, 2]).reshape(z.shape); wet = out_by <= 0; r0 = int(round(5 / h)); row = np.flatnonzero(wet[r0]); way = set()
                    for e_, st in (((row.min(), -1), (row.max(), 1)) if len(row) else ()):
                        if 0 <= e_ + st < z.shape[1] and z[r0, e_ + st] < need[q] - GAP: way.add(trace(np.where(wet, np.minimum(z, need[q]), z), wet, out_by > 5, (r0, e_ + st), need[q]))
                    plan[0 if 2 in way else 1 if 1 in way else 2] += 1
                rep['plan_check_of_failing_sections'] = dict(sites=len(pick), water_gets_5m_clear_of_channels=plan[0], only_returns_to_a_channel=plan[1], held_or_unresolved=plan[2])
            p.close()
        rep['browser'] = b.version; b.close()
    a, n = got['old'], got['new']; s = n['s']; u = np.linspace(-3, 3, 3 * FINE + 1); bed = n['bed']
    assert all(np.array_equal(a['s'][k], s[k]) for k in s), 'the two viewers have different channels'
    rep['largest_bed_difference_between_viewers_m'] = float(np.abs(a['bed'] - bed).max())
    need, spill = held(u, bed, s['mean'], s['bank'], 2.); far = held(u, bed, s['mean'], s['bank'], 3.)[1]; wide = wide_need(u, bed, s['mean'], s['bank'], 2.)
    inside, all_ = carried(u, bed, s['mean'], s['bank'], spill + GAP, 2.)
    check = carried(u, bed, s['mean'], s['bank'], need, 2.)[0]; half = held(u[::2], bed[:, ::2], s['mean'], s['bank'], 2.)
    works, above = need <= spill + GAP, (need <= spill + GAP) & (spill >= -GAP); robust = (need > spill + GAP) & (wide > spill + GAP) & (need > far + GAP)
    pc = lambda v: [round(float(z), 3) for z in np.percentile(v, [5, 50, 95, 100])] if len(v) else None
    standing = got['standing']; inner, two = np.abs(u) <= 1 + 1e-9, np.abs(u) <= 2 + 1e-9; drop = bed[:, inner].min(1) - bed[:, two & ~inner].min(1); beside = drop > 0
    clean = np.where(inner, np.minimum(n['ground'], s['bank'][:, None] * u ** 2 - s['mean'][:, None]), n['ground']); bare = held(u, clean, s['mean'], s['bank'], 2.)
    q = s['q']; R = lambda m: dict(length_pct=round(100 * float(m.mean()), 2), flow_weighted_length_pct=round(100 * float(q[m].sum() / q.sum()), 2))
    bad = ~works
    rep['answer'] = dict(some_level_works=R(works), some_level_at_or_above_clear_water_works=R(above), only_a_lower_level_works=R(works & ~above), no_level_works=R(bad), no_level_works_even_with_both_generous_checks=R(robust),
                         no_level_works_by_tolerance={f'{g:g}_m': R(need > spill + g) for g in (0, .01, .05, .1)}, rescued_by_wide=R(bad & (wide <= spill + GAP)), rescued_by_far_crest=R(bad & (need <= far + GAP)), no_level_works_without_stones=R(bare[0] > bare[1] + GAP))
    join = joins(got['joining_side'], bed, u) & ~standing; water = standing | join; dry = bad & ~water
    rep['kinds_of_failure'] = dict(all_sections_in_or_beside_standing_water=R(standing), failing_there=R(bad & standing), all_sections_with_a_joining_channel_on_the_lower_side=R(join), failing_beside_it=R(bad & join), failing_elsewhere=R(dry), failing_elsewhere_robust=R(dry & robust), failing_elsewhere_beside_low_ground=R(dry & beside),
                                       share_beside_low_ground_pct=dict(failing_elsewhere=round(100 * float(beside[dry].mean()), 1), working_elsewhere=round(100 * float(beside[works & ~water].mean()), 1)),
                                       low_ground_below_channel_bed_m_5_50_95_100=dict(failing_elsewhere=pc(drop[dry]), working_elsewhere=pc(drop[works & ~water])))
    rep['failing_sections'] = dict(count=int(bad.sum()), height_short_m_5_50_95_100=pc((need - spill)[bad]), share_of_flow_carried_at_crest_plus_5cm_5_50_95_100=pc(inside[bad]), the_same_using_connected_ground=pc(all_[bad]), mean_flow_m3s_5_50_95_100=pc(q[bad]))
    for name, lev in (('old_levels', a['level']), ('new_levels', n['level'])):
        part = carried(u, bed, s['mean'], s['bank'], lev, 2.)[0]; carries, stays = part >= .9, lev <= spill + GAP
        rep[name] = dict(share_of_flow_carried_1_5_50=[round(float(z), 3) for z in np.percentile(part, [1, 5, 50])], all=dict(carries_and_stays=R(carries & stays), under_90_pct_of_flow=R(~carries), over_the_crest=R(~stays)))
        for g, m in (('where_a_level_works', works), ('where_none_works', bad)): rep[name][g] = {k: R(m & c) for k, c in (('carries_and_stays', carries & stays), ('carries_but_spills', carries & ~stays), ('short_but_stays', ~carries & stays), ('short_and_spills', ~carries & ~stays))}
    rep['numerical_error'] = dict(largest_relative_conveyance_residual=float(np.abs(check - 1).max()), need_change_at_half_the_samples_m_50_95_100=[round(float(z), 4) for z in np.percentile(np.abs(half[0] - need), [50, 95, 100])],
                                  crest_change_m_50_95_100=[round(float(z), 4) for z in np.percentile(np.abs(half[1] - spill), [50, 95, 100])], verdict_changes_pct=round(100 * float(((half[0] <= half[1] + GAP) != works).mean()), 3))
    at = lambda v: np.array([np.interp(v, u, g) for g in n['ground']]); cross = np.abs(at(3.) - at(-3.)) / (6 * s['w']); rep['strata'] = {}
    for name, v, cuts in (('ground_slope_across_the_channel', cross, (.05, .1, .2, .4)), ('turn_at_nearest_knot_deg', s['bend'], (10, 30, 60)), ('grade_along_the_channel', s['grade'], (.005, .02, .05, .1, .2)), ('mean_flow_m3s', q, (.01, .03, .1, .3)), ('distance_to_nearest_junction_m', s['junction'], (5, 20, 100, 500))):
        b_ = np.digitize(v, cuts); names = [f'under {cuts[0]:g}'] + [f'{x:g} to {y:g}' for x, y in zip(cuts, cuts[1:])] + [f'{cuts[-1]:g} and over']
        rep['strata'][name] = {z: dict(length_pct=round(100 * float((b_ == j).mean()), 2), no_level_works_pct=round(100 * float(bad[b_ == j].mean()), 2), open_to_dry_ground_pct=round(100 * float(dry[b_ == j].sum() / max(1, (~water[b_ == j]).sum())), 2), robust_pct=round(100 * float(robust[b_ == j].mean()), 2)) for j, z in enumerate(names) if (b_ == j).sum() >= 50}
    c_, g_ = np.digitize(cross, (.1,)), np.digitize(s['grade'], (.2,))
    rep['slope_across_and_grade'] = {f'{"across 0.1 and over" if a_ else "across under 0.1"}, {"grade 0.2 and over" if b_ else "grade under 0.2"}': dict(length_pct=round(100 * float(((c_ == a_) & (g_ == b_)).mean()), 2), open_to_dry_ground_pct=round(100 * float((dry & (c_ == a_) & (g_ == b_)).sum() / max(1, (~water & (c_ == a_) & (g_ == b_)).sum())), 2)) for a_ in (0, 1) for b_ in (0, 1)}
    worst = np.argsort(-np.where(water, -9, need - spill))[:10]
    rep['worst'] = [dict(i=int(s['i'][k]), t=round(float(s['t'][k]), 5), x=round(float(s['x'][k]), 2), y=round(float(s['y'][k]), 2), mean_flow_m3s=round(float(q[k]), 4), height_short_m=round(float(need[k] - spill[k]), 3), flow_share_at_crest=round(float(inside[k]), 3)) for k in worst]
    keep = np.sort(np.r_[np.flatnonzero(bad), np.random.default_rng(2).choice(np.flatnonzero(works), 1000, replace=False)]); text = io.StringIO(); c = csv.writer(text, lineterminator='\n')
    cols = dict(i=s['i'], t=s['t'], x=s['x'], y=s['y'], tx=s['tx'], ty=s['ty'], half_width=s['w'], mean_flow=q, mean_depth=s['mean'], bank_depth=s['bank'], clear_level=s['rz'], need=need, crest=spill, crest_far=far, need_wide=wide, old_level=a['level'], new_level=n['level'], cross_slope=cross, turn_deg=s['bend'], grade=s['grade'], junction_m=s['junction'], robust=robust.astype(int), standing_water=standing.astype(int), joining_channel=join.astype(int), low_ground_drop=drop)
    c.writerow(cols); c.writerows([[int(v[k]) if v.dtype.kind in 'iu' else f'{v[k]:.5g}' if name not in ('x', 'y', 't', 'clear_level') else f'{v[k]:.4f}' for name, v in cols.items()] for k in keep])
    Path(stem + '.csv.gz').write_bytes(gzip.compress(text.getvalue().encode(), 9, mtime=0)); Path(stem + '.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
