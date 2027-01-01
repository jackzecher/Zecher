"""Reconcile terminal receipts, deposits and upland records independently."""
import sys,json
from pathlib import Path
import numpy as np
from record import read,lines,SEEDS
from record11 import compare
from account13 import DAYS
from pulses5 import frozen
from pairs12 import trace


def audit(case):
    seed,n,a = case['seed'],case['n'],case['steps']
    assert seed in SEEDS and n in (4,8,16) and len(a)==13*n
    stock = 0.
    for i,r in enumerate(a):
        assert (r['k'],r['j'],r['seed'],r['n'])==(320+i//n,1+i%n,seed,n)
        m,l,b,s = r['marine'],r['ledger'],r['book'],r['spread']
        assert l[0]==-3025000.+(i+1)*25000./n and l[2]==25000./n
        assert l[20]==r['current'][1]/r['flow'] and abs(l[6])<1.e-8 and r['column'][5]==0.
        assert abs(l[5]/max(1.,abs(l[3])+l[4])-l[6])<1.e-15
        assert s['min_s_m']>=0. and max(s['rock_err_m'],s['residual_m'])<1.e-8
        w = l[23:32]
        assert max(abs(w[8]),abs(w[0]+w[5]-sum(w[1:5])))<max(1.e-5,1.e-10*(w[0]+w[5]))
        assert m['initial_m3']==stock and m['turns']==1 and m['clock']=='dated'
        water = m['water_in_m3']+stock
        stock = m['stored_m3']
        assert stock==r['stock_m3'] and stock>=0.
        t, = m['records']
        jet = m['jet']
        assert jet['enabled'] and 0<=jet['changed_count']<=jet['inputs']
        wet = max(1.e-5,1.e-10*water)
        assert min(jet[k] for k in ('passed_m3','quiet_m3','direct_m3','rerouted_m3',
                    'submerged_m3','max_outlet_m3','error_m3'))>=0.
        assert jet['submerged_m3']<=jet['quiet_m3']+wet
        assert max(jet['max_outlet_m3'],jet['error_m3'],abs(jet['passed_m3']-t['passed_water_m3']),
            abs(jet['passed_m3']-jet['direct_m3']-jet['rerouted_m3']-jet['quiet_m3']),
            abs(m['water_out_m3']-t['release_m3']-jet['passed_m3']),
            abs(m['water_in_m3']-w[2]),abs(water-stock-m['water_out_m3']-m['post_release_m3']))<wet
        ex,coarse,fine,load,bad,cx,fx,res = b
        tol = max(1.e-4,load*1.e-10)
        assert min(b[:7])>=0 and l[13]==m['wave_m3']
        assert max(abs(load-ex-coarse-fine),abs(ex-cx-fx),abs(res),abs(m['net_m3']),
            abs(load-m['input_m3']-m['wave_m3']),abs(t['solid_error_m3']),abs(t['attack_error_m3']),
            abs(t['rock_m3']+t['cover_m3']-m['wave_m3']),
            abs(t['arriving_m3']+t['river_drop_m3']-m['input_m3']),
            abs(t['blocked_wave_m3']+t['blocked_river_m3']-bad))<tol
        assert 0<=jet['newly_aimed_m3']+jet['lost_jet_m3']<=jet['changed_m3']+tol
        assert jet['changed_m3']<=jet['load_m3']+tol<=load+2*tol
        assert abs(jet['export_change_m3'])<=jet['abs_direct_m3']+tol
    assert [x['step'] for x in case['water']]==list(DAYS)
    for w in case['water']:
        s = a[n*(w['step']-319)-1]
        assert s['bed']==w['bed'] and s['flow']==w['flow'] and s['current']==w['flagged']
        assert w['seed']==seed and w['n']==n and w['book'][4]==w['book'][5]==0.
        t = w['annual']
        tol = t['input_m3']*1.e-10
        assert max(abs(t['input_m3']-t['held_m3']-t['sea_m3']),abs(t['residual_m3']),
            abs(t['input_m3']-w['book'][2]),abs(t['input_m3']-w['flux_m3']),
            abs(w['net_error_m3']),abs(w['book'][8]),abs(w['local_error_m3']))<tol
        assert w['reverse_m']<1.e-7 and t['held_m3']<=w['ponds_m3']+tol

    for d in case['comparison']:
        assert d['max_m']>=d['max_basin_m']>=d['max_path_m'] and 0<=d['basin_iou']<=1.
        r = d['same_land']
        assert r['same_stem']<=r['edges']
        for key in ('area','source'):
            lost,part,main,near,far = r[key]
            assert min(r[key])>=0 and near<=far and lost+max(part,main,far)<=1.+1.e-10
    jets = [r['marine']['jet'] for r in a]
    def total(k):
        return sum(d[k] for d in jets)
    print(seed,n,'current, opening, rock, changed, contact, error',
          100*sum(r['current'][1] for r in a)/sum(r['flow'] for r in a),
          100*a[-1]['spread']['after'][1]/a[-1]['t1_flow'],
          sum(r['marine']['rock_m3'] for r in a)/1.e9,
          100*total('changed_m3')/total('load_m3'),max(d['max_direct_m'] for d in jets),
          max(d['error_m3']/max(d['passed_m3'],1.) for d in jets))
    print({k:total(k) for k in ('passed_m3','rerouted_m3','submerged_m3','changed_m3',
                               'lost_jet_m3','newly_aimed_m3','abs_direct_m3','export_change_m3')})
    print(case['comparison'][-1])


def collect(seed,n,src,base,log):
    a = lines(src/'steps.jsonl')
    water = lines(log)
    rows = compare(base,src,DAYS,n)
    with np.load(base/'start.npz') as x:
        for row in rows:
            name = 'water/water%d.npz'%row['k']
            with np.load(base/name) as u,np.load(src/name) as v:
                row['same_land'] = trace(dict(u),dict(v),x['area'],x['xy'])
    return dict(seed=seed,n=n,steps=a,water=water,comparison=rows)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    if len(sys.argv)>2:
        seed,n = map(int,sys.argv[2:4])
        data = collect(seed,n,*map(Path,sys.argv[4:]))
        audit(data)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,f'coast{seed}_{n}',data)
    else:
        files = sorted(dest.glob('coast*.json.gz'))
        assert files
        for f in files:
            audit(read(dest,f.name[:-8]))
