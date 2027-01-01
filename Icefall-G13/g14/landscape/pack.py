"""Serialize the full final TINs. Keep metric coordinates and actual connectivity."""
import numpy as np
from pathlib import Path
from numba import njit
import argparse,base64,gzip,json,sys,time,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'validation'))
import measure
D=Path(__file__).resolve().parent

@njit(cache=True)
def normals(v,tri):
    out=np.zeros((len(v),3))
    for i,j,k in tri:
        x,y,z=v[i]
        a,b,c=v[j,0]-x,v[j,1]-y,v[j,2]-z
        d,e,f=v[k,0]-x,v[k,1]-y,v[k,2]-z
        u,w,m=b*f-c*e,c*d-a*f,a*e-b*d
        if m<=0:raise ValueError('reversed triangle')
        for n in (i,j,k):
            out[n,0]+=u;out[n,1]+=w;out[n,2]+=m
    for i in range(len(v)):
        s=np.sqrt(out[i,0]**2+out[i,1]**2+out[i,2]**2)
        for j in range(3):out[i,j]/=s
    return out

@njit(cache=True)
def skylight(v,dem):
    # Elevation angles for two oblique lights and a hemispheric sky estimate.
    # This resampled bed is used ONLY to approximate distant light visibility.
    light=np.empty((len(v),3),np.uint8)
    ray=np.arange(12)*np.pi/6
    X=np.cos(ray);Y=-np.sin(ray)
    n=len(dem)
    for i in range(len(v)):
        x=(v[i,0]+19200)/20.-.5
        y=(19200-v[i,1])/20.-.5
        z=v[i,2];sky=0.
        for k in range(12):
            b=0.;t=1.
            while t<=450:
                u=x+X[k]*t;w=y+Y[k]*t
                if min(u,w)<0 or max(u,w)>=n-1:break
                j,l=int(u),int(w)
                a,c=u-j,w-l
                p=(dem[l,j]*(1-a)+a*dem[l,j+1])*(1-c)+(dem[l+1,j]*(1-a)+a*dem[l+1,j+1])*c
                b=max(b,(p-z)/(20*t))
                t+=max(1.,t*.11)
            sky+=1./(1.+b*b)
            if k==5 or k==1:
                light[i,0 if k==5 else 1]=round(255*min(1.,max(0.,(.66-b)/.2)))
        light[i,2]=round(255*sky/12.)
    return light

def morton(x):
    x=x.astype(np.uint32)
    for shift,mask in ((8,0x00ff00ff),(4,0x0f0f0f0f),(2,0x33333333),(1,0x55555555)):
        x=(x|(x<<shift))&mask
    return x

