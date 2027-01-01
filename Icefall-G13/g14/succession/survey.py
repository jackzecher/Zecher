"""Read-only observations. Nothing measured here enters a plant transition."""
import numpy as np
from scipy import ndimage as nd

from domain import HERE, digest, summary, expand
from observer import block, patch, COVERS
from stability import audit


def screens(s, cover):
    """All original metrics, also integrate grass at 20 m."""
    result = s.stats(cover)
    g = s.field(cover['grass'])
    result.update(equivalent20_km2=float(.0004 * g[s.low20].sum()),
                  eligible20_km2=float(.0004 * s.low20.sum()),
                  eligible60_km2=float(.0036 * s.low60.sum()))
    return result


def area(mask):
    """The same connected area test on 60 m, in compact form."""
    r = patch(mask, 60)
    return {k: r[k] for k in ('km2', 'patches', 'largest_km2', 'largest_four_neighbor_km2')}


def relief(z):
    return nd.maximum_filter(np.maximum(0., z), size=11, mode='nearest')-z


def context(z):
    """Shared comparison mask for reference terrain ONLY, no water exclusion."""
    h = np.maximum(0., z.astype(float))
    grade = np.hypot(*np.gradient(h, 60.))
    low = (h > 2.) & (h < 200.) & (grade < np.tan(np.deg2rad(8.)))
    return dict(ground=area(low), lower_relief=area(low & (relief(h) <= 100.)))


def comparator(s):
    path = HERE.parents[1]/'validation/reference/benchmark/controls.npz'
    if digest(path) != '2dffed26df4d07c43f81b528ef81203134f5ed0ebd52c9c561d1f9437d2056cf':
        raise ValueError('B1 controls differ')
    with np.load(path, allow_pickle=False) as arrays:
        return dict(simulated=context(block(s.z)),
                    references={k: context(z) for k, z in arrays.items()})


def texture(s, grass):
    """Check for excess differences on the 240 m forcing lattice, both axes."""
    out = {}
    for axis, name in enumerate(('north', 'east')):
        g = np.moveaxis(grass, axis, 1)
        mask = np.moveaxis(s.low20, axis, 1)
        eligible = mask[:, 1:] & mask[:, :-1]
        boundary = np.arange(1, g.shape[1]) % 12 == 0
        d = abs(np.diff(g, axis=1))
        out[name] = {}
        for key, use in [('cross', eligible & boundary), ('within', eligible & ~boundary)]:
            out[name][key] = dict(pairs=int(use.sum()), mean_jump=float(d[use].mean()))
    return out


def persistence(s, site, history, cover, ref_grass, old_forest, annual_forest):
    """Require consecutive annual majority, at each support independently."""
    final = s.field(cover['grass'])
    np.testing.assert_array_equal(final, s.field(expand(site, history[-1])))
    g60 = block(final)
    offsets = audit({'primary': final}, s.z, s.standing, s.sea)['primary']
    land = s.low60
    mask = land & (g60 >= .5)
    labels, count = nd.label(mask, structure=np.ones((3, 3), bool))
    main = labels == (1+np.argmax(np.bincount(labels.ravel())[1:])) if count else mask
    low = relief(block(s.z)) <= 100.
    eroded = nd.binary_erosion(mask, structure=np.ones((3, 3), bool))
    report = dict(majority_core=area(eroded), lower_relief=area(low & mask),
                  largest_lower_relief_km2=float(.0036*(low & main).sum()),
                  stronger=area(land & (g60 >= .6)), offsets=offsets, history={},
                  texture20=dict(primary=texture(s, final), atlas=texture(s, s.field(ref_grass))))
    keep60 = s.low60.copy()
    keep20 = s.low20.copy()
    means = []
    for age, x in enumerate(history[::-1], 1):
        gr = s.field(expand(site, x))
        g = block(gr)
        keep60 &= g >= .5
        keep20 &= gr >= .5
        means.append(float(g[main].mean()) if main.any() else None)
        if age in (3, 30):
            report['history'][str(age)] = dict(grass20=patch(keep20, 20), grass60=patch(keep60, 60),
                retained_main_km2=float((keep60 & main).sum()*.0036))
    report['last30_main_mean_reversed'] = means
    report['forest'] = {}
    forest = block(s.field(cover['forest']))
    for key, original in [('G13', old_forest), ('atlas', annual_forest)]:
        a = block(s.field(original))
        trees = land & (a >= .5)
        report['forest'][key] = dict(former=area(trees), remained=area(trees & (forest >= .5)),
                           now_grass=area(trees & mask), shared_km2=float(np.minimum(a, forest)[land].sum()*.0036))
    report['forest']['primary_majority'] = area(land & (forest >= .5))
    report['atlas_grass_overlap_km2'] = float((mask & (block(s.field(ref_grass)) >= .5)).sum()*.0036)
    report['rounded_60_flips'] = int((land & ((g60 >= .5) != (
                    block(s.field(cover['grass'].astype('<f4'))) >= .5))).sum())
    return report


