"""Independent reconciliation of the T8 transitions, stocks, and archives."""
from pathlib import Path
import sys,json
from hashlib import sha256
import numpy as np
from record import SEEDS,lines,read
from trace import DATES
from pulses5 import frozen


def verify(r):
    n = r['turns']
    transfers = r['segments']
    spreads = list(r['spreads'])
    q = r['final']['flow']
    tol = max(1.e-4,1.e-10*r['book'][3])
    def close(a,b,t):
        assert abs(a-b)<t,(a,b,t)
    def transition(s):
        for i,t in enumerate((.5,max(1.e-6,1.e-11*q))):
            close(s['before'][i]+s['new'][i],s['after'][i]+s['repaired'][i],t)
            assert min(s[k][i] for k in ('before','after','new','repaired'))>=0.
            assert s['before'][i]+t>=s['repaired'][i]
            assert s['after'][i]+t>=s['new'][i]
        assert s['after'][1]<=q+1.e-6
    assert len(transfers)==n and len(spreads)==(1 if r['policy']=='defer' else n)
    stock = r['initial_m3']
    warning = transfers[0]['before']
    for turn,t in enumerate(transfers,1):
        transition(t)
        assert warning==t['before']
        warning = t['after']
        incoming = stock+t['water_in_m3']
        close(incoming,t['water_out_m3']+t['post_stock_m3'],max(1.e-6,1.e-10*incoming))
        stock = t['retained_m3']
        assert stock>=0.
        close(stock+t['reflux_m3'],t['post_stock_m3'],max(1.e-6,1.e-10*incoming))
        close(t['arriving_m3']+t['river_drop_m3'],r['input_m3']/n,tol)
        close(t['rock_m3']+t['cover_m3'],t['wave_m3'],tol)
        assert max(abs(t[k]) for k in ('solid_error_m3','attack_error_m3'))<tol
        for _ in range(t['parts']):
            p = spreads.pop(0)
            assert p['turn']==turn and p['before']==warning
            transition(p)
            warning = p['after']
            assert max(p['residual_m'],p['rock_err_m'])<1.e-8 and p['min_s_m']>=0.
            assert p['balance_m3']<max(1.e-6,p['absolute_volume_m3']*1.e-11)
            assert p['energy_err_m4']<max(1.e-5,p['dissip_m4']*1.e-9)
    assert not spreads and stock==r['stored_m3'] and warning==r['final']['bad']
    water = r['initial_m3']+r['water_in_m3']
    close(water,r['water_out_m3']+stock,max(1.e-5,water*1.e-10))
    for k in ('rock_m3','wave_m3','export_m3'):
        close(sum(t[k] for t in transfers),r[k],tol)
    out,coarse,fine,volume,blocked,ex_c,ex_f,error = r['book']
    close(volume,r['wave_m3']+r['input_m3'],tol)
    close(volume,out+coarse+fine,tol)
    close(out,ex_c+ex_f,tol)
    close(blocked,sum(t['blocked_river_m3']+t['blocked_wave_m3'] for t in transfers),tol)
    assert max(abs(error),abs(r['net_m3']))<tol
    return r


def compress(r):
    verify(r)
    a,b = r.pop('segments'),r.pop('spreads')
    r['entry'] = a[0]['before']
    r['spread_start'] = b[-1]['before']
    for key,group in [('wave_and_delivery',a),('spread',b)]:
        r[key] = {k:[sum(c[k][j] for c in group) for j in (0,1)] for k in ('new','repaired')}
    r['pulses'] = len(b)
    r['maxima'] = {k:max(c[k] for c in b) for k in
                   ('residual_m','balance_m3','energy_err_m4','rock_err_m','iterations')}
    r['min_s_m'] = min(c['min_s_m'] for c in b)
    r['exchange_m3'] = sum(c['exchange_m3'] for c in b)
    for k in ('blocked_river_m3','blocked_wave_m3','river_drop_m3'):
        r[k] = sum(c[k] for c in a)
    return r


