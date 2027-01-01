"""Build a private offline comparison on the exact same triangle mesh."""
from pack11 import cm,packed,digest,root,SEEDS,lines,HERE,np,sys,json,Path,sha256
from account13 import DAYS,NAMES
from record import read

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
    for k in DAYS:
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
        stats.update(checks=False,data=packed(fields))
        frames.append(stats)
    return dict(n=n,triangles=len(x['tri']),mesh=mesh,frames=frames)


def include(history,seed,coarse,fine):
    points = read(HERE/'process',f'account{seed}')['contrasts']
    for frame,entry in zip(history['frames'],points,strict=True):
        k = frame['k']
        assert k==entry['k']
        with np.load(coarse/f'sum{k}.npz') as a,np.load(fine/f'sum{k}.npz') as b:
            x,y = a['dz'],b['dz']
        frame['sites'] = [s['id'] for s in entry['sites']]
        for s in entry['sites']:
            v = s['id']
            assert abs((y[:,v]-x[:,v]).sum()-s['delta_m'])<1.e-8
        frame['process'] = packed([(cm(x),'<i4'),(cm(y-x),'<i4'),(cm((y-x).sum(axis=0)),'<i4')])
        frame['names'] = NAMES


def collect(out,seed,coarse,fine,dirs,reports):
    data = {}
    for j,(p,log) in enumerate(zip(dirs,reports,strict=True)):
        m = assemble(p,p/'water',log,seed)
        if j==0:
            include(m,seed,coarse,fine)
            data.update(m)
            data['versions'] = []
        else:
            assert m['mesh']==data['mesh'] and data['n']==m['n']
            data['versions'].append(m['frames'])
    with out.open('x') as f:
        json.dump(data,f,separators=(',',':'),allow_nan=False)
    print(seed,out.stat().st_size)


def page(out,left,right):
    text = (HERE/'fieldmap.html').read_text()
    css = (HERE/'island.css').read_text()+'\n'+(HERE/'fieldmap.css').read_text()
    js = (HERE/'fieldmap.js').read_text()
    text = text.replace('@@STYLE@@',css).replace('@@SCRIPT@@',js)
    before,after = text.split('@@ARCHIVE@@')
    with out.open('x') as f:
        f.write(before+'{"281115":')
        f.write(left.read_text())
        f.write(',"321492":')
        f.write(right.read_text())
        f.write('}'+after)
    with out.open('rb') as f:
        print(out.name,out.stat().st_size,sha256(f.read()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    mode,out,*args = sys.argv[1:]
    if mode=='data':
        seed = int(args[0])
        assert seed in SEEDS and len(args)==13
        paths = list(map(Path,args[1:]))
        collect(Path(out),seed,paths[0],paths[1],paths[2::2],paths[3::2])
    elif mode=='page':
        page(Path(out),*map(Path,args))
    else:
        raise ValueError(mode)
