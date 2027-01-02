"""Build and independently check the T1/T2 and matched T4 evidence files."""
from pathlib import Path
from hashlib import sha256
import json, gzip, sys
import numpy as np
from trace import DATES, ROOT
import counts

SEEDS = (281115,321492)


def lines(path):
    return [json.loads(l) for l in path.read_text().splitlines()]


def collect(dest,source):
    def group(names,order):
        rows = [r for name in names for r in lines(source/(name+'.log'))]
        return sorted(rows,key=lambda row:tuple(row[k] for k in order))
    def packet(name,record):
        blob = json.dumps(record,allow_nan=False,separators=(',',':')).encode()+b'\n'
        with (dest/f'{name}.json.gz').open('xb') as f:
            f.write(gzip.compress(blob,mtime=0))
    suffixes = [str(seed)+letter for seed in SEEDS for letter in ('a','b')]
    outputs = dict(audit=group(['audit'+str(s) for s in SEEDS],['seed','step']),
        restarts=group(['verify'+k for k in suffixes],['seed','step']),
        paired=group(['pair'+k for k in suffixes],['seed','step','rule']),
        refined=group(['split16'+k for k in suffixes],['seed','step','parts','rebuild']))
    packet('matched',outputs)
    for seed in SEEDS:
        one = np.load(source/f'w{seed}_0/history/bed.npy',mmap_mode='r')
        for d in range(2):
            folder = source/f'w{seed}_{d}'
            records = lines(folder/'history/records.jsonl')
            impact = lines(folder/'impact.jsonl')
            assert len(records)==len(impact)==332
            a = np.load(folder/'history/bed.npy',mmap_mode='r')
            assert len(a)==len(one)==333
            ref = ROOT/(('history' if seed==281115 else 'paired')+str(d))
            old = np.load(ref/'bed.npy',mmap_mode='r')
            for k,(r,i) in enumerate(zip(records,impact),1):
                assert i['step']==r['step']==k
                assert i['warning']==r['ledger'][20]
                assert i['relative_solid']==r['ledger'][6]
                assert r['bed']==sha256(a[k].tobytes()).hexdigest()[:16]
                assert i['peak_m']==float(abs(old[k]-a[k]).max())
                diff = abs(a[k]-one[k])
                solve, = r['solves']
                i.update(hash=r['bed'],max_m=r['max'],max_at=int(a[k].argmax()),
                         host_peak_m=float(diff.max()),host_mean_m=float(diff.mean()),
                         mean_delta_m=float(abs(a[k]-old[k]).mean()),
                         blocked_m3=r['ledger'][-4],export_m3=r['ledger'][-8],
                         channel_clip_m3=r['ledger'][8],residual_m=solve['residual_m'],
                         balance_m3=solve['balance_m3'],min_s_m=solve['min_s_m'])
            packet(f'w{seed}_{d}',dict(setup=json.loads((folder/'history/setup.json').read_text()),
                                      elapsed_s=records[-1]['wall'],rows=impact))
    controlled = lines(source/'original/impact.jsonl')
    assert len(controlled)==74 and max(r['peak_m'] for r in controlled)==0.
    packet('shim',controlled)
    names = ['bench320','bench281115','bench321492','carry281115','carry321492']
    packet('delivery',dict(origins=group(['origin'+str(s) for s in SEEDS],['seed','step']),
                          matched=group(names,['seed','step','parts','rule'])))


def read(dest,name):
    return json.loads(gzip.decompress((dest/f'{name}.json.gz').read_bytes()))


def check(dest):
    keys = {(seed,step) for seed in SEEDS for step in DATES}
    original = {(seed,r['step']):r for seed in SEEDS for r in read(dest,f't{seed}_0')['rows']}
    for seed in SEEDS:
        for d in range(2):
            records = read(dest,f'w{seed}_{d}')['rows']
            assert len(records)==332
            for k,r in enumerate(records,1):
                assert r['step']==k and r['min_s_m']>=0.
                assert r['residual_m']<1.e-8 and r['rock_error_m']<1.e-8
                assert abs(r['imbalance_m3'])<max(1.e-6,r['moved_m3']*2.e-11)
                assert r['closing']['flow']==r['opening']['flow']
                assert r['warning']==r['closing']['bad'][1]/max(r['closing']['flow'],1.e-9)
                assert r['closing']['bad'][0]==sum(k[0] for k in r['closing']['fate'])
    shim = read(dest,'shim')
    assert len(shim)==74 and not any(r['peak_m'] for r in shim)
    m = read(dest,'matched')
    for section,mult in [('audit',1),('restarts',1),('paired',3),('refined',9)]:
        assert {(r['seed'],r['step']) for r in m[section]}==keys
        assert len(m[section])==len(keys)*mult
    for r in m['restarts']:
        x = original[r['seed'],r['step']]
        assert x['bed']==r['hash'] and x['residual']==r['ledger'] and x['original']==r['warning']
    for r in m['paired']:
        x = original[r['seed'],r['step']]
        assert r['before']['flow']==x['flow']==r['final']['flow']
        if r['rule']=='original':
            assert r['departure']['max_m']==0. and x['processes']['spread_pc']['bad'][1]==r['final']['bad']
    for r in m['refined']:
        assert len(r['solves'])==r['parts']
        assert all(s['residual_m']<1.e-8 and s['min_s_m']>=0. for s in r['solves'])
    q = read(dest,'delivery')
    assert len(q['origins'])==len(keys)
    for r in q['origins']:
        assert abs(r['river_m3']+r['wave_m3']-r['isolated_m3'])<1.e-4
    expected = {(s,k,n,mode) for s,k in keys for n in (1,2,4,8,16)
                for mode in ('gravity','water','carry')}
    assert len(q['matched'])==len(expected)
    for r in q['matched']:
        expected.remove((r['seed'],r['step'],r['parts'],r['rule']))
        assert abs(r['book'][3]-r['wave_in_m3']-r['river_in_m3'])<1.e-3
        assert abs(r['net'])<max(1.e-5,r['book'][3]*1.e-10)
        if r['rule']!='gravity':
            assert abs(r['supplied_m3']-r['displaced_m3']-r['passed_water_m3']-r['storage_m3'])<max(
                1.e-5,1.e-11*r['supplied_m3'])
            assert abs(r['arriving_m3']+r['river_drop_m3']-r['river_in_m3'])<1.e-3
    assert not expected
    print('Verified four T2 histories, 12 restarts, 36 paired calls, 108 timing outcomes, 180 T4 outcomes.')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    dest = Path(sys.argv[1])
    if len(sys.argv)==3:
        collect(dest,Path(sys.argv[2]))
    check(dest)
