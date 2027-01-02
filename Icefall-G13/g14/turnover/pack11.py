"""Pack the two T11 runs as a single private, offline whole-island map."""
from pathlib import Path
from hashlib import sha256
import sys,json
import numpy as np
from record import SEEDS,lines
from atlas import packed
from island11 import digest
from seagate import root
HERE = Path(__file__).parent


def cm(x):
    a = np.rint(100*x)
    assert np.isfinite(x).all() and np.max(abs(a))<2**31-1
    assert abs(a/100.-x).max()<=.005001
    return a.astype('<i4')


def assemble(directory,water,report,seed):
    records = lines(directory/'steps.jsonl')
    assert len(records)==104 and records[-1]['seed']==seed
    surveys = {r['step']:r for r in lines(report)}
    with np.load(directory/'start.npz') as f:
        x = dict(f)
    n = len(x['bed'])
    assert n<65536 and x['tri'].shape[1]==3
    mesh = packed([(x['xy'],'<f4'),(x['area'],'<f4'),(x['tri'],'<u2'),
                   (cm(x['bed']),'<i4'),(cm(x['sed']),'<i4')])
    frames = []
    for k in range(320,333):
        with np.load(directory/f'ground{k}.npz') as f:
            a = dict(f)
        with np.load(water/f'water{k}.npz') as f:
            y = dict(f)
        t = surveys[k]
        row = records[(k-319)*8-1]
        assert digest(a['bed'])==t['bed']==row['bed']
        assert t['step']==row['k']==k and t['seed']==seed
        last,route = a['rec'],y['rec']
        i = np.arange(n)
        land = (a['ocean']==0)&(a['mode']==0)
        eligible = land&land[last]&(last!=i)
        flagged = eligible&(a['bed']<a['bed'][last]-.08)
        assert [int(flagged.sum()),float(a['Q'][flagged].sum())]==t['flagged']
        assert t['flow']==float(a['Q'][eligible].sum())
        path = y['main']
        assert path[0]==t['source'] and path[-1]==t['outlet']
        assert np.all(route[path[:-1]]==path[1:])
        assert np.all(y['sea_mask'][root(route)]==1)
        bed,H,pond = a['bed'],a['H'],y['pond']
        sea = y['sea_mask']!=0
        short = (~sea[route])&(bed+H+pond<bed[route]+H[route]-1.e-8)
        rise = (bed<bed[route]-.08)&(~sea[route])
        sensitive = abs(pond-y['alternative'])>.05
        status = sea.astype('u1')+2*flagged+4*short+8*rise+16*sensitive
        status += 32*(y['capacity']>.05)+64*(pond>.05)+128*(H>0.)
        stats = dict(seed=seed,k=k,sea=float(a['sea']),age=float(-a['t']/1.e6),
                     land=t['land_km2'],peak=float(bed.max()-a['sea']),bad=t['flagged'][0],
                     warn=100*t['flagged'][1]/t['flow'],gap=int(short.sum()),
                     volume=t['annual']['held_m3'],source=t['source'],outlet=t['outlet'],
                     flow=t['outlet_m3s'],length=t['route_km'],basin=t['upstream_km2'],
                     path=path.tolist(),hash=t['bed'])
        # Store network decisions made before rounding. The display can only
        # resolve height to centimetres. Preserve both elevations at each node.
        fields = [(cm(bed)-cm(x['bed']),'<i4'),(cm(a['sed']),'<i4'),
                  (cm(a['cum']-x['cum']),'<i4'),(cm(a['marine']-x['marine']),'<i4'),
                  (cm(a['river']-x['river']),'<i4'),(cm(H),'<i4')]
        fields += [(y['Q']/3.156e7,'<f4'),(y['area']/1.e6,'<f4'),(cm(pond),'<i4'),
                   (cm(y['capacity']),'<i4'),(route,'<u2'),(last,'<u2'),(status,'u1')]
        stats['checks'] = k in (320,326,331,332)
        if stats['checks']:
            for turns in (4,16):
                rootdir = directory.parent/f'island{seed}_{turns}'
                record, = [r for r in lines(rootdir/'steps.jsonl')
                           if r['j']==turns and r['k']==k]
                with np.load(rootdir/f'ground{k}.npz') as f:
                    other = f['bed']
                assert record['seed']==seed and record['bed']==digest(other)
                fields.insert(0,(cm(other-bed),'<i4'))
        stats['data'] = packed(fields)
        frames.append(stats)
    return dict(n=n,triangles=len(x['tri']),mesh=mesh,frames=frames)


def build(dest,args):
    assert len(args)==6
    result = {}
    for k,seed in enumerate(SEEDS):
        result[seed] = assemble(*map(Path,args[k*3:k*3+3]),seed)
    with dest.open('x') as out:
        json.dump(result,out,separators=(',',':'),allow_nan=False)
    print(dest.name,dest.stat().st_size)


def page(dest,source):
    text = (HERE/'island.html').read_text()
    for key,value in [('STYLE',(HERE/'island.css').read_text()),
                      ('SCRIPT',(HERE/'island.js').read_text()),('ARCHIVE',source.read_text())]:
        assert text.count('@@'+key+'@@')==1
        text = text.replace('@@'+key+'@@',value)
    with dest.open('x') as out:
        out.write(text)
    print(dest.name,dest.stat().st_size,sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    call = sys.argv[1]
    if call=='data':
        build(Path(sys.argv[2]),sys.argv[3:])
    elif call=='page':
        page(*map(Path,sys.argv[2:4]))
    else:
        raise ValueError(call)
