"""Trace the highest-discharge native basin. Receivers through ponds stay on the route.
This creates camera bookmarks only. The nominal 3D stream drawing starts later than the catchment.
"""
from pathlib import Path
import numpy as np
import hashlib,json,struct,gzip,sys,csv
def places(xy,q,rec,oc,mode,origin):
    sea=oc.astype(bool)
    mouths=np.flatnonzero((~sea)&sea[rec])
    if not mouths.size:return []
    ids=np.flatnonzero((~sea)&(rec!=np.arange(len(q))))
    # Resolve any Q ties at the lowest node id. No edits to edges.
    ix=ids[np.lexsort((-ids,q[ids],rec[ids]))]
    last=np.r_[rec[ix[:-1]]!=rec[ix[1:]],True]
    best=np.full(len(rec),-1,int);best[rec[ix[last]]]=ix[last]
    nodes=[int(mouths[q[mouths].argmax()])]
    while best[nodes[-1]]>=0:
        nodes.append(int(best[nodes[-1]]))
        if len(nodes)>len(q):raise ValueError('cyclic drainage')
    path=xy[nodes]-np.array(origin)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    result=[]
    for k,w in enumerate(np.linspace(0,d[-1],7)):
        m=int(np.argmin(abs(d-w)))
        i=nodes[m]
        x,y=map(float,path[m])
        u,v=path[min(m+4,len(nodes)-1)]-path[max(m-4,0)]
        yaw=float(np.rad2deg(np.arctan2(u,v)))
        flow=q[i]/3.156e7
        cap='catchment head' if k==6 else ('through storage' if mode[i]==2 else ('beneath ice' if mode[i]==1 else f'{flow:.3f} m³/s'))
        result.append(dict(n=f'{d[m]/1000:.2f} km upstream · {cap}',c=dict(x=x,y=y,d=660,pitch=38,yaw=yaw),node=i))
    return result
def upgrade(seed):
    src=Path(f'out/{seed}.bin');dst=Path('out/navigation')/src.name
    dst.parent.mkdir(exist_ok=True)
    raw=gzip.decompress(src.read_bytes());k=struct.unpack_from('<I',raw)[0]+4
    h=json.loads(raw[4:k])
    with np.load(f'release/{seed}/stage6.npz') as a:
        result=places(a['xy'],a['l_Q'],a['l_rec'],a['l_ocean'],a['l_mode'],h['origin'])
    before=h['places'][1]['p'];h['places'][1]['p']=result
    h['places'][1]['g']='Largest basin outflow · upstream via storage'
    x=json.dumps(h).encode();x+=b' '*((-len(x))%4)
    content=struct.pack('<I',len(x))+x+raw[k:]
    dst.write_bytes(gzip.compress(content,6,mtime=0))
    verify=gzip.decompress(dst.read_bytes())
    assert verify[len(x)+4:]==raw[k:]
    with open(f'evidence/validation/{seed}-river.csv') as f:
        trace=[int(v['node']) for v in csv.DictReader(f)]
    assert result[-1]['node']==trace[0] and result[0]['node']==trace[-1]
    assert all(r['node'] in trace for r in result)
    print(seed,'camera route only',before[-1]['n'],'=>',result[-1]['n'],'same data SHA256',hashlib.sha256(raw[k:]).hexdigest())
    del raw,verify,content
if __name__=='__main__':
    for seed in sys.argv[1:]:upgrade(seed)