def check(r):
    n = r['turns']
    if 'segments' in r:
        verify(r)
        return
    assert r['pulses']==(1 if r['policy']=='defer' else n)
    assert r['min_s_m']>=0. and r['maxima']['residual_m']<1.e-8
    for j in (0,1):
        expected = r['entry'][j]+sum(r[k]['new'][j]-r[k]['repaired'][j]
                                        for k in ('spread','wave_and_delivery'))
        assert abs(expected-r['final']['bad'][j])<(.5 if j==0 else max(
            1.e-5,r['final']['flow']*1.e-10))
    tol = max(1.e-4,r['book'][3]*1.e-10)
    assert abs(r['net_m3'])<tol and abs(r['relative_ledger'])<1.e-8
    assert abs(r['wave_m3']+r['input_m3']-sum(r['book'][:3]))<tol
    supply = r['initial_m3']+r['water_in_m3']
    assert abs(supply-r['water_out_m3']-r['stored_m3'])<max(1.e-5,supply*1.e-10)

def archive(folder,count,reference=None):
    log = lines(folder/'history/records.jsonl')
    details = lines(folder/'motion.jsonl')
    bed = np.load(folder/'history/bed.npy',mmap_mode='r')
    setup, = lines(folder/'history/setup.json')
    assert len(log)==len(details)==len(bed)-1==count==setup['steps']
    assert sha256(bed[0].tobytes()).hexdigest()[:16]==setup['initial']
    if reference is not None:
        control = np.load(reference/'history/bed.npy',mmap_mode='r')
        assert np.array_equal(control[:count+1],bed)
    for step,(r,h) in enumerate(zip(details,log),1):
        assert r['step']==step==h['step'] and h['solves']==[]
        ledger = h['ledger']
        assert ledger[-8:]==r['book'] and ledger[13]==r['wave_m3']
        assert ledger[20]==r['final']['bad'][1]/max(r['final']['flow'],1.e-9)
        assert h['max']==float(bed[step].max())==ledger[15]
        assert h['bed']==sha256(bed[step].tobytes()).hexdigest()[:16]
        assert abs(ledger[25]-r['water_in_m3'])<max(1.e-5,ledger[25]*1.e-10)
        assert ledger[1]==r['segments'][-1]['sea']
        r.update(bed=h['bed'],max_m=h['max'],seconds=h['wall'],sea=ledger[1],
                 relative_ledger=ledger[6],clip_m3=ledger[8],ice_m=ledger[17])
        compress(r)
    return dict(setup=setup,matched=reference is not None,rows=details)

def audit(data):
    previous = 0.
    head = data['setup']
    rows = data['rows']
    assert len(rows)==head['steps']
    for i,r in enumerate(rows,1):
        assert r['step']==i and r['seed']==head['seed'] and previous==r['initial_m3']
        previous = r['stored_m3']
        check(r)
    print(head['seed'],len(rows),rows[-1]['bed'],round(rows[-1]['seconds'],2),'s')


def matched(a,seed,groups):
    from bench8 import protocols
    keys = {(step,n,clk,mode) for step in DATES for g in groups for n,clk,mode in protocols(g)}
    state = {}
    for r in a:
        check(r)
        assert r['seed']==seed
        keys.remove((r['step'],r['turns'],r['clock'],r['policy']))
        ref = [r['input_m3'],r['water_in_m3'],r['final']['flow'],*r['segments'][0]['before']]
        np.testing.assert_allclose(ref,state.setdefault(r['step'],ref),rtol=1.e-12,atol=1.e-6)
        if r['policy']=='defer':
            assert r['vs_t5_8']['max_m']==0.
    assert not keys
    print(seed,len(a),'states',sum(len(r['spreads']) for r in a),'sediment solves')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    cmd,location = sys.argv[1:3]
    out = Path(location)
    out.mkdir(exist_ok=True,parents=True)
    args = sys.argv[3:]
    if cmd in ('bench','more'):
        groups = ['controls','both'] if cmd=='bench' else ['more']
        for seed in SEEDS:
            name = cmd+str(seed)
            if args:
                rows = [r for tag in groups for r in lines(Path(args[0])/f'd8{tag}{seed}.log')]
                matched(rows,seed,groups)
                frozen(out,name,rows)
            matched(read(out,name),seed,groups)
    elif cmd=='history':
        if args:
            source,seed,count = Path(args[0]),int(args[1]),int(args[2])
            ref = Path(args[3]) if len(args)==4 else None
            data = archive(source,count,ref)
            assert data['setup']['seed']==seed
            audit(data)
            frozen(out,source.name,data)
        for f in out.glob('*.json.gz'):
            if not f.name.startswith(('bench','more')):
                audit(read(out,f.name[:-8]))
    else:
        raise ValueError(cmd)