def fields(path,seed,score,base):
    if measure.digest(path)!=score['stages'][-1]['sha256']:raise ValueError('input hash')
    with np.load(path) as f:
        assert int(f['seed'])==seed and f['pitch']==20 and f['step']==865
        xy,z,tri,s,k,q,r,m,o=[f[key] for key in ('xy','f_bed','tri','f_sed','l_K','l_Q','l_rec','l_mode','l_ocean')]
    if not all(np.isfinite(a).all() for a in (xy,z,s,k,q)):raise ValueError('missing')
    v=np.column_stack((xy-19200.,z));q=q/31560000.
    controls=measure.Field(xy,tri,0.,1920,20.)(z)
    print('grid',v.shape,flush=True)
    x=normals(v,tri)
    b=np.rint(1000*v).astype(np.int32)
    vertex=b.astype(np.float64)*.001
    err=abs(v-vertex).max(axis=0)
    if err.max()>.000501:raise ValueError('precision')
    normals(vertex,tri)
    sun=skylight(v,controls)
    print('light',flush=True)
    if s.min()<0. or q.min()<0.:raise ArithmeticError('invalid')
    # Pack columns separately to maintain neighbourhood correlation.
    key=morton(xy[:,0])|(morton(xy[:,1])<<1)
    order=np.argsort(key,kind='stable')
    inv=np.empty(len(v),np.int32);inv[order]=np.arange(len(v))
    f=inv[tri]
    f=np.take_along_axis(f,(np.argmin(f,axis=1)[:,None]+np.arange(3)[None,:])%3,axis=1)
    f=f[np.argsort(f[:,0],kind='stable')]
    delta=lambda u:np.diff(u.astype('<i4'),prepend=np.int32(0)).astype('<i4')
    planes=lambda u:np.ascontiguousarray(u).view('u1').reshape(len(u),-1).T.tobytes()
    raw=bytearray()
    for u in b.T:raw+=planes(delta(u[order]))
    for u in [s,k,q]:raw+=planes(u[order].astype('<f4'))
    for u in (*np.rint(x*127).astype(np.int8).T,*sun.T,np.where(o,3,m).astype(np.uint8)):
        raw+=u[order].tobytes()
    raw+=planes(delta(f[:,0]))
    for u in (f[:,1],f[:,2]):raw+=planes((u-f[:,0]).astype('<i4'))
    # The regular nearest-domain height oracle is only for browser verification.
    checks=np.random.default_rng(1116).integers(230,1690,(128,2))
    checks=[[float(j*20-19190),float(19190-i*20),float(controls[i,j])] for i,j in checks]
    g=score['maturity']['gentle_60']
    presets=[]
    def site(name,loc,d,a,tilt):
        presets.append([name,round(loc[0],2),round(loc[1],2),d,a,tilt])
    if base:
        dry=(m==0)&(o==0)&(z>0)
        steep=np.argmax(np.where(dry&dry[r]&(q>=.03),z-z[r],-np.inf))
        site('Island',[0,0],28900,18,56)
        site('Interior',[0,0],5600,-25,39)
        site('Summit',v[z.argmax()],3600,25,27)
        site('Lowland',[g['interior_point_E_m'],g['interior_point_N_m']],4600,42,40)
        site('Steep reach',v[steep],1550,18,50)
        if seed==281115:site('Basin',[2400,-2000],3600,22,52)
    audit=dict(source=score['stages'][-1]['sha256'],nodes=len(v),faces=len(f),
               quantization_m=err.tolist(),payload=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
               min_m=float(z.min()),crest_m=float(z.max()),checks=checks,sites=presets)
    return audit,raw

def pack(root,scores,out,seed,key):
    t=time.monotonic();out.mkdir(parents=True,exist_ok=True)
    config=json.loads((scores/f'{key}-{seed}'/'score.json').read_text())
    stat,payload=fields(root/str(seed)/'stage6.npz',seed,config,key=='G13')
    data=gzip.compress(payload,compresslevel=4,mtime=0)
    stat.update(compressed=len(data),gzip_sha256=hashlib.sha256(data).hexdigest())
    (out/f'{key}-{seed}.gz').write_bytes(data)
    (out/f'{key}-{seed}.json').write_text(json.dumps(stat,separators=(',',':'))+'\n')
    print(key,seed,len(data),round(time.monotonic()-t,2),flush=True)

def build(out,seed):
    info={};encoded={}
    for key in ('G13','F1'):
        info[key]=json.loads((out/f'{key}-{seed}.json').read_text())
        src=(out/f'{key}-{seed}.gz').read_bytes()
        if hashlib.sha256(src).hexdigest()!=info[key]['gzip_sha256']:raise ValueError('transport')
        encoded[key]=base64.b64encode(src).decode()
    html=(D/'range.html').read_text()
    for k,v in [('STYLE',(D/'range.css').read_text()),('JS',(D/'range.js').read_text()),
                ('SEED',str(seed)),('INFO',json.dumps(info)),('DATA',json.dumps(encoded))]:
        if '{{'+k+'}}' not in html:raise ValueError(k)
        html=html.replace('{{'+k+'}}',v)
    (out/f'Icefall-Relief-{seed}.html').write_text(html)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seed',type=int);p.add_argument('out',type=Path)
    p.add_argument('--key',choices=['G13','F1']);p.add_argument('--root',type=Path)
    p.add_argument('--scores',type=Path)
    a=p.parse_args()
    if a.key:pack(a.root,a.scores,a.out,a.seed,a.key)
    else:build(a.out,a.seed)
