"""Longitudinal bed survey across each reach. Stage varies independently of the geometric knots.
Uses SI units, fixed max along-path pitch and local sections oriented normal to each straight part.
For free flow maintain the same friction demand as the local normal-flow section. Backwater
uses a horizontal upstream envelope. This is a quasi-steady estimate, not a dynamic routing model.
"""
import numpy as np,sys,os,gzip,json,hashlib,struct,base64,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'connected'))
from convey import invert,pond,unpack
seed=sys.argv[1]
step=float(os.getenv('SUB_PITCH','1.0'))
m=11
origin=os.getenv('OBS_SOURCE','shore')
src=Path(f'out/{origin}/{seed}.bin')
html=src.with_name('Icefall-G13.html')
hd,body,A=unpack(src)
R=hd['rivers']
n=len(A['rx'])
ds=np.hypot(np.diff(A['rx']),np.diff(A['ry']))
count=np.r_[np.maximum(1,np.ceil(ds/step)).astype(int),1]
for a,b,c in R:count[b-1]=1
p=np.r_[0,np.cumsum(count)]
i=np.repeat(np.arange(n),count)
j=np.minimum(i+1,n-1)
t=(np.arange(len(i))-p[i])/count[i]
def interp(k):return A[k][i]+t*(A[k][j]-A[k][i])
def grad(k):return A[k][j]-A[k][i]
w=interp('rw'); bend=interp('rbend')
ref=interp('rz');normal=interp('rmean');bank=interp('rbank')
stage=ref.copy();stage[p[:-1]]+=A['rise']
area=np.zeros_like(stage);area[p[:-1]]=A['area']
keep=np.flatnonzero(t>0)
f=i[keep];x=interp('rx')[keep];y=interp('ry')[keep]
tx,ty=grad('rx')[keep]/ds[f],grad('ry')[keep]/ds[f]
assert np.allclose(tx*tx+ty*ty,1)
u=np.linspace(-1,1,m)
N=len(keep)
print('seed',seed,'streamwise observations',N,'panels',m-1,'spacing',step,flush=True)
errmax=0;lagstats=0;low=0;high=0
# The prerelease bed survey is independent of hydraulic head. Reuse a
# byte-identical request only when all material arrays and the underlying
# observer agree. Invalidate every block whose spatial support could have
# been affected by a change in the channel footprint.
base=None;uncertain=np.zeros(N,bool);reused=0
if origin=='shore' and os.getenv('REUSE_PROFILE')=='1':
    baseline=Path('out/rebuild')/src.name
    base=hashlib.sha256(baseline.with_name(html.name).read_bytes()).hexdigest()
    h0,b0,a0=unpack(baseline)
    def shared(h,d):
        x=0;result={}
        for e in h['fields']:
            k=int(np.prod(e['shape']))*{'d8':1,'d16':2,'f4':4}[e['enc']]
            if e['enc']!='f4':result[e['name']]=hashlib.sha256(d[x:x+k]).hexdigest()
            x+=k
        return result
    assert shared(hd,body)==shared(h0,b0)
    assert all(np.array_equal(A[k],a0[k]) for k in ('rx','ry','rq')) and R==h0['rivers']
    assert all(hd[k]==h0[k] for k in hd.keys() if k!='fields')
    # Adjacent segments can affect the distance-based clast mask up to
    # two half-widths away. Use a conservative bounding rectangle.
    changed=A['rw']!=a0['rw']
    for b in np.flatnonzero(changed[1:]|changed[:-1]):
        rad=2*max(A['rw'][b:b+2].max(),a0['rw'][b:b+2].max())+0.1
        maybe=np.ones(N,bool)
        for attr,pts in [('rx',x),('ry',y)]:
            v=A[attr][b:b+2]
            maybe&=(pts>=v.min()-rad-w[keep])&(pts<=v.max()+rad+w[keep])
        uncertain|=maybe
    print('updated widths',int(changed.sum()),'potentially affected surveys',int(uncertain.sum()),flush=True)
    del b0,a0

