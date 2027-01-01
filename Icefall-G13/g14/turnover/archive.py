"""Validate and compress complete T4 or T5 histories. No source bed is edited."""
import hashlib,gzip,json,sys
from pathlib import Path
import numpy as np
from record import lines


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()[:16]


def verify_repeat(a,b):
    logs = lines(a/'history/records.jsonl')
    rows = lines(b/'history/records.jsonl')
    n = len(logs)
    assert 0<n<len(rows)
    for key in ('delivery','impact'):
        assert lines(a/f'{key}.jsonl')[:n]==lines(b/f'{key}.jsonl')[:n]
    for x,y in zip(logs,rows):
        assert x['ledger']==y['ledger'] and x['bed']==y['bed']
    aa,bb = (np.load(d/'history/bed.npy',mmap_mode='r') for d in (a,b))
    for i in range(n+1):
        assert aa[i].tobytes()==bb[i].tobytes()
    return n


def capture(d,native=None):
    head, = lines(d/'history/setup.json')
    records = lines(d/'history/records.jsonl')
    impact = lines(d/'impact.jsonl')
    t5 = (d/'turns.jsonl').exists()
    transfers = lines(d/('turns.jsonl' if t5 else 'delivery.jsonl'))
    b = np.load(d/'history/bed.npy',mmap_mode='r')
    assert len(records)==len(impact)==len(transfers)==len(b)-1==head['steps']==332
    assert head['initial']==digest(b[0])
    rows = []
    if native is not None:
        prior = np.load(native/'history/bed.npy',mmap_mode='r')
        assert prior[0].tobytes()==b[0].tobytes()
    for k,(r,i,t) in enumerate(zip(records,impact,transfers),1):
        assert k==r['step']==i['step']==t['step']
        book = r['ledger']
        assert book[6]==i['relative_solid']==t['relative_ledger']
        assert book[20]==i['warning'] and i['opening']['flow']==i['closing']['flow']
        assert r['bed']==digest(b[k]) and r['max']==float(np.max(b[k]))==book[15]
        solve, = r['solves']
        pulses = t['records']
        assert all(abs(c['sea']-book[1])<1.e-10 for c in pulses[-1:]) if t5 else t['sea']==book[1]
        row = dict(step=k,bed=r['bed'],sea=book[1],opening_land_km2=r['land'],
                   max_m=book[15],peak_id=int(b[k].argmax()),relative_ledger=book[6],
                   clip_m3=book[8],wave_m3=book[13],book=book[-8:],warning=book[20],
                   links=i['closing']['n'],flow=i['closing']['flow'],
                   before=i['opening']['bad'],after=i['closing']['bad'],
                   fate=i['closing']['fate'],residual_m=solve['residual_m'],
                   solver_net_m3=solve['balance_m3'],rock_error_m=i['rock_error_m'],
                   min_s_m=solve['min_s_m'],stored_m3=t['stored_m3'],
                   new_rise_m=t['peak_load_m'] if t5 else t['peak_m']-t['initial_m'],
                   mouth_net_m3=t['net_m3'] if t5 else t['solid_error_m3'])
        if t5:
            row.update(rock_m3=t['rock_m3'],river_m3=t['input_m3'])
        else:
            row['river_m3'] = sum(c['river_in_m3'] for c in pulses)
        for key in ['blocked_river_m3','blocked_wave_m3']:
            row[key] = sum(c[key] for c in pulses)
        if t['rule']!='gravity':
            for key in ['water_in_m3','water_out_m3','water_error_m3','post_release_m3']:
                row[key] = t[key]
            if t5:
                row['water_out_m3'] += t['post_release_m3']
            for key in ['arriving_m3','river_drop_m3','work_m4']:
                row[key] = sum(c[key] for c in pulses)
            row['old_stock_m3'] = t['initial_m3'] if t5 else t['entry_m3']
            assert abs(row['water_in_m3']-book[25])<max(1.e-5,book[25]*1.e-10)
        if native is not None:
            diff = abs(b[k]-prior[k])
            row.update(host_mean_m=float(diff.mean()),host_max_m=float(diff.max()))
        rows.append(row)
    return dict(setup=head,rule=t['rule'],clock=t.get('clock','inherited'),
                turns=len(pulses),runtime_s=records[-1]['wall'],rows=rows)


