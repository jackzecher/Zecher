"""T9 audits. Independently recompute original-edge shares on each saved bed."""
import sys,json
from pathlib import Path
from hashlib import sha256
import numpy as np
from record import lines,SEEDS,read
from trace import DATES
from pulses5 import frozen
from bench9 import protocols


def check(row):
    parts = row['records']
    n = row['turns']
    assert len(parts)==n
    last = 0.
    for i,p in enumerate(parts,1):
        ledger = p['ledger']
        assert ledger[2]==25000./n and abs(ledger[6])<1.e-8 and p['column'][5]==0.
        inp = ledger[23]+ledger[28]
        net = inp-ledger[24]-ledger[25]-ledger[26]-ledger[27]
        assert max(abs(net),abs(ledger[31]))<max(1.e-5,inp*1.e-10)
        assert p['current'][1]/max(1.e-9,p['flow'])==ledger[20]
        assert -11.e6+25000.*(row['step']-1+i/n)==ledger[0]
        assert p['spread']['min_s_m']>=0.
        assert max(p['spread']['residual_m'],p['spread']['rock_err_m'])<1.e-8
        if row['rain']=='held':
            assert p['rain_change']==0.
        if row['clock']=='fixed':
            assert ledger[1]==parts[-1]['ledger'][1]
        r = p['marine']
        assert r['initial_m3']==last
        t, = r['records']
        available = last+ledger[25]
        last = r['stored_m3']
        assert abs(available-r['water_out_m3']-r['post_release_m3']-last)<max(
            1.e-5,available*1.e-10)
        out,coarse,fine,total,blocked,ec,ef,gap = p['book']
        tol = max(1.e-4,total*1.e-10)
        assert min(out,coarse,fine,ec,ef,last)>=0.
        assert max(abs(total-out-coarse-fine),abs(out-ec-ef),abs(gap),abs(r['net_m3']),
                   abs(r['input_m3']+r['wave_m3']-total),abs(blocked-t['blocked_wave_m3']-
                   t['blocked_river_m3']),abs(t['arriving_m3']+t['river_drop_m3']-r['input_m3']),
                   abs(t['rock_m3']+t['cover_m3']-r['wave_m3']))<tol
    assert row['first_flow']==parts[0]['flow']
    assert row['final']['bad']==parts[-1]['spread']['after']
    for j in (0,1):
        q = row['final']['bad'][j]
        for name in ('visited','persisted'):
            assert row[name+'_bad'][j]<=min(q,row[name][j])+1.e-5
    if n==1:
        assert row['original_first']==row['final']['bad']==parts[0]['current']


def direct(folder,seed,group,row):
    k = row['step']
    path = folder/f'sync_{seed}_{group}_73'/f"{k}_{row['turns']}_{row['clock']}.npz"
    with np.load(path) as file:
        z = file['bed']
        assert file['sed'].min()>=0.
        assert sha256(z.tobytes()).hexdigest()==row['sha256']
    with np.load(folder/f'display{seed}/state{k}.npz') as x:
        rec = x['rec']
        source = (x['ocean']==0)&(x['mode']==0)
        a = source&source[rec]&(rec!=np.arange(len(rec)))
        bad = a&(z<z[rec]-.08)
        assert [int(bad.sum()),float(x['Q'][bad].sum())]==row['final']['bad']
        assert float(x['Q'][a].sum())==row['final']['flow']
    return z


def verify(rows,seed,group):
    keys = {(k,n,c,h) for k in DATES for n,c,h in protocols(group)}
    for row in rows:
        assert row['seed']==seed
        keys.remove((row['step'],row['turns'],row['clock'],row['rain']))
        check(row)
    assert not keys
    print(seed,group,len(rows),'cases',sum(r['turns'] for r in rows),'whole advances')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path = Path(sys.argv[1])
    path.mkdir(exist_ok=True,parents=True)
    group = sys.argv[2]
    for seed in SEEDS:
        name = group+str(seed)
        if len(sys.argv)>3:
            scratch = Path(sys.argv[3])
            rows = lines(scratch/f'd9{name}.log')
            verify(rows,seed,group)
            anchor = read(Path(__file__).parent/'motion',f'bench{seed}')
            for r in rows:
                z = direct(scratch,seed,group,r)
                if group=='anchor':
                    t, = [a for a in anchor if a['step']==r['step'] and a['turns']==1]
                    assert t['sha256']==r['sha256']
            frozen(path,name,rows)
        verify(read(path,name),seed,group)
