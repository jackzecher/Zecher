"""Recompute the S6 intersections from the unchanged release and daily files."""
from argparse import ArgumentParser
import resource
import time
import numpy as np
import disk
from join import (HERE,ROOT,SEEDS,MODES,DAYS,CUT,source,available,station,select,
                  watch,status,sha,csv,io,gzip,json,math,Path)


def clean(x):
    if isinstance(x,(np.integer,int)):return int(x)
    if isinstance(x,(np.floating,float)):return format(x,'.13g') if math.isfinite(x) else ''
    return x


def rounded(x):
    # Additional precision preserves all threshold classifications.
    if abs(x-30.)<.001:return x
    return round(float(x),4)


def store(dest,name,rows,limit,files):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    for offset in range(0,len(rows),limit):
        b=io.StringIO()
        t=csv.DictWriter(b,keys,lineterminator='\n')
        t.writeheader()
        for r in rows[offset:offset+limit]:
            t.writerow({k:clean(x) for k,x in r.items()})
        raw=gzip.compress(b.getvalue().encode(),compresslevel=9,mtime=0)
        key=name+'-'+str(offset//limit)+'.csv.gz'
        if len(raw)>146000:raise ArithmeticError((key,len(raw)))
        path=dest/key
        path.write_bytes(raw)
        files[key]=sha(path)


def survey(seed,release,runs,dest):
    started=time.monotonic()
    meta=dest/f'{seed}.json'
    if meta.exists():raise FileExistsError('choose a fresh output folder')
    files={}
    a=source(seed,release,runs)
    choices,neighbors=select(a)
    # Preserve the idealized conditional studies too, but inspect only
    # their actual native ground and measured flows here.
    records=watch(a,choices)
    stations=[station(a,int(v)) for v in neighbors]
    store(dest,f'{seed}-events',records,500,files)
    store(dest,f'{seed}-stations',stations,500,files)
    origin=[]
    for v in a.ids:
        origin.append(dict(vertex=v,d1=rounded(a.d1[v]),d40=rounded(a.d40[v]),
              max40=rounded(a.max40[v]),field=int(a.field[v]),annual=int(a.annual[v]),
              donor=status(a,int(a.donors[v])),receiver=status(a,int(a.rec[v]))))
    store(dest,f'{seed}-origin',origin,5000,files)
    # Include every always-above station of every arm, plus prior candidates.
    ids=np.union1d(np.flatnonzero((a.dates==DAYS).any(axis=1)),list(choices))
    rows=available(a,ids)
    source_meta=a.meta
    source_meta.update(annual_land=int(a.annual.sum()),annual_drop=int(a.cut['loss30_1link']['n']),
                       annual_d40=int(a.cut['loss30_in40']['n']),all_land=int(a.ordinary.sum()),
                       land_drop=int(np.sum(a.ordinary&(a.d1>=30.))),ordinary=int(len(a.ids)))
    path=a.path
    del a,origin
    print('before geometry',seed,len(ids),time.monotonic()-started,flush=True)
    best,indices,faces,margin,tested=disk.scan(path,ids)
    witness=[]
    for n,(v,b,ix,r) in enumerate(zip(ids,best,indices,rows)):
        assert v==r['vertex']
        r.update(head=b[0],dx=b[1],dy=b[2],rise=b[3],triangle=ix[0],border=margin[n],examined=tested[n])
        if b[4]<=disk.RADIUS:
            r.update(radius=b[4],near_x=b[5],near_y=b[6],near_triangle=ix[1])
        for j,k,radius in ((2,7,40),(3,10,60)):
            tag=str(radius)
            r.update({'loss'+tag:-b[k],'x'+tag:b[k+1],'y'+tag:b[k+2],'face'+tag:ix[j]})
        vfaces={ix[0],ix[2],ix[3]}
        if b[4]<=disk.RADIUS:vfaces.add(ix[1])
        for i in sorted(vfaces):
            p=dict(vertex=v,triangle=i)
            for j,(x,y,z) in enumerate(faces[int(v),int(i)]):
                p.update({f'x{j}':x,f'y{j}':y,f'z{j}':z})
            witness.append(p)
    store(dest,f'{seed}-bounds',rows,640,files)
    store(dest,f'{seed}-facets',witness,960,files)
    info=dict(seed=seed,source=source_meta,records=dict(stations=len(stations),events=len(records),
              facets=len(witness),bounds=len(rows),origins=source_meta['ordinary']),
              code={k:sha(HERE/k) for k in ('PLAN.md','DISK.md','disk.py','join.py','survey.py')},files=files)
    meta.write_text(json.dumps(info,indent=1)+'\n')
    print('completed',seed,info['records'],'elapsed s',time.monotonic()-started,
          'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    p.add_argument('runs',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--seed',type=int,choices=SEEDS)
    o=p.parse_args()
    if not __debug__:raise RuntimeError('assertions required')
    o.dest.mkdir(parents=True,exist_ok=True)
    for seed in SEEDS if o.seed is None else [o.seed]:
        survey(seed,o.release,o.runs,o.dest)