def check(data):
    a = data['rows']
    assert len(a)==332
    last = 0.
    for n,r in enumerate(a,1):
        assert r['step']==n and abs(r['relative_ledger'])<1.e-8
        assert r['min_s_m']>=0. and max(r['residual_m'],r['rock_error_m'])<1.e-8
        assert r['warning']==r['after'][1]/max(r['flow'],1.e-9)
        assert sum(t[0] for t in r['fate'])==r['after'][0]
        assert abs(sum(t[1] for t in r['fate'])-r['after'][1])<max(1.e-5,1.e-11*r['flow'])
        out,coarse,fine,load,blocked,ex_c,ex_f,gap = r['book']
        tol = max(1.e-4,1.e-10*load)
        assert abs(out-ex_c-ex_f)<tol and min(out,coarse,fine,load,blocked,ex_c,ex_f)>=0.
        assert abs(blocked-r['blocked_river_m3']-r['blocked_wave_m3'])<tol
        assert abs(load-r['river_m3']-r['wave_m3'])<tol
        assert max(abs(gap),abs(load-out-coarse-fine),abs(r['mouth_net_m3']))<tol
        if data['rule']!='gravity':
            assert r['old_stock_m3']==last
            available = last+r['water_in_m3']
            last = r['stored_m3']
            assert last>=0. and abs(available-r['water_out_m3']-last)<max(1.e-5,1.e-11*available)
            assert abs(r['arriving_m3']+r['river_drop_m3']-r['river_m3'])<tol
    return data


def report(data):
    a = check(data)['rows']
    def pooled(rows):
        return 100*sum(r['after'][1] for r in rows)/sum(r['flow'] for r in rows)
    stats = dict(pooled=pooled(a),before332=pooled(a[:-1]),
                 mean=100*np.mean([r['warning'] for r in a]),
                 peak=max(r['max_m'] for r in a),deposit=max(r['new_rise_m'] for r in a),
                 export=sum(r['book'][0] for r in a)/1.e9,
                 relative=max(abs(r['relative_ledger']) for r in a),
                 mouth=max(abs(r['mouth_net_m3']) for r in a),
                 storage=max(r['stored_m3'] for r in a),seconds=data['runtime_s'])
    for k in ('river','wave','rock','blocked_river','blocked_wave','river_drop','clip'):
        if k+'_m3' in a[0]:
            stats[k] = sum(r[k+'_m3'] for r in a)/1.e9
    if 'host_max_m' in a[0]:
        stats['host_end'] = a[-1]['host_max_m']
        stats['host_first_m'] = next((r['step'] for r in a if r['host_max_m']>1),None)
    return stats


def export(dest,source,names):
    dest.mkdir(exist_ok=True,parents=True)
    for name in names:
        d = source/name
        retry = source/'retry'/name
        native = source/(name[:-1]+'0') if name.endswith('_1') else None
        packet = capture(retry if retry.is_dir() else d,native)
        if retry.is_dir():
            packet['identical_prefix'] = verify_repeat(d,retry)
        check(packet)
        frozen = json.dumps(packet,allow_nan=False,separators=(',',':')).encode()+b'\n'
        with (dest/(name+'.json.gz')).open('xb') as f:
            f.write(gzip.compress(frozen,mtime=0))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    directory = Path(sys.argv[1])
    if len(sys.argv)>2:
        export(directory,Path(sys.argv[2]),sys.argv[3:])
    for source in sorted(directory.glob('*.json.gz')):
        data = json.loads(gzip.decompress(source.read_bytes()))
        print(source.name,json.dumps(report(data),allow_nan=False))