def locations(site):
    """Draw before using the cover, weighted by native cell footprint."""
    random = np.random.default_rng(20270101)
    n = len(site.ids)
    h = site.elevations
    groups = [('area', np.ones(n, bool), 12)]
    for i, (a, b) in enumerate(zip((-np.inf, 200., 600., 1000.), (200., 600., 1000., np.inf))):
        groups.append((f'height_{i}', (h >= a) & (h < b), 3))
    records = []
    for group, use, cnt in groups:
        weights = np.where(use, site.area, 0.)
        for idx in random.choice(n, cnt, replace=False, p=weights/weights.sum()):
            records.append((group, int(idx)))
    return records


def terrain_bands(s, site, cover, locations):
    """Native terrestrial bands and contributions to the unchanged 60 m mask."""
    drivers = summary(site)
    wet, dry = drivers['root_wet'], drivers['dry']
    weights = s.weights[site.ids]
    rain = drivers['rain']
    # Quartiles of the rainfall distribution under native lowland weights.
    order = np.argsort(rain)
    cum = np.cumsum(weights[order])
    lower, upper = rain[order[np.searchsorted(cum, [.25*cum[-1], .75*cum[-1]])]]
    h = site.elevations
    terrain = dict(z_m=h, sed_m=site.sed, slope_deg=np.rad2deg(np.arctan(site.grade)),
                   spray=site.spray, flood=site.flood, recent_reset=(site.scar==0) |
                   ((site.burial==0) & site.deposited), **drivers)
    fields = {**terrain, **{k: cover[k][site.ids] for k in COVERS}}
    records = []
    for group, i in locations:
        records.append(dict(group=group, id=int(site.ids[i]), east_m=float(site.xy[i,0]-19200.),
                            north_m=float(site.xy[i,1]-19200.),
                            **{k: float(v[i]) for k, v in fields.items()}))
    def means(use, w):
        weight = use*w
        if weight.sum() == 0.:
            return dict(nodes=0, km2=0.)
        return dict(nodes=int((weight>0.).sum()), km2=float(weight.sum()),
                    **{k: float((weight@a)/weight.sum()) for k, a in fields.items()})
    any_ = np.ones(len(h), bool)
    land = dict(soil=any_, under200=h < 200., hills=(h >= 200.) & (h < 600.),
                mountains=(h >= 600.) & (h < 1000.), high=h >= 1000.,
                north=site.north > .2, south=site.north < -.2)
    recent = terrain['recent_reset']
    low = dict(soil=any_, rain_q1=rain <= lower, rain_q4=rain >= upper,
               oxygen_high=wet < .10, oxygen_low=wet > .50, wet=drivers['saturated'] > .50,
               deep_drained=(site.sed > .50) & (wet < .10), thin=site.sed < .15,
               light_dry=dry > .01, dry=dry > .10, snow=drivers['snow_days'] >= 1.,
               windy=drivers['wind_tree'] >= .05, flood=site.flood >= 1./365.,
               recent=recent, grass=cover['grass'][site.ids] >= .50)
    years = []
    for y, data in enumerate(site.exposures, 3):
        w = weights/weights.sum()
        a, b = data['active'], data['flat_active']
        deficit = data['soil_deficit']/np.maximum(1., a)
        uniform = data['flat_deficit']/np.maximum(1., b)
        years.append(dict(year=y, rain_m=float(w@data['rain']), dry=float(w@deficit),
                          uniform_dry=float(w@uniform), snow_days=float(w@data['snow']),
                          active_days=float(w@a), mean_abs_dry_change=float(w@abs(uniform-deficit))))
    return dict(native={k: means(u, site.area/1.e6) for k, u in land.items()},
                contributors60={k: means(u, weights) for k, u in low.items()},
                excluded_at60_km2=float(s.weights.sum()-weights.sum()),
                annual_contributors60=years, samples=records)
