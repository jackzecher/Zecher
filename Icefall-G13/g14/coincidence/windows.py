"""Export four fixed 60 m windows and a second, deliberately generous head check."""
from argparse import ArgumentParser
from audit import HERE, EVIDENCE, fetch, at, linked, compare, Path, math, json
import gzip

def summary(folder,seed):
    bounds=at(folder,seed,'bounds')
    times=at(HERE.parent/'lakes/combo',seed,'duration')
    events=at(folder,seed,'events')
    leader,=[v for v,row in events.items() if 'leader' in row['tags']]
    report={}
    for key in ('s2','added'):
        pool=[v for v in times if times[v]['s2_30']=='335' and (key=='s2' or times[v]['s1_30']!='335')]
        usable=[v for v in pool if bounds[v]['energy']]
        def top(ids,k):
            v=max(sorted(ids),key=lambda i:float(bounds[i][k]))
            return [v,float(bounds[v][k])]
        h=top(usable,'energy')
        drop=top(pool,'loss40')
        far=top(pool,'loss60')
        span=math.sqrt(120*h[1])
        assert span<=40.
        report[key]=dict(n=len(pool),usable=len(usable),max_head=h,max_relief40=drop,max_relief60=far,
                         horizontal_range=span,double_allowance_m=h[1]+drop[1])
    return report,[report['added']['max_relief60'][0],leader]


def prepare(path,seed,dest,ids):
    import numpy as np
    from join import sha
    file=path/str(seed)/'stage6.npz'
    assert sha(file)==fetch(dest/f'{seed}.json')['source']['archive']
    bounds=at(dest,seed,'bounds')
    with np.load(file) as f:
        xyz=f['xy']
        z=f['f_bed']
        tri=f['tri']
        rec=f['l_rec']
    patches={}
    for origin in ids:
        # Independent bounding boxes without the survey's centroid tree.
        point=xyz[origin]
        chosen=np.ones(len(tri),bool)
        for j in range(2):
            coord=xyz[:,j]
            val=coord[tri]-point[j]
            chosen&=(np.min(val,axis=1)<=60.)&(np.max(val,axis=1)>=-60.)
        ix=np.flatnonzero(chosen)
        row=bounds[origin]
        assert all(int(row[key]) in ix for key in ('triangle','face40','face60'))
        donors=int(row['donor'])
        chain=[donors,origin]
        for _ in range(100):
            j=rec[chain[-1]]
            if j==chain[-1]:break
            chain.append(int(j))
            if np.linalg.norm(xyz[j]-point)>60.:break
        nodes=sorted(set(tri[ix].flatten())|set(chain))
        patches[origin]=dict(chain=chain,vertices={int(i):[*map(float,xyz[i]-point),float(z[i]-z[origin])] for i in nodes},
                              faces={int(j):list(map(int,tri[j])) for j in ix})
    p=dest/f'{seed}-windows.json.gz'
    if p.exists():raise FileExistsError(p)
    p.write_bytes(gzip.compress((json.dumps(patches,separators=(',',':'))+'\n').encode(),mtime=0))


def check(seed,dest,ids):
    bounds=at(dest,seed,'bounds')
    nodes=json.loads(gzip.decompress((dest/f'{seed}-windows.json.gz').read_bytes()))
    assert set(nodes)==set(map(str,ids))
    for i in ids:
        a=nodes[str(i)]
        assert a['vertices'][str(i)]==[0.,0.,0.]
        assert a['chain'][1]==i and a['chain'][0]==int(bounds[i]['donor'])
        for n in (40,60):
            # Sample each source triangle on barycentric lattice at 1/64
            # intervals. This is a lower bound on available relief.
            z=0.
            for tri in a['faces'].values():
                p,q,r=[a['vertices'][str(v)] for v in tri]
                for j in range(65):
                    t=j/64.
                    x=p[0]*(1-t)+q[0]*t
                    y=p[1]*(1-t)+q[1]*t
                    h=p[2]*(1-t)+q[2]*t
                    for k in range(65-j):
                        u=k/64.
                        if (x+u*(r[0]-p[0]))**2+(y+u*(r[1]-p[1]))**2<=n*n:
                            z=max(z,-h-u*(r[2]-p[2]))
            loss=float(bounds[i]['loss'+str(n)])
            assert z<=loss+1e-7
            print(i,n,round(z,4),round(loss,4))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=EVIDENCE)
    p.add_argument('--release',type=Path)
    o=p.parse_args()
    info={}
    for seed in (281115,321492):
        report,ids=summary(o.folder,seed)
        info[str(seed)]=report
        if o.release:prepare(o.release,seed,o.folder,ids)
        check(seed,o.folder,ids)
    out=o.folder/'head.json'
    if o.release:
        with out.open('x') as f:json.dump(info,f,indent=1)
    assert fetch(out)==info
    print(info)
