"""Cross-check the sensitivity tables against registered core figures."""
import math


def near(x,y):
    if not math.isclose(x,y,abs_tol=3e-6,rel_tol=1e-8):
        raise ValueError(f'{x} != {y}')


def ensure(x):
    if not x:
        raise ValueError('sensitivity inconsistency')


def audit(group, water, changes, stock, hist, integrated):
    orig = stock[group]
    for year, col, raw in (('-22000','a_pond','late_pond_start'),('0','c_pond','current_pond')):
        item = water[group+(year,)]
        y = {k:float(item[k]) for k in ('archived','refreshed','lost','added','retained',
                                          'robust_loss','robust_gain','mixed_mode','integrated')}
        ensure(0 <= y['robust_loss'] <= y['lost'] <= 1)
        ensure(0 <= y['robust_gain'] <= y['added'] <= 1)
        near(y['archived'],y['lost']+y['retained'])
        near(y['refreshed'],y['added']+y['retained'])
        near(y['integrated'],float(orig[col]))
        near(y['archived'],float(hist[group][raw]))

    obs,alt,both,enter,leave = a = [changes[group+(k,)] for k in
                                        ('observer','integrated','both','entered','exited')]
    q = integrated[group+('integrated',)]
    ensure(obs['cells']==orig['cells'] and alt['cells']==q['cells'] and both['cells']==q['common'])
    for item in a:
        n=int(item['cells'])
        plus=float(item['plus_m3'])
        minus=float(item['minus_m3'])
        net=float(item['signed_m3'])
        ensure(plus>=0>=minus)
        near(net/(n+1),(plus+minus)/(n+1))
        if n:
            near(float(item['mean_m']),net/(3600*n))
            ensure(float(item['max_m'])>=float(item['p95_m'])>=float(item['median_m']))
            ensure(24<=int(item['row'])<360 and 24<=int(item['col'])<360)
            near(float(item['max_m']), float(item['peak_final_S'])-
                 float(item['peak_initial_S'])-float(item['peak_remap_S']))
            top = int(item['top_cells'])
            ensure(top==(n+99)//100)
            if plus:
                val=float(item['top_share'])
                ensure(top/n-1e-9 <= val <= 1)
                ensure(val*plus/3600>=float(item['max_m'])-1e-6)
            else:
                ensure(item['top_share']=='')
    near(float(obs['mean_m']),float(orig['dS']))
    near(float(obs['median_m']),float(orig['dS_med']))
    near(float(alt['mean_m']),float(q['dS']))
    for k in ('cells','plus_m3','minus_m3','signed_m3'):
        scale=1. if k=='cells' else 3600.
        near(float(obs[k])/scale,(float(both[k])+float(leave[k]))/scale)
        near(float(alt[k])/scale,(float(both[k])+float(enter[k]))/scale)
