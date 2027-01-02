"""Check native terrain queries with an independent double-precision evaluator.

The samples include river banks, face edges, outer tile limits, random on-land
and offshore points. Coordinates use the same local frame at both precisions.
"""
import sys,argparse,base64,json,hashlib
from pathlib import Path
import numpy as np
from pack import HERE,ROOT,survey
from support import LinearTIN
ORIGIN=np.array([12800.,12800.])

def groups(viewer,seed,folder):
    hd,_,A=survey.load(viewer,seed,folder/'probe')
    v=A['nativeXYZ'].reshape(-1,3)
    f=A['nativeTri'].reshape(-1,3).astype('i4')
    model=LinearTIN(v[:,:2].astype(float),v[:,2].astype(float),f)
    rng=np.random.default_rng(20270101)
    trials={'uniform':rng.uniform(.002,25599.998,size=(65536,2))}
    mapped=v[f[rng.integers(0,len(f),32768)],:2].astype(float)
    trials['face_edges']=mapped[:,:2].mean(axis=1)
    trials['vertices']=mapped[:,0]
    # Exact and almost-exact tile boundaries at both near and far coordinates.
    a=rng.integers(0,1281,16384)*20.+rng.choice([0,.001,-.001],16384)
    b=rng.uniform(0.,25600.,16384)
    trials['tile_lines']=np.r_[np.c_[a,b],np.c_[b,a]].clip(0,25599.998)
    pos=np.c_[A['rx'],A['ry']].astype(float)
    i=np.concatenate([np.arange(j,k-1) for j,k,_ in hd['rivers']])
    direction=pos[i+1]-pos[i]
    norm=np.hypot(*direction.T)
    normal=direction[:,::-1]*[-1.,1.]/norm[:,None]
    mid=.5*(pos[i]+pos[i+1])
    width=.5*(A['rw'][i]+A['rw'][i+1])
    trials['banks']=np.r_[mid-normal*width[:,None],mid,mid+normal*width[:,None]]
    refs={}
    for name,pts in trials.items():
        pts=(pts-ORIGIN).astype('f4').astype(float)+ORIGIN
        pts=pts[((pts>=0.)&(pts<25600.)).all(axis=1)]
        refs[name]=(pts,model(pts))
    return refs

def query(p,xy):
    code="""data=>{
       const xy=new Float64Array(Uint8Array.from(atob(data),s=>s.charCodeAt(0)).buffer);
       const v=ISL.survey(xy,.05,[12800,12800],true);
       const a=new Float32Array(xy.length/2);
       for(let k=0;k<a.length;k++) a[k]=v[4*k+2];
       let s='';const bytes=new Uint8Array(a.buffer);
       for(let k=0;k<bytes.length;k+=16384)s+=String.fromCharCode(...bytes.subarray(k,k+16384));
       return btoa(s);
    }"""
    raw=p.evaluate(code,base64.b64encode(xy.astype('<f8').tobytes()).decode())
    return np.frombuffer(base64.b64decode(raw,validate=True),'<f4')

def main(args):
    refs=groups(args.html,args.seed,args.out)
    reader=survey.Reader(args.html,args.seed)
    try:
        report=dict(seed=args.seed,viewer_sha256=hashlib.sha256(args.html.read_bytes()).hexdigest(),
                    profile=reader.p.evaluate('ISL.D.nativeProfile'),browser=reader.b.version,
                    route=reader.p.evaluate('ISL.D.h.surface_trial'),checks={})
        for name,(pts,expected) in refs.items():
            z=query(reader.p,pts)
            ok=np.isfinite(z)
            err=np.abs(z[ok]-expected[ok])
            worst=int(np.argmax(err)) if len(err) else None
            r=dict(queries=len(pts),missing=int((~ok).sum()),
                   missing_examples=pts[~ok][:4].tolist(),
                   err_m_p50_p99_max=np.percentile(err,[50,99,100]).tolist() if len(err) else [],
                   above_1mm=int((err>.001).sum()),
                   worst_xy=pts[ok][worst].tolist() if len(err) else None)
            report['checks'][name]=r
            print(name,r,flush=True)
        (args.out/f'{args.seed}-compare.json').write_text(json.dumps(report,allow_nan=False,indent=2)+'\n')
        if any(v['missing'] or v['above_1mm'] for v in report['checks'].values()):
            raise ArithmeticError('Native display deviates from the packed triangular bed')
    finally:
        reader.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('html',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    main(p.parse_args())
