"""Run full-network experiments. No site list or scoring logic enters a route."""
from pathlib import Path
import argparse
import resource
import numpy as np
from terrain import DEFAULT, Terrain, state, YEAR, SEEDS, emit, digest, HERE
from banks import same_cohort, emitters, changed_cohort, stats


def errors(given, leaving):
    scale = np.maximum(given, leaving)
    err = abs(given-leaving)
    active = scale > 0.
    fraction = err[active]/scale[active]
    count = int((fraction > .001).sum())
    if count or not np.isfinite(fraction).all():
        raise ArithmeticError('unclosed balance')
    return dict(active=active.sum(), worst_ratio=fraction.max(initial=0.),
                max_m3yr=err.max(initial=0.), over_point_one_percent=count)


def budget(o, route, old, home, count, k):
    # Independent forward incidence check. Only terminal sea nodes export.
    def agg(i, x):
        return np.bincount(i, weights=x, minlength=o.N)

    src, q = o.local[:,k], route.flow[:,k]
    if (src < 0).any() or (q < 0).any() or not np.isfinite(q).all():
        raise ArithmeticError('invalid volume')
    ex, im, arrival = np.zeros((3,o.N))
    basin = old.owner
    for j, f in [(route.a, route.w), (route.b, 1.-route.w)]:
        i = np.flatnonzero((f > 0.) & (~o.ocean))
        flow = q[i]*f[i]
        arrival += agg(j[i], flow)
        leave = basin[i] != basin[j[i]]
        ex += agg(basin[i[leave]], flow[leave])
        im += agg(basin[j[i[leave]]], flow[leave])
    outlets = o.ocean*q
    base = o.ocean*old.flow[:,k]
    imports = agg(basin, src)+im
    new = np.abs(base-outlets)
    moved = src @ (1.-home)
    total = src.sum()
    net = .5*new.sum()
    if net > moved+1.e-11*total or moved > ex.sum()+1.e-11*total:
        raise ArithmeticError('gross and net transfer order')
    i = np.flatnonzero(new > 0.)
    ranked = i[np.argsort(-new[i], kind='stable')[:5]]
    return dict(in_m3yr=total, out_m3yr=outlets.sum(), residual_m3yr=total-outlets.sum(),
                cell=errors(src+arrival, q), basin=errors(imports, ex+outlets),
                gross_crossing_m3yr=ex.sum(), net_reassigned_m3yr=net,
                from_other_mouth_m3yr=moved, foreign_source_share=moved/total,
                net_share=net/total, source_share_split_over_mouths=src[count>1].sum()/total,
                active_outlets=(outlets > 0.).sum(), lost=((base > 0.) & (outlets == 0.)).sum(),
                gained=((outlets > 0.) & (base == 0.)).sum(), changed_over_1ppm=(
                    new > 1.e-6*np.maximum(base,outlets)).sum(),
                largest_changes=[dict(outlet=m, xy=o.xy[m]-o.origin, old=base[m], new=outlets[m])
                                 for m in ranked])


def mapped(o, graph, old):
    def visible(r):
        return (~o.ocean) & (o.mode != 1) & (r.flow[:,0] >= .008*YEAR)
    was, now = visible(old), visible(graph)
    q = graph.flow[:,0]
    rel = abs(q-o.Q)[was]/o.Q[was]
    return dict(donors=now.sum(), prior_donors=was.sum(), dropped=(was & ~now).sum(),
                added=(~was & now).sum(), old_Q_changes_over_10_percent=(rel > .1).sum(),
                max_old_Q_change_m3s=abs(q-o.Q)[was].max()/YEAR, ratio_to_prior=stats(q[was]/o.Q[was]))


def run(root, controls, seed, work):
    o = state(root, seed)
    with Terrain(o.xy, o.bed, o.tri, o.rec, o.dry, work) as tin:
        walk = tin.walk()
        edge = tin.route(o.ord, o.ocean, o.local, o.rec)
        np.testing.assert_array_equal(edge.flow[:,0], o.Q)
        ray = tin.route(o.ord, o.ocean, o.local, walk.to)
        ray.length = walk.length
        split = tin.route(o.ord, o.ocean, o.local, walk.left, walk.right, walk.wa)
        sections, i, grade = same_cohort(tin, o, controls / f'{seed}.bin')
        sample = emitters(o, i, grade)
        report = dict(seed=seed, state_sha256=o.sha256, pairing=o.pair, plan_sha256=digest(HERE/'PLAN.md'),
                      code={f.name:digest(f) for f in [HERE/x for x in
                            ('rays.cpp', 'terrain.py', 'banks.py', 'study.py')]},
                      land=(~o.ocean).sum(), exposed=o.dry.sum(), duplicated_Q_m3yr=abs(edge.flow[:,0]-o.Q).max(),
                      percentiles=[10,50,90,99,100], banks=sections, sample=sample, routes={})
        tag = ['boundary_or_storage','edge','convergent','exposed_limit','vertex_hit','degenerate']
        report['gravity_paths'] = dict(
            next_vertex_changes=(walk.to != o.rec).sum(),
            changed_original_ordinary=(walk.to[i] != o.rec[i]).sum(), total_ordinary=len(i),
            split_into_two=(walk.left != walk.right).sum(), maximum_legs=walk.count.max(),
            longest_path_m=walk.length.max(), ordinary_length_m=stats(walk.length[i]),
            by_type={name:dict(all_land=((walk.mode == j)&(~o.ocean)).sum(),
                               original_ordinary=(walk.mode[i] == j).sum())
                     for j, name in enumerate(tag)})
        for label, r in [('edge',edge), ('planes',ray), ('split',split)]:
            home, count = tin.ownership(o.ord, r, edge.owner)
            result = dict(water=budget(o, r, edge, home, count, 0),
                          wash_load=budget(o, r, edge, home, count, 1),
                          max_mouths_per_source=count.max(), split_sources=(count > 1).sum(),
                          wholly_reassigned=((home == 0.) & (~o.ocean)).sum(),
                          mapped=mapped(o,r,edge))
            if label != 'split':
                result['ordinary_support'] = changed_cohort(tin,o,r,label == 'planes')
            report['routes'][label] = result
        emit(work/f'{seed}-network.json', report)
    print(seed, 'peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('states', type=Path)
    parser.add_argument('controls', type=Path)
    parser.add_argument('--work', type=Path, default=DEFAULT)
    parser.add_argument('--seed', type=int, choices=SEEDS)
    a = parser.parse_args()
    for seed in ((a.seed,) if a.seed else SEEDS):
        run(a.states, a.controls, seed, a.work)
