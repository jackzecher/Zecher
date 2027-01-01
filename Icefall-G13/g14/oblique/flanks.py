"""Post-film probes of deep slopes, actual mesh pitch and the 281115 interior patch."""
import argparse
import json
from pathlib import Path
import resource

import numpy as np
from oblique import ROOT, TEMP, SITE, SEEDS, FILM, digest, table


def wings(b):
    n = len(b)//2
    we = np.mean(b[n-1:n+1],axis=0,dtype=float)
    sn = np.mean(b[:,n-1:n+1],axis=1,dtype=float)
    for name,z in zip('WESN',(we[:n],we[:n-1:-1],sn[:n],sn[:n-1:-1])):
        k = np.flatnonzero(z>-350.)
        yield name,z[:k[0]] if k.size else z


def fit(z,dx=80):
    n = len(z)
    record = dict(samples=n,run_m=max(0,n-1)*dx,fall_m='',gradient='',rms_m='')
    if n<5:
        return record
    x = dx*(np.arange(n)-(n-1)/2)
    beta = x@z/(x@x)
    r = z - np.mean(z) - beta*x
    record.update(fall_m=round(z[-1]-z[0],3),gradient=round(beta,6),
                  rms_m=round(np.sqrt(np.mean(r*r)),3))
    return record


def profile(src,seed,key,sha):
    if digest(src)!=sha:
        raise ValueError('archive changed')
    with np.load(src,allow_pickle=False) as f:
        b = f['bed'][[0,-1]]
        t = f['t'][[0,-1]]
    assert t.tolist()==[-10500000,0]
    return [dict(seed=seed,version=key,t=t[i],side=s,**fit(z))
            for i in range(2) for s,z in wings(b[i])]


def spacing(archive):
    xy,sea,z = archive['xy']-19200.,archive['l_ocean']>0,archive['f_bed']
    p,j,L = [archive[k] for k in ('p','nb','L')]
    i = np.repeat(np.arange(len(xy),dtype='i4'),np.diff(p))
    frame = np.max(abs(xy),axis=1)<=12800.
    # Each undirected edge occurs twice. Use only the smaller source index.
    for name,kind in (('deep',sea&(z<=-350.)),('shallow',sea&(z>-350.)),('other',~sea)):
        node = frame & kind
        edge = (i<j)&node[i]&node[j]
        vals = L[edge]
        yield dict(bed=name,nodes=int(node.sum()),edges=len(vals),median_m=round(np.median(vals),2),
                   p95_m=round(np.percentile(vals,95),2),max_m=round(vals.max(),2),
                   over_80m=round(np.mean(vals>80),4))


def patch(archive):
    x,y = (archive['xy']-19200.).T
    dist = np.hypot(x-1333.,y-1400.)
    for zone,mask in (('core',dist<=150.),('ring',(dist>=250.)&(dist<=500.))):
        a,b,h,w,m,s = [archive[k][mask] for k in ('area','f_bed','l_H','l_w','l_mode','f_sed')]
        if archive['l_ocean'][mask].any():
            raise ValueError('unexpected marine patch')
        mean = lambda v:round(np.average(v,weights=a),6)
        std = np.sqrt(np.average((b-np.average(b,weights=a))**2,weights=a))
        yield dict(zone=zone,nodes=len(a),sample_m2=round(a.sum(),1),min_m=round(b.min(),5),
                   max_m=round(b.max(),5),mean_m=mean(b),std_m=round(std,5),
                   pond_fraction=mean(m==2),depth_m=mean(np.maximum(0.,w-h-b)),
                   max_ice_m=round(h.max(),3),mean_sed_m=mean(s),min_sed_m=round(s.min(),5),
                   max_sed_m=round(s.max(),5))


def run(old,new,out):
    out.mkdir(exist_ok=True,parents=True)
    ids=json.loads((out/'holds.json').read_text())
    audit=json.loads((SITE/'inputs.json').read_text())['fields']
    lines,mesh,core = [],[],[]
    for seed in SEEDS:
        for key,root in [('G13',old),('F1',new)]:
            lines.extend(profile(root/seed/'stage6-hist.npz',seed,key,ids[seed][key]))
            src = root/seed/'stage6.npz'
            if digest(src)!=audit[f'{key}-{seed}']['stage_sha256']:
                raise ValueError('unregistered state')
            with np.load(src,allow_pickle=False) as data:
                mesh.extend(dict(seed=seed,version=key,**a) for a in spacing(data))
                if seed=='281115':
                    core.extend(dict(seed=seed,version=key,**a) for a in patch(data))
            print(seed,key,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    table(out/'flanks.csv',lines)
    table(out/'spacing.csv',mesh)
    table(out/'patch.csv',core)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=ROOT/'release')
    cli.add_argument('--new',type=Path,default=FILM.parent/'output')
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
