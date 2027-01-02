"""Read-only T6 history validation including the incomplete histories."""
from pathlib import Path
from hashlib import sha256
import numpy as np
import sys,json
from record import lines,read,SEEDS
from archive import capture,report
from pulses5 import frozen


def repeats(old,new):
    a,b = [lines(p/'history/records.jsonl') for p in (old,new)]
    n = len(a)
    assert 0<n<=len(b)
    for k in ('impact','turns'):
        left = lines(old/(k+'.jsonl'))
        right = lines(new/(k+'.jsonl'))
        assert len(left)>=n and left[:n]==right[:n]
    for x,y in zip(a,b):
        assert (x['step'],x['bed'],x['ledger'])==(y['step'],y['bed'],y['ledger'])
    src,dst = (np.load(p/'history/bed.npy',mmap_mode='r') for p in (old,new))
    for i in range(n+1):
        assert src[i].tobytes()==dst[i].tobytes()
    return dict(steps=n,last=a[-1]['bed'],exit=137)


def resumed(history,trial,step):
    first,rec = [lines(d/'history/records.jsonl') for d in (history,trial)]
    assert len(rec)==1
    assert first[step]['bed']==rec[0]['bed'] and first[step]['ledger']==rec[0]['ledger']
    for k in ('impact','turns'):
        assert lines(history/(k+'.jsonl'))[step]==lines(trial/(k+'.jsonl'))[0]
    return dict(source=step,replayed=step+1,bed=rec[0]['bed'])

def enrich(folder):
    packet = capture(folder)
    rows = lines(folder/'turns.jsonl')
    for x,row in zip(packet['rows'],rows):
        x['bar'] = row['bar']
        if 'separate_ice' in row:
            x['ice'] = row['separate_ice']
    checkpoints = {}
    for path in sorted(folder.glob('after*.npz')):
        with np.load(path,allow_pickle=False) as state:
            k = int(state['attr_step'])
            entry = packet['rows'][k-1]
            assert sha256(state['field_bed'].tobytes()).hexdigest()[:16]==entry['bed']
            assert state['attr_boundary_stock'].sum()==entry['stored_m3']
            assert state['attr_t']==-11.e6+25000.*k
            checkpoints[str(k)] = sha256(path.read_bytes()).hexdigest()
    packet['checkpoints'] = checkpoints
    return packet


def test(packet):
    assert packet['turns']==8 and packet['clock']=='dated'
    a = packet['rows']
    for x in a:
        b = x['bar']
        assert b['band_m']==1.1 and b['attempts']==b['through']+b['partial']
        assert b['initial_m3']+1.e-4>=b['stripped_m3']>=0.
        if 'ice' in x:
            assert x['ice']['checked']==packet['turns']
    for r in packet.get('prefixes',[]):
        assert r['last']==a[r['steps']-1]['bed']
    result = report(packet)
    print(packet['setup']['seed'],json.dumps(result))
    print('Ice checks',[(x['step'],x['ice']) for x in a if 'ice' in x])

if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path = Path(sys.argv[1])
    path.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)>2:
        key = sys.argv[2]
        source = Path(sys.argv[3])
        packet = enrich(source)
        packet['prefixes'] = [repeats(Path(q),source) for q in sys.argv[4:] if not q.startswith('+')]
        packet['restart_tests'] = [resumed(source,Path(q[1:]),80) for q in sys.argv[4:] if q.startswith('+')]
        test(packet)
        frozen(path,key,packet)
    for p in sorted(path.glob('*.json.gz')):
        test(read(path,p.name[:-8]))
