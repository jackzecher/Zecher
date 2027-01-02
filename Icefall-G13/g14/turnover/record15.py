"""Audit bank sweep and transport through the full coupled calculation."""
from pathlib import Path
import sys,json
import numpy as np
from record import SEEDS,read,lines
from pairs12 import trace
from account13 import DAYS
from record11 import compare
from pulses5 import frozen


def audit(data):
    seed,n,policy = data['seed'],data['n'],data['policy']
    assert seed in SEEDS and n in (8,16) and policy in ('shared','spread','both')
    assert n==16 or policy=='spread'
    a = data['updates']
    assert len(a)==13*n==len(data['banks'])
    stock = 0.
    for i,(r,k) in enumerate(zip(a,data['banks'])):
        raw = seed*7919+319+i
        assert k['n']==n and k['original']==raw
        assert k['draw']==(raw if policy=='spread' else seed*7919+319+i*8//n)
        assert k['max_m']>=0 and k['max_legacy_m']>=0 and k['change_m3']>=0 and k['sites']>=0
        tol = max(1.e-4,1.e-10*k['m3'])
        assert min(k['rock_m3'],k['loose_m3'],k['m3'])>=-1.e-5
        assert abs(k['rock_m3']+k['loose_m3']-k['m3'])<tol
        assert abs(k['delivered_m3']-k['m3'])<tol
        if policy=='shared':
            assert k['m3']==k['old_on_same_m3'] and k['change_m3']==0.
        assert (r['seed'],r['k'],r['j'],r['n'])==(seed,320+i//n,1+i%n,n)
        b = r['ledger']
        assert b[0]==-3025000.+(i+1)*25000./n and b[2]==25000./n
        assert b[20]==r['current'][1]/r['flow'] and abs(b[6])<1.e-8 and r['column'][5]==0.
        assert abs(b[5]/max(1.,abs(b[3])+b[4])-b[6])<1.e-15
        w = b[23:32]
        assert max(abs(w[8]),abs(w[0]+w[5]-sum(w[1:5])))<max(1.e-5,(w[0]+w[5])*1.e-10)
        m = r['marine']
        t, = m['records']
        assert m['initial_m3']==stock
        available = stock+w[2]
        stock = m['stored_m3']
        assert stock==r['stock_m3'] and stock>=0.
        assert max(abs(m['water_in_m3']-w[2]),abs(available-stock-m['water_out_m3']-
            m['post_release_m3']))<max(1.e-5,1.e-10*available)
        ex,c,f,load,bad,cx,fx,err = r['book']
        assert min(ex,c,f,load,bad,cx,fx)>=0.
        tol = max(1.e-4,1.e-10*load)
        assert max(abs(load-ex-c-f),abs(ex-cx-fx),abs(err),abs(load-m['input_m3']-m['wave_m3']),
            abs(m['net_m3']),abs(t['solid_error_m3']),abs(t['attack_error_m3']),
            abs(bad-t['blocked_wave_m3']-t['blocked_river_m3']),
            abs(t['arriving_m3']+t['river_drop_m3']-m['input_m3']),
            abs(t['rock_m3']+t['cover_m3']-m['wave_m3']))<tol
        s = r['spread']
        assert s['min_s_m']>=0 and max(s['rock_err_m'],s['residual_m'])<1.e-8
    assert [p['step'] for p in data['water']]==list(DAYS)
    for p in data['water']:
        r = a[(p['step']-319)*n-1]
        assert p['seed']==seed and p['n']==n and p['flow']==r['flow']
        assert p['bed']==r['bed'] and p['flagged']==r['current']
        test = p['annual']
        tol = 1.e-10*test['input_m3']
        assert max(abs(test['input_m3']-test['held_m3']-test['sea_m3']),
            abs(test['input_m3']-p['book'][2]),abs(test['residual_m3']),
            abs(test['input_m3']-p['flux_m3']),abs(p['net_error_m3']),
            abs(p['book'][8]),abs(p['local_error_m3']))<tol
        assert p['reverse_m']<1.e-7 and test['held_m3']<=p['ponds_m3']+tol
    for contrast in data['contrasts'].values():
        assert [r['k'] for r in contrast]==list(DAYS)
        for d in contrast:
            assert 0<=d['basin_iou']<=1 and d['max_m']>=d['max_basin_m']>=d['max_path_m']
        print(contrast[-1])
    print(seed,n,policy,'bank km3, largest single cut, current, opening, max rel',
          sum(k['m3'] for k in data['banks'])/1.e9,max(k['max_m'] for k in data['banks']),
          100*sum(r['current'][1] for r in a)/sum(r['flow'] for r in a),
          100*a[-1]['spread']['after'][1]/a[-1]['t1_flow'],max(abs(r['ledger'][6]) for r in a))


def comparison(base,trial,n):
    rows = compare(base,trial,DAYS,n)
    with np.load(base/'start.npz') as start:
        for r in rows:
            path = 'water/water%d.npz'%r['k']
            with np.load(base/path) as a,np.load(trial/path) as b:
                r['same_land'] = trace(dict(a),dict(b),start['area'],start['xy'])
    return rows


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    if len(sys.argv)>2:
        src,log,atlas,*extra = map(Path,sys.argv[2:])
        k = json.loads((src/'banks.json').read_text())
        n = k['n']
        key = 'bank%d_%d_%s'%(k['seed'],n,k['policy'])
        k['banks'] = k.pop('steps')
        k.update(updates=lines(src/'steps.jsonl'),water=lines(log),
                 contrasts={'atlas':comparison(atlas,src,n)})
        if extra:
            assert n==16 and len(extra)==1
            k['contrasts']['partial8'] = comparison(extra[0],src,n)
        audit(k)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,key,k)
    else:
        files = sorted(dest.glob('bank*.json.gz'))
        assert files
        for f in files:
            audit(read(dest,f.name[:-8]))
