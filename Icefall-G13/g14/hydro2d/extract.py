"""Extract local beds from the WebGL observer. No contact or height correction."""
import argparse,base64,sys,json,hashlib
from pathlib import Path
import numpy as np
from flume import HERE,ROOT,OUT
sys.path.insert(0,str(HERE.parent/'flow'))
import survey

# Independent review 513cbcba97c0c6d843fc73136236cc13a408dab6.
# These describe observer locations. Never imported by the generator or viewer.
FEATURES={281115:[(14303,.14761904761904762),(26036,.1271186440677966),(32208,.5)],
          321492:[(8146,.7155555555555555),(17446,.9638297872340426),(11974,.3761261261261261)]}

def select(seed,A,R):
    idx=np.concatenate([np.arange(a,b-1) for a,b,_ in R])
    d=np.hypot(A['rx'][idx+1]-A['rx'][idx],A['ry'][idx+1]-A['ry'][idx])
    rng=np.random.default_rng(20270101+seed)
    edges=np.r_[0.,np.cumsum(d)]
    dist=rng.uniform(0.,edges[-1],size=9)
    cell=edges.searchsorted(dist,'right')-1
    f=(dist-edges[cell])/d[cell]
    return FEATURES[seed]+[(int(i),float(t)) for i,t in zip(idx[cell],f)]

READ="""raw=>{
 const xy=new Float64Array(Uint8Array.from(atob(raw),s=>s.charCodeAt(0)).buffer);
 const m=ISL.survey(xy,.05,[12800,12800]);
 const b=new Uint8Array(m.buffer,m.byteOffset,xy.length*8);let out='';
 for(let j=0;j<b.length;j+=16384)out+=String.fromCharCode(...b.subarray(j,j+16384));
 return btoa(out);
}"""

def extract(reader,A,i,t,dx,factor):
    def xy(k):return np.array([A['rx'][k],A['ry'][k]])
    p=xy(i);delta=xy(i+1)-p
    ell=float(np.linalg.norm(delta))
    f=delta/ell
    center=p+t*delta
    def val(k):return A[k][i]+t*(A[k][i+1]-A[k][i])
    width=float(val('rw'))
    side=np.ceil(max(3.,3.*width)*10)/10*factor
    x=np.arange(round(6./dx))*dx-3.+dx/2
    y=np.arange(round(2*side/dx))*dx-side+dx/2
    xy=center+x[None,:,None]*f+y[:,None,None]*np.array([-f[1],f[0]])
    flat=xy.reshape(-1,2)
    r=[]
    for j in range(0,len(flat),131072):
        src=base64.b64encode(flat[j:j+131072].astype('<f8').tobytes()).decode()
        result=base64.b64decode(reader.p.evaluate(READ,src),validate=True)
        r.append(np.frombuffer(result,'<f4').reshape(-1,4))
    v=np.vstack(r).reshape(len(y),len(x),4)
    if not np.isfinite(v).all() or (v[:,:,2]<0).any():raise ArithmeticError('unusable survey')
    if np.max(abs(v[:,:,0].astype(float)+v[:,:,2]-v[:,:,1]))>.00025:raise ArithmeticError('stage encoding')
    # Geometric test only. No water parameter was used to modify the ground.
    return dict(z=v[:,:,0],display_depth=v[:,:,2],lead_clast=v[:,:,3],dx=float(dx),i=i,t=t,
                segment_m=ell,position=center,along=f,half_width=width,q=float(A['rq'][i]),
                slope=float((A['rz'][i]-A['rz'][i+1])/ell),across=y,down=x)

def main(seed,html,out,factor=1):
    hd,_,A=survey.load(html,seed,out/'base')
    sites=select(seed,A,hd['rivers'])
    file_id=hashlib.sha256(html.read_bytes()).hexdigest()
    manifest=dict(seed=seed,viewer_sha256=file_id,sites=sites,width_factor=factor)
    path=out/'manifest.json'
    if path.exists() and json.loads(path.read_text())!=json.loads(json.dumps(manifest)):
        raise ValueError('different inputs')
    path.write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    reader=survey.Reader(html,seed)
    try:
        for j,(i,t) in enumerate(sites):
            for dx in (.1,.05):
                dest=out/f'{j:02d}-{round(dx*100)}.npz'
                if dest.is_file():continue
                item=extract(reader,A,i,t,dx,factor)
                tmp=dest.with_suffix('.tmp.npz')
                np.savez_compressed(tmp,**item)
                tmp.replace(dest)
                print(j,i,dx,item['z'].shape,'q',item['q'],'slope',item['slope'],flush=True)
    finally:reader.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seed',type=int)
    p.add_argument('html',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--factor',type=int,choices=[1,2],default=1)
    a=p.parse_args()
    main(a.seed,a.html,a.out,a.factor)
