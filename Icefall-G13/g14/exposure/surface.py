"""Full-domain spill routes for each distinct daily ice head. No interpolated paths."""
from inflow import *
import time
FACTORS={'overburden':1.,'surface':1./.9,'half':.5,'bed':0.}
def geometry(g,a,h,changed):
    idx=a['idx']
    head=np.zeros(g.n);head[g.ix]=h
    w,r,od=flood(g,head)
    # Outside the perturbation domain even the identity of the next
    # receiver (including the name of a coastal outlet) must stay fixed.
    if (np.any(changed[r!=g.l_rec]==0) or np.any(changed[w!=g.l_w]==0)):
        raise ValueError('unexpected change outside domain')
    if not np.all(changed[r[idx]]):raise ValueError('escaped domain')
    if (w[idx]<a['bottom']-1.e-10).any() or (w[idx]>g.l_w[idx]+1.e-10).any():raise ValueError('outside geometric bound')
    order=od[changed[od]][::-1].copy()
    if len(order)!=len(idx):raise ValueError('not a complete order')
    local=np.searchsorted(idx,order);rec=np.searchsorted(idx,r[idx])
    rank=np.argsort(local)
    if np.any((rank[rec]<=rank)&(~g.l_ocean[idx].astype(bool))):raise ValueError('cycle')
    mode=np.zeros(len(idx),'u1')
    mode[(w[idx]-g.f_bed[idx]-head[idx]>.05)&(g.l_ocean[idx]==0)]=2
    # A pressure depression on a covered vertex is a potential store.
    # Account for it separately from exposed ponds.
    affected=a['old_pool']>=0
    if np.any((mode[affected]!=2)|(w[idx[affected]]!=g.l_w[idx[affected]])|
              (r[idx[affected]]!=g.l_rec[idx[affected]])):raise ValueError('old pond altered')
    return rec.astype('i4'),local.astype('i4'),w[idx],mode

def mapping(release,build,out,seed):
    dest=out/str(seed)
    with np.load(dest/'domain.npz') as z:a=dict(z)
    idx,ix=a['idx'],a['ix']
    raw=release/str(seed)/'stage6.npz'
    lib=build/'engine'/'land.so'
    g=mesh(raw,lib)
    np.testing.assert_array_equal(g.ix,ix)
    v=np.zeros(g.n,bool);v[idx]=True
    np.testing.assert_array_equal(g.initial[ix]*.9,a['initial'])
    started=time.monotonic()
    previous=None
    paths={}
    for i in range(5):
        file=dest/f'inputs-{i}.npz'
        while not file.exists():time.sleep(50.)
        with np.load(file) as z:
            np.testing.assert_array_equal(z['idx'],idx)
            if str(z['state'])!=model.sha(raw):raise ValueError('stale inputs')
            stock=z['wet']
        if previous is None:previous=a['initial']
        if (np.diff(np.vstack([previous,stock]),axis=0)>0.).any():raise ValueError('new ice?')
        previous=stock[-1]
        for k,b in FACTORS.items():
            name=dest/f'geo-{k}-{i}.npz'
            if name.exists():
                with np.load(name) as z:
                    np.testing.assert_array_equal(z['stock'],stock)
                    np.testing.assert_array_equal(z['idx'],idx)
                continue
            batch=[[],[],[],[]]
            count=0
            for j,h in enumerate(np.vstack([a['initial'] if i==0 else prev_end,stock])):
                pressure=h/.9 if k=='surface' else h*b
                key=k if np.any(pressure>0.) else 'zero'
                if key not in paths or not np.array_equal(paths[key][0],pressure):
                    fields=geometry(g,a,pressure,v)
                    paths[key]=pressure,fields
                    count+=1
                    if count%30==0:print(seed,i,k,j,count,round(time.monotonic()-started,1),flush=True)
                for arr,x in zip(batch,paths[key][1]):arr.append(x)
            tmp=name.with_suffix('.tmp.npz')
            np.savez_compressed(tmp,idx=idx,stock=stock,count=count,rec=batch[0],order=batch[1],stage=batch[2],mode=batch[3])
            tmp.replace(name)
            print('saved',name,count,round(time.monotonic()-started,1),flush=True)
        prev_end=previous.copy()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['release','build','out']:p.add_argument(k,type=Path)
    p.add_argument('seed',type=int)
    mapping(**vars(p.parse_args()))
