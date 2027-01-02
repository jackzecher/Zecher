"""Sample the fixed rendered substrate for a nested family of channel grids.

The 5 cm footprint is identical to the G13 observer. No inspection results or
failure coordinates are inputs. Runs from the project directory using the
published two-island HTML file alone. Cache is restartable at batch boundaries.
"""
from pathlib import Path
import re, hashlib, sys, time, base64, json, argparse, os
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'connected'), str(ROOT/'controls')]
from convey import unpack
from paths import Reader

DEMO = ROOT.parent/'demo/Icefall-G13.html'
WORK = ROOT/'runs/g14-water'

def load(html, seed, folder):
    source = Path(html).read_bytes()
    m = re.search(rb'<script type="text/plain" id="d'+str(seed).encode()+rb'">([a-zA-Z0-9+/=]+)</script>',source)
    if not m:
        raise ValueError(f'No packed island for seed {seed}')
    raw = base64.b64decode(m[1], validate=True)
    folder.mkdir(exist_ok=True,parents=True)
    binary = folder/f'{seed}.bin'
    if not binary.exists() or binary.read_bytes()!=raw:
        tmp = binary.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_bytes(raw)
        tmp.replace(binary)
    return unpack(binary)

def layout(A, links, factor):
    n=len(A['rx'])
    length = np.hypot(np.diff(A['rx']),np.diff(A['ry']))
    bins=np.maximum(1,np.ceil(length)).astype(int)
    counts=np.r_[bins*factor,1]
    ends=np.zeros(n,bool)
    for a,b,c in links:
        if not a+1<b<=n:
            raise ValueError('Invalid reach')
        counts[b-1]=1
        ends[b-1]=True
    offsets=np.r_[0,counts.cumsum()]
    if np.any(length[~ends[:-1]]<1.e-4):
        raise ValueError('Degenerate segment')
    return offsets

def profiles(A, offsets, start, stop):
    k=np.arange(start,stop)
    i=np.searchsorted(offsets,k,'right')-1
    t=(k-offsets[i])/(offsets[i+1]-offsets[i])
    j=np.minimum(i+1,len(offsets)-2)
    def field(name):
        return A[name][i]+(A[name][j]-A[name][i])*t
    # Endpoints use the adjacent tangent, interior knots the centered chord.
    left=np.where((t==0)&(i>0)&(offsets[i]-offsets[i-1]>1),i-1,i)
    right=np.where(offsets[i+1]-offsets[i]>1,j,i)
    ux=A['rx'][right]-A['rx'][left]
    uy=A['ry'][right]-A['ry'][left]
    norm=np.hypot(ux,uy)
    if np.any(norm==0):
        raise ValueError('Undefined tangent')
    return np.stack((field('rx'),field('ry'),ux/norm,uy/norm,field('rw'),field('rbend')),axis=1)

READ_JS = """([raw,m])=>{
    const rows=new Float64Array(Uint8Array.from(atob(raw),a=>a.charCodeAt(0)).buffer);
    const n=rows.length/6, points=new Float64Array(n*m*2);
    for(let j=0;j<n;j++){
        const p=6*j;
        for(let a=0;a<m;a++){
            const u=2*a/(m-1)-1, s=(u+rows[p+5]*(1-u*u))*rows[p+4], k=2*(j*m+a);
            points[k]=rows[p]-s*rows[p+3];
            points[k+1]=rows[p+1]+s*rows[p+2];
        }
    }
    const values=ISL.survey(points,.05,[12800,12800],true);
    const narrow=new Float32Array(2*n*m);
    for(let k=0;k<n*m;k++){
        narrow[2*k]=values[4*k+2];
        narrow[2*k+1]=values[4*k+3];
    }
    const bytes=new Uint8Array(narrow.buffer);
    let s='';
    for(let j=0;j<bytes.length;j+=32768)s+=String.fromCharCode(...bytes.subarray(j,j+32768));
    return btoa(s);
}"""

def prefix(seed,factor,panels):
    return f'{seed}-n{factor}-m{panels}'

def survey(args):
    start=time.perf_counter()
    html=args.html
    root=args.out
    m=args.panels+1
    seed=args.seed
    hd,_,A=load(html,seed,root/'base')
    offsets=layout(A,hd['rivers'],args.factor)
    folder=root/prefix(seed,args.factor,args.panels)
    folder.mkdir(exist_ok=True)
    signature=hashlib.sha256(Path(html).read_bytes()+Path(__file__).read_bytes()).hexdigest()
    header=dict(seed=seed,html_and_program=signature,sections=int(offsets[-1]),
                factor=args.factor,panels=args.panels,block=args.batch,footprint=.05)
    manifest=folder/'provenance.json'
    if manifest.exists() and json.loads(manifest.read_text())!=header:
        raise ValueError('Observation inputs changed. Use another output folder')
    manifest.write_text(json.dumps(header,indent=2))
    print('starting',header,flush=True)
    observer=Reader(html,seed)
    done=0; hits=0; batches=0
    try:
        for j in range(0,offsets[-1],args.batch):
            k=min(j+args.batch,offsets[-1])
            path=folder/f'{j:09d}.bin'
            if path.exists() and path.stat().st_size==(k-j)*m*8:
                hits+=k-j
                continue
            p=profiles(A,offsets,j,k)
            data=observer.p.evaluate(READ_JS,[base64.b64encode(p.astype('<f8').tobytes()).decode(),m])
            b=base64.b64decode(data,validate=True)
            v=np.frombuffer(b,'<f4').reshape(k-j,m,2)
            if not np.all(np.isfinite(v)) or v[:,:,1].min()<0:
                raise ArithmeticError('invalid returned observation')
            temp=path.with_suffix('.part')
            temp.write_bytes(b)
            temp.replace(path)
            done+=k-j
            batches+=1
            if batches<=3 or batches%10==0:
                print(k,'/',offsets[-1],round(time.perf_counter()-start,2),'s',int(done*m/(time.perf_counter()-start)),'samples/s',flush=True)
            if args.batches and batches>=args.batches:
                return
    finally:
        observer.close()
    print('complete',seed,done,hits,round(time.perf_counter()-start,2),flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('seed',type=int)
    cli.add_argument('--html',type=Path,default=DEMO)
    cli.add_argument('--out',type=Path,default=WORK)
    cli.add_argument('--factor',type=int,default=20)
    cli.add_argument('--panels',type=int,default=24)
    cli.add_argument('--batch',type=int,default=8192)
    cli.add_argument('--batches',type=int)
    options=cli.parse_args()
    if options.factor<2 or options.panels<4 or options.panels%2 or options.batch<1:
        cli.error('factor >= 2, even panels >= 4 and a positive batch size required')
    survey(options)
