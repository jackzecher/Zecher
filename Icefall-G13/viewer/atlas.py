"""Make a CPU-only watershed explorer from final simulation states, no map tiles."""
import sys,base64,json,gzip
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'engine'))
import form,export,kinds
def chart(path):
    I=form.Island.load(path,'/tmp/icefall-post')
    with np.load(path) as t:
        I.last={k[2:]:t[k] for k in t.files if k.startswith('l_')};I.expo=t['expo']
    I.rainN=I.mesh.node(I.R)
    f,L,M=I.f,I.last,I.mesh
    export.window(I)
    x0,y0=I.ox,I.oy
    n=1280; sy=slice(y0//20,y0//20+n);sx=slice(x0//20,x0//20+n)
    def sample(v): return M.grid(1920,v)[sy,sx].copy()
    # All height samples are linear interpolation, same origin and orientation as the 3-D model.
    z=sample(f['bed'])
    _=M.maps[1920]
    mode=L['mode'];oc=L['ocean']>0; rec=L['rec'];q=L['Q']/3.156e7
    w=sample(np.maximum(np.where(mode==2,L['w'],f['bed']),np.where(oc,0.,-1e5)))
    pond=sample((mode==2).astype(float))>.5
    wet=sample(oc.astype(float))>.5
    cells,_,_,eco=kinds.kinds(I,with_habitat=True)
    # Encode classes separately from elevation. A 20 m pixel never steers flow.
    t,wa,wb=M.maps[1920];near=M.tri[t,np.where(wa>=wb,np.where(wa>=1-wa-wb,0,2),np.where(wb>=1-wa-wb,1,2))].reshape(1920,1920)[sy,sx]
    cover=cells[near].astype('uint8')
    cover[(cover<2)&~(wet|pond)]=11
    cover[wet]=0;cover[pond&~wet]=1
    # Choose the strongest incoming LAND donor of each receiver including lake storage nodes.
    node=np.flatnonzero((~oc)&(q>=.008)&(rec!=np.arange(M.N)))
    raw=np.union1d(node,rec[node])
    link=np.full(M.N,-1,np.int32);link[raw]=np.arange(len(raw))
    target=link[rec[raw]];target[oc[raw]|(raw==rec[raw])]=-1
    xy=M.xy[raw]-np.array([x0,y0])
    depth=np.maximum(0,L['w'][raw]-f['bed'][raw]-L['H'][raw])
    a=np.arange(len(target)); ids=a[target>=0]
    if not len(ids): raise ValueError('No mapped streams on this map, use the general viewer.')
    outlets=ids[oc[rec[raw[ids]]]]
    pick=int(outlets[np.argmax(q[raw[outlets]])]) if len(outlets) else int(ids[np.argmax(q[raw[ids]])])
    streams=np.stack([xy[:,0],xy[:,1],np.where(oc[raw],0.,L['w'][raw]-L['H'][raw]),q[raw],target,np.minimum(depth,65535.),np.where(oc[raw],-1,mode[raw]),L['Qfast'][raw]/3.156e7],axis=1).astype('<f4')
    if not np.isfinite(streams).all():raise ValueError('Nonfinite river observation')
    # Keep the most upstream identifiable point for each reach. Discharge, not line width, controls the profile.
    zq=np.rint(z*4).astype(np.int32)
    if zq.min()<-32767 or zq.max()>32767:raise ValueError('height packing overflow')
    stream=export.enc16(zq)+cover.tobytes()+streams.tobytes()
    return dict(seed=I.seed,now=I.t,origin=[x0,y0],n=n,count=len(raw),pick=pick,
            area=round(float(M.area[~oc].sum()/1e6),2),peak=int(round(f['bed'].max())),
            blob=base64.b64encode(gzip.compress(stream,6,mtime=0)).decode())
if __name__=='__main__':
    records=[chart(f) for f in sys.argv[2:]]
    out=Path(sys.argv[1]); out.write_text((HERE/'atlas.html').read_text().replace('/*DATA*/',json.dumps(records,separators=(',',':'))))
    print(out,out.stat().st_size,flush=True)
