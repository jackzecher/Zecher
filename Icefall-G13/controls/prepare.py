"""Regenerate the hydraulic fields and camera route using the source states.
Retain all non-hydrology arrays from the same seed. Does not evolve terrain."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys,struct,json,gzip,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'connected'))
import export,convey,itinerary
def repack(seed):
    src=Path(f'out/nominal/{seed}.bin');dst=Path(f'out/shore/nominal/{seed}.bin')
    dst.parent.mkdir(parents=True,exist_ok=True)
    h,data,A=convey.unpack(src)
    with np.load(f'release/{seed}/stage6.npz') as a:
        assert a['t']==0 and int(a['seed'])==int(seed)
        xy=a['xy']
        L={k:a['l_'+k] for k in ['rec','ocean','mode','w','Q','Qfast','H','len']}
        i=NS(t=0,mesh=NS(xy=xy,N=len(xy)),last=L,f=dict(sed=a['f_sed'],bed=a['f_bed']),ox=h['origin'][0],oy=h['origin'][1])
        tri=a['tri']
        # Final routing removes thin ice from hydraulic resistance. The saved
        # ice thickness itself is kept as a distinct physical field by the engine.
        thin=(L['H']<=5)&(L['H']>0)
        affected=int((thin&(L['mode']==2)&(L['Q']/3.156e7>=.008)).sum())
        L['H']=np.where(L['H']>5,L['H'],0.)
        wet=L['mode']==2
        assert np.array_equal(wet,(L['w']-i.f['bed']-L['H']>.05)&(L['ocean']==0)&(L['H']<=5))
        tri=tri[wet[tri].any(axis=1)]
        # Carry one value of hydraulic potential per vertex, capped by the
        # incident water body. The shoreline is clipped by the actual bed.
        w=L['w'][tri]
        cap=np.where(wet[tri],w,-1.e9).max(1)
        face=np.zeros((len(tri),3,4),'f4')
        face[:,:,:2]=xy[tri]-np.array(h['origin'])
        face[:,:,2]=np.minimum(w,cap[:,None])
        face[:,:,3]=wet[tri]
        assert np.all(np.isfinite(face))
        print('pond support',seed,'wet nodes',int(wet.sum()),'triangles',len(face),'thin ice pond channels',affected)
    # Native mode uses identical 0.05 m tolerance as the export.
    (X,Y,Z,W,Q),R=export.rivers(i)
    h['rivers']=R
    route=itinerary.places(xy,L['Q'],L['rec'],L['ocean'],L['mode'],h['origin'])
    h['places'][1]=dict(g='Largest basin outflow · upstream via storage',p=route)
    new=dict(rx=X-i.ox,ry=Y-i.oy,rz=Z,rw=W,rq=Q,rbank=i.sections[0],rmean=i.sections[1],rbend=i.bends)
    body=[];ptr=0;nonhydro=hashlib.sha256()
    for entry in h['fields']:
        name=entry['name'];n=int(np.prod(entry['shape']))*{'d8':1,'d16':2,'f4':4}[entry['enc']]
        if name in new:
            values=new.pop(name);assert np.isfinite(values).all()
            body.append(values.astype('<f4').tobytes());entry['shape']=[len(values)]
        else:
            body.append(data[ptr:ptr+n]);nonhydro.update(body[-1])
        ptr+=n
    assert ptr==len(data) and not new
    h['fields'].append(dict(name='pondFace',shape=list(face.shape),enc='f4'))
    body.append(face.tobytes())
    head=json.dumps(h).encode();head+=b' '*((-len(head))%4)
    dst.write_bytes(gzip.compress(struct.pack('<I',len(head))+head+b''.join(body),4,mtime=0))
    print(seed,len(R),len(X),'unchanged nonhydraulic arrays',nonhydro.hexdigest())
for seed in sys.argv[1:]:repack(seed)
