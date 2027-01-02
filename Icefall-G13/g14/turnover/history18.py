"""Replay the measured T11, T17 and T18 survey sequence as one timeline."""
from pack11 import cm,packed,digest,root,SEEDS,HERE,np,sys,json,Path,sha256
from record import read

DATES = (320,326,331,332,333,334,336)
CLOCKS = (8,16)
NAMES = ('original','left')


def frame(x,k,size,seed,ground,water,t):
    with np.load(ground) as src,np.load(water) as w:
        a,y = dict(src),dict(w)
    n = len(x['area'])
    assert t['step']==k and t['n']==size and t['seed']==seed
    assert a['t']==-11.e6+25000.*k and digest(a['bed'])==t['bed']
    if k==332:
        # The boundary run enters the low sea with no further erosion.
        # Use its post-event waterline for the common survey.
        a['sea'] = t['sea']
    if 'sea' in t:
        assert float(a['sea'])==t['sea']
    assert abs(x['area'][y['sea_mask']==0].sum()/1.e6-t['land_km2'])<1.e-7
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
    assert short[path[:-1]].sum()==t['annual_gaps']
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
    stats.update(checks=False,data=packed(fields))
    stats.update(size=size)
    return stats


def collect(out,seed,paths):
    assert len(paths)==8
    histories = read(HERE/'atlas-data',f'rivers{seed}')['cases']
    events = {d['n']:d for d in read(HERE/'boundary',f'event{seed}')['trials']}
    later = read(HERE/'after',f'after{seed}')['cases']
    with np.load(paths[0]/'start.npz') as src:
        x = dict(src)
    n = len(x['area'])
    assert n<65536 and x['tri'].shape[1]==3
    mesh = packed([(x['xy'],'<f4'),(x['area'],'<f4'),(x['tri'],'<u2'),
                   (cm(x['bed']),'<i4'),(cm(x['sed']),'<i4')])
    frames = [[] for k in DATES]
    for j,size in enumerate(CLOCKS):
        atlas,event,early,left = paths[4*j:4*j+4]
        with np.load(atlas/'start.npz') as src:
            for key in ('xy','tri','area','bed','cum','marine','river','sed'):
                np.testing.assert_array_equal(x[key],src[key])
        info = events[size]
        assert info==json.loads((event/'closing.json').read_text())
        by_date = {s['step']:s for s in histories[str(size)]['water']}
        assert by_date[332]['bed']==info['cases']['original']['surveys']['after']['bed']
        for idx,k in enumerate(DATES):
            g,w = f'ground{k}.npz',f'water{k}.npz'
            if k<332:
                frames[idx].append(frame(x,k,size,seed,atlas/g,atlas/'water'/w,by_date[k]))
                continue
            for name,p in zip(NAMES,(early,left),strict=True):
                if k==332:
                    t = info['cases'][name]['surveys']['after']
                    b,c = event/name/g,event/name/'after.npz'
                else:
                    t, = [s for s in later[name+str(size)]['water'] if s['step']==k]
                    b,c = p/g,p/w
                frames[idx].append(frame(x,k,size,seed,b,c,t))
    assert all(len({s['sea'] for s in f})==1 for f in frames)
    assert sum(map(len,frames))==22
    with out.open('x') as f:
        json.dump(dict(n=n,triangles=len(x['tri']),mesh=mesh,frames=frames),f,
                  allow_nan=False,separators=(',',':'))
    print(seed,out.stat().st_size)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    out,which,*args = sys.argv[1:]
    seed = int(which)
    assert seed in SEEDS
    collect(Path(out),seed,list(map(Path,args)))
