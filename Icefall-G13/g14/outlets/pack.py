"""Build a self-contained visual audit of the archived S1 and S5 rim tests."""
import sys,json,gzip,csv,base64,hashlib
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'lakes'))
from capacity import boundary,integrate,restore,BASE,parts,evaluate,model
from census import geometry

def b64(data):
    return base64.b64encode(data).decode()

def patches(raw,a,ptr,edges):
    with np.load(raw) as z:
        tri,bed,xy,w,ice,sea,p,nb=[z[k] for k in ('tri','f_bed','xy','l_w','l_H','l_ocean','p','nb')]
    height=bed+np.where(ice>5,ice,0.)
    wet=(w>height)&(sea==0)
    pools=sorted(parts(np.flatnonzero(wet),lambda i:nb[p[i]:p[i+1]]),key=lambda u:u[0])
    owner=np.full(len(w),-1,int)
    for j,v in enumerate(pools):owner[v]=j
    tags=owner[tri].max(axis=1)
    buckets=[[] for _ in pools]
    for t,v in zip(tri[tags>=0],tags[tags>=0]):
        buckets[v].append(t)
    for j,(faces,saddle) in enumerate(zip(buckets,a.spill)):
        level=w[a.ids[j]]
        ids,t=np.unique(np.asarray(faces).ravel(),return_inverse=True)
        t=t.reshape(-1,3)
        verts=xy[ids]-19200.
        h=height[ids]-level
        rings=Counter(tuple(sorted((row[i],row[i-1]))) for row in t for i in range(3))
        rim=np.array(sorted(k for k,v in rings.items() if v==1))
        e=edges[ptr[j]:ptr[j+1]]
        np.testing.assert_array_equal(e[:,:2],np.sort(h[rim],axis=1))
        np.testing.assert_allclose(e[:,2],np.linalg.norm(verts[rim[:,1]]-verts[rim[:,0]],axis=1))
        assert np.all(e[:,3]==np.any(ids[rim]==saddle,axis=1))
        u,v=(verts[t[:,i]]-verts[t[:,0]] for i in (1,2))
        A,V=geometry(-h[t],np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5)
        yield dict(id=int(a.ids[j]),s=int(np.where(ids==saddle)[0][0]),level=float(level),
            xyz=np.column_stack([verts,h]).tolist(),faces=t.tolist(),rim=rim.tolist(),
            points=ids.tolist(),area=float(A.sum()),vol=float(V.sum()))

def make(release,hist,inputs,atlas,seed):
    raw=release/str(seed)/'stage6.npz'
    source=inputs/f'{seed}-inflow.npz'
    a=SimpleNamespace(**dict(np.load(source)))
    sha=model.sha(raw)
    raster=json.loads((atlas/str(seed)/'raster.json').read_text())
    assert sha==json.loads(source.with_suffix('.json').read_text())['sha']==raster['identity']
    assert (raster['world'],raster['origin'],raster['seed'])==(25600,6400.,seed)
    with gzip.open(BASE/f'G13-{seed}.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    edges,ptr=boundary(raw,a)
    q,h,single,checked=restore(hist,seed,a,rows)
    q[:,~single]=0
    h[:,~single]=0
    limits=evaluate(q,h,edges,ptr)
    caps,areas=[np.array([float(r[k]) for r in rows]) for k in ('sill_m3','sill_area')]
    flux,_,_,hh,res=integrate(a.order,a.down,a.local,a.weight,a.pet,caps,areas,1,edges,ptr,False)
    q5=flux/86400.
    np.testing.assert_allclose(evaluate(q5,hh,edges,ptr)[:,:,0],q5,rtol=1.e-9,atol=1.e-9)
    eligible=(q>=.03)&(np.arange(365)[:,None]>=30)
    exceed=(q>limits[:,:,0]*(1.+1.e-9)+1.e-12)
    failures=eligible&exceed
    basins=list(patches(raw,a,ptr,edges))
    ref=BASE.parent/'energy'
    record=json.loads((ref/f'{seed}-bounds.json').read_text())['observations']['original']['single']['30']
    assert record['n']==eligible.sum() and record['whole']['fail']==failures.sum()
    for j,b in enumerate(basins):
        r=rows[j]
        assert b['id']==int(r['id']) and b['level']==float(r['level_m'])
        np.testing.assert_allclose([b['area'],b['vol']],[areas[j],caps[j]],atol=1.e-8)
        d=np.column_stack([h[:,j],q[:,j],limits[:,j,0],limits[:,j,2],hh[:,j],q5[:,j]])
        assert np.isfinite(d).all()
        b.update(groups=int(r['legacy_n']),roots=r['legacy_roots'],next=r['next_id'],
                 width=float(a.old_width[j]),days=int(eligible[:,j].sum()),fail=int(failures[:,j].sum()),
                 series=b64(d.astype('<f8').tobytes()),flags=b64(exceed[:,j].astype('u1').tobytes()))
    print(seed,len(basins),int(single.sum()),int(failures.sum()),int(eligible.sum()),flush=True)
    return dict(sites=basins,img=b64((atlas/str(seed)/'nw.jpg').read_bytes()),
                sha=sha,source=model.sha(source),checks=checked,max_residual=res)

def main(dest,*paths):
    data={seed:make(*paths,seed) for seed in (321492,281115)}
    raw=json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    target=b64(gzip.compress(raw,compresslevel=5,mtime=0))
    print(len(raw),len(target),hashlib.sha256(raw).hexdigest(),flush=True)
    dest.write_text(target)

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