storage=[]
# Preserve endpoint solutions computed with 32 panels. Interpolate the original
# curvature and the normal-flow target at each new survey. No centerline changes.
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
 pg=b.new_page(viewport={'width':320,'height':420},offline=True)
 pg.add_init_script("const base=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:base(f)")
 pg.goto(html.resolve().as_uri(),timeout=240000);pg.wait_for_function('()=>window.ISL&&ISL.ready&&ISL.D',timeout=240000)
 pg.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s)}',seed)
 assert pg.evaluate('String(ISL.D.id)')==seed
 cache=Path('out/controls')/('profile-'+seed)
 cache.mkdir(parents=True,exist_ok=True)
 digest=hashlib.sha256(html.read_bytes()).hexdigest()
 for l in range(0,N,16384):
    sl=slice(l,min(l+16384,N))
    ind=keep[sl]
    param=np.stack((x[sl],y[sl],tx[sl],ty[sl],w[ind],bend[ind]),1).astype('<f8').tobytes()
    ptr=cache/(hashlib.sha256(param+f'{digest}:{m}'.encode()).hexdigest()+'.bin')
    if base and not uncertain[sl].any():
        prev_ptr=cache/(hashlib.sha256(param+f'{base}:{m}'.encode()).hexdigest()+'.bin')
        if prev_ptr.exists() and prev_ptr.stat().st_size==len(ind)*m*8:
            ptr=prev_ptr
            reused+=len(ind)
    if not ptr.exists():
      raw=pg.evaluate("""([a,m])=>{
       const str=atob(a),buf=Uint8Array.from(str,s=>s.charCodeAt(0)),cs=new Float64Array(buf.buffer);
       const n=cs.length/6,sites=new Float64Array(n*m*2);
       for(let i=0;i<n;i++)for(let l=0;l<m;l++){
         const h=i*6,u=-1+2*l/(m-1),d=(u+cs[h+5]*(1-u*u))*cs[h+4],j=(i*m+l)*2;
         sites[j]=cs[h]-cs[h+3]*d;sites[j+1]=cs[h+1]+cs[h+2]*d;
       }
       const s=ISL.survey(sites,.05,[12800,12800],true),r=new Float32Array(n*m*2);
       for(let i=0;i<n*m;i++){r[2*i]=s[4*i+2];r[2*i+1]=s[4*i+3]}
       const z=new Uint8Array(r.buffer);let data='';
       for(let k=0;k<z.length;k+=32768)data+=String.fromCharCode(...z.subarray(k,k+32768));
       return btoa(data)
      }""",[base64.b64encode(param).decode(),m])
      v=base64.b64decode(raw,validate=True)
      assert len(v)==len(ind)*m*8
      ptr.write_bytes(v)
    r=np.frombuffer(ptr.read_bytes(),'<f4').reshape(len(ind),m,2).astype(float)
    inc=r[:,:,0];lag=r[:,:,1]
    ax=u[None,:]+bend[ind,None]*(1-u**2)
    wt=np.diff(ax,axis=1)*.25
    wt=np.pad(wt,((0,0),(1,0)))+np.pad(wt,((0,0),(0,1)))
    ideal=normal[ind,None]-bank[ind,None]*u**2
    target=(wt*np.maximum(ideal,0)**(5/3)).sum(1)
    z=np.minimum(ref[ind,None]-ideal,inc)+lag
    eta,err=invert(z,target,wt)
    assert np.isfinite(eta).all()
    stage[ind]=np.maximum(eta,ref[ind])
    errmax=max(errmax,err);low+=int((eta<ref[ind]).sum());lagstats+=int((lag.max(1)>.004).sum())
    storage.append((ind,z.astype('f4'),wt.astype('f4')))
    if not l%65536:print(sl.stop,N,round(err,11),flush=True)
 b.close()
R2=[[int(p[a]),int(p[b]),int(p[c]) if c>=0 else -1] for a,b,c in R]
prev=stage.copy()
pond(stage,R2)
for ind,z,wt in storage:area[ind]=2*w[ind]*(wt*np.maximum(0.,stage[ind,None]-z)).sum(1)
# When a control backs up beyond a saved knot, horizontal surface area
# increases there. Evaluate the additional volume using its local wetted width.
# A first order width estimate is only approximate when banks are submerged.
inc=np.maximum(0,stage[p[:-1]]-prev[p[:-1]])
wetWidth=2*A['rw']*np.minimum(1,np.sqrt((A['rmean']+A['rise'])/A['rbank']))
area[p[:-1]]+=inc*wetWidth
for a,b,c in R2:
 if c>=0:area[b-1]=area[c]
assert all((np.diff(stage[a:b])<=1e-8).all() for a,b,c in R2)
assert np.isfinite(area).all() and np.all(area>0)
rise=stage-ref
assert rise.min()>-1.e-6
# Keep original sections and include a longitudinal finite-volume table.
for key,data in [('ctlOffset',p[:-1]),('ctlRise',rise),('ctlArea',area)]:
 hd['fields'].append(dict(name=key,shape=[len(data)],enc='f4'));body+=data.astype('<f4').tobytes()
h=json.dumps(hd).encode();h+=b' '*((-len(h))%4)
dst=Path('out/controls')/src.name
dst.write_bytes(gzip.compress(struct.pack('<I',len(h))+h+body,6,mtime=0))
s=dict(seed=seed,max_spacing_m=step,interior_panels=m-1,original=n,additional=N,reused_substrate_samples=reused,
  head_restricted_interior=low,lag_over_4mm=lagstats,max_inverse_error=errmax,
  rise_m_percentiles_0_50_95_99_100=np.percentile(rise,[0,50,95,99,100]).tolist(),
  upstream_controls_over_5mm=int((stage-prev>.005).sum()),additional_nodes_above_bank=int((stage[keep]>ref[keep]+bank[keep]-normal[keep]).sum()),
  max_speed_m_s=float((A['rq'][i]/area).max()),original_sha256=hashlib.sha256(src.read_bytes()).hexdigest())
Path(f'evidence/controls/{seed}-survey.json').write_text(json.dumps(s,indent=2))
print(s)
