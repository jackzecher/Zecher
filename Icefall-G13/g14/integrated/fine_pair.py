"""Paired area quadrature of the native and post-wind ground in the frozen patches."""
import argparse,json
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from audit import SEEDS,digest,write
from fine_native import sample,measure,fine

def surface(root,s,which):
    base=root/'primary'/str(s)/'stage6.npz'
    pack=root/'wood'/str(s)/which/'mesh.npz'
    record=json.loads(pack.with_suffix('.json').read_text())
    if digest(pack)!=record['mesh'] or digest(base)!=record['raw']:raise ValueError('mesh input')
    with np.load(base) as f,np.load(pack) as p:
        if str(p['input'])!=record['raw'] or int(p['seed'])!=s:raise ValueError('identity')
        xy=f['xy']
        z=f['f_bed']
        tri=f['tri']
        key=p['vertex']
        weights=p['bary']
        enlarged=np.vstack((xy,np.einsum('ijk,ij->ik',xy[key],weights)))
        after=np.r_[z,np.einsum('ij,ij->i',z[key],weights)]
        after[p['ids']]+=p['changes']
        keep=np.ones(len(tri),bool)
        keep[p['retired']]=False
        faces=np.vstack((tri[keep],p['added']))
        land=xy[f['l_ocean']==0]
    offset=80.*np.rint(((land.min(0)+land.max(0))*.5-12800.)/80.)
    return NS(raw=base,opening=(xy,tri,z),closing=(enlarged,faces,after),meta=record,offset=offset)

def grid(surface,center,n,dx):
    z,ix=sample(*surface,center[0],center[1],4*n,.25*dx)
    return z.reshape(n,4,n,4).mean(axis=(1,3))

def run(root,s,which,output):
    if s not in SEEDS:raise ValueError('seed')
    ref=measure.check_reference()
    m=surface(root,s,which)
    sites=fine.rank(m.raw)
    old={}
    new={}
    differences={}
    for site in sites:
        if site['node'] is None:continue
        node=site['node']
        np.testing.assert_allclose(m.opening[0][node],site['original_xy_m']+m.offset,rtol=0.,atol=1.e-9)
        c=np.array([site['x'],site['y']])+m.offset
        a=grid(m.opening,c,site['N'],site['dx'])
        b=grid(m.closing,c,site['N'],site['dx'])
        delta=b-a
        key=site['n']
        old[key]=a.astype('<f4')
        new[key]=b.astype('<f4')
        differences[key]=dict(c=c,changed_over_1mm=int((abs(delta)>.001).sum()),
            min_m=float(delta.min()),max_m=float(delta.max()),net_m3=float(delta.sum()*site['dx']**2))
    result=dict(seed=s,raw=m.meta['raw'],surface=m.meta['mesh'],source=digest(Path(__file__)),reference=ref,
                dx_m=.25,differences=differences)
    for phase,patches in [('opening',old),('closing',new)]:
        r=fine.measure(sites,patches)
        r['method']='R2 original centers and measurements. Average of sixteen subpixel-centre elevations on physical triangles at each 1 m pixel.'
        result[phase]=r
        print(s,phase,[[round(t['ratio'],5) for t in k.values()] for k in r['result'].values()],flush=True)
    print('affected pixels',sum(r['changed_over_1mm'] for r in differences.values()),flush=True)
    write(output,result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('which')
    p.add_argument('output',type=Path)
    run(**vars(p.parse_args()))
