"""Field comparison, Yochum et al. (2014), RMRS-GTR-323, Appendix A.

Rounded physical observations in source order within each selected reach.
Roughness measures are from the corresponding profile panels of that report.
Code columns are water slope proxy S, discharge Q, wetted width W, velocity U.
"""
import numpy as np
from resistance import G, comiti, ferguson, froude, manning, roughness_layer

# Site, D84 and σz in metres, then (S,Q,W,U) for reported flows, high to low.
SITES = (
    ('FC-1', .084, .076, ((.063,.23,2.,.79), (.061,.05,1.6,.40), (.057,.01,1.3,.19))),
    ('FC-2', .081, .090, ((.071,.24,1.6,.66), (.072,.04,1.4,.28), (.068,.013,1.1,.17))),
    ('ESL-7', .174, .129, ((.085,.52,3.,.69), (.081,.30,2.9,.55), (.082,.10,2.5,.40))),
    ('ESL-3', .151, .155, ((.129,.46,3.6,.71), (.119,.30,3.5,.54), (.119,.089,2.4,.38))),
    ('ESL-8', .172, .122, ((.094,.46,3.2,.64), (.087,.29,3.,.53), (.081,.10,2.6,.35))),
    ('RC-1a', .460, .25, ((.079,1.86,4.8,1.14), (.079,.47,4.2,.48), (.079,.21,4.1,.39))),
    ('RC-2a', .510, .25, ((.096,1.37,5.7,1.10), (.096,.45,4.2,.54), (.096,.17,1.9,.31))),
    ('RC-1b', .330, .36, ((.184,1.62,5.4,1.61), (.184,.89,3.8,.64), (.184,.17,2.9,.28))),
    ('RC-3', .480, .29, ((.136,.93,3.8,.86), (.136,.47,3.5,.50), (.136,.21,3.3,.37))),
    ('RC-5', .630, .57, ((.208,1.02,5.8,.50), (.208,.17,2.3,.25))),
)


def subset_metrics(pred, obs):
    ratio = pred / obs
    return {
        'median_ratio': np.median(ratio), 'max_ratio': ratio.max(), 'min_ratio': ratio.min(),
        'mean_bias_mps': np.mean(pred-obs),
        'rmse_mps': np.mean((pred-obs)**2)**.5,
        'rms_ln_ratio': np.mean(np.log(ratio)**2)**.5,
        'within_2x': int(((ratio >= .5) & (ratio <= 2)).sum()),
    }


def measurements():
    rows = []
    for site, d84, sigma, obs in SITES:
        levels = ('high','low') if len(obs) == 2 else ('high','middle','low')
        rows.extend((site, d84, sigma, level, *row) for level, row in zip(levels, obs))
    site, d84, sigma, levels, S, Q, W, U = zip(*rows)
    return (np.array(site), np.array(levels), *map(np.array, (d84, sigma, S, Q, W, U)))


def compare():
    site, levels, d84, sigma, S, Q, W, U = measurements()
    q = Q/W
    predictions = {'n043': manning(q, S), 'vpe': ferguson(q, S, d84),
                   'bedform': roughness_layer(q, S, sigma), 'comiti': comiti(q, d84)}
    observed_fr = froude(U, q)
    rows = {}
    for region in ('all', 'Colorado', 'Rio_Cordon'):
        rc = np.char.startswith(site, 'RC')
        use = {'Colorado': ~rc, 'Rio_Cordon': rc, 'all': np.ones_like(rc)}[region]
        for lvl in ('all', 'high', 'middle', 'low'):
            take = use if lvl == 'all' else use & (levels == lvl)
            part = {
                'N': int(take.sum()),
                'Fr_med': np.median(observed_fr[take]), 'Fr_max': observed_fr[take].max(),
                'depth_D84_min': (q/U/d84)[take].min(),
                'depth_D84_max': (q/U/d84)[take].max(),
                'f_apparent_med': np.median((8*G*q*S/U**3)[take]),
            }
            for name, pred in predictions.items():
                part[name] = subset_metrics(pred[take], U[take])
                part[name]['Fr_gt1'] = int((froude(pred[take], q[take]) > 1).sum())
            rows[region+'_'+lvl] = part
    for i, name in enumerate(site):
        one = {key: float(value[i]/U[i]) for key, value in predictions.items()}
        one['Fr_obs'] = observed_fr[i]
        rows[name+'_'+levels[i]] = one
    return rows
