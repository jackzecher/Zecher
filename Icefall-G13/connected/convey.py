"""Run after export and before build. Solve a subgrid mean stage on the actual
cross-sections of the supplied terrain. It changes water only. The bed,
rock/clast fields and native discharges are immutable.
The divided-section friction model neglects inter-panel drag, uses normal flow
on free reaches and a level water approximation where the downstream stage
controls a reach. It is not a transient 3-D fluid or entrainment simulation.
"""
import numpy as np,sys,json,gzip,struct,tempfile,os,shutil,subprocess,base64,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def invert(z,target,weights):
    # k represents sum(h^(5/3) * panel width) normalized by total width.
    if not np.isfinite(z).all() or not np.all(target>0):raise ValueError('invalid strip data')
    def K(y):return (weights*np.maximum(0.,y[:,None]-z)**(5/3)).sum(1)
    lo=z.min(1);hi=z.max(1)+target**.6
    for it in range(42):
        mid=(lo+hi)*.5; more=K(mid)<target
        lo=np.where(more,mid,lo);hi=np.where(more,hi,mid)
    solution=(lo+hi)*.5
    err=np.max(np.abs(K(solution)/target-1))
    if err>1.e-6:raise ArithmeticError('normal depth residual '+str(err))
    return solution,float(err)
def pond(eta,R):
    # graph dynamic programming, with explicit duplicate endpoints.
    donors={a:[] for a,b,c in R}
    done=set();todo=[]
    for chain in R:
        if chain[2]<0:todo.append(chain)
        else:donors[chain[2]].append(chain)
    while todo:
        a,b,c=todo.pop()
        if a in done:raise ArithmeticError('cyclic channel graph')
        done.add(a)
        if c>=0:eta[b-1]=eta[c]
        eta[a:b]=np.maximum.accumulate(eta[a:b][::-1])[::-1]
        todo.extend(donors[a])
    if len(done)!=len(R):raise ArithmeticError('unreached knot')
def measure(html,seed,m):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':250,'height':240},offline=True)
        page.add_init_script("const base=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:base(f);")
        page.on('pageerror',lambda e:print(e,file=sys.stderr))
        page.goto(Path(html).resolve().as_uri());page.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=120000)
        assert page.evaluate('ISL.D.id')==str(seed)
        s=page.evaluate("""m=>{
            const {A,h}=ISL.D,n=A.rx.length;
            const profiles=new Float32Array(n*m*2);
            for(const [a,b,to] of h.rivers)for(let i=a;i<b;i++){
               const j=Math.max(i-1,a),k=Math.min(i+1,b-1);
               const x=A.rx[k]-A.rx[j],y=A.ry[k]-A.ry[j],d=Math.hypot(x,y);
               if(d<1.e-6) throw Error('degenerate cross-section');
               for(let l=0;l<m;l++){
                 const u=-1+2*l/(m-1),off=(u+A.rbend[i]*(1-u*u))*A.rw[i]/d;
                 profiles[2*(i*m+l)]=A.rx[i]-off*y;profiles[2*(i*m+l)+1]=A.ry[i]+off*x
               }
            }
            const z=new Float32Array(n*m*2);
            for(let a=0;a<n*m;a+=65536){
               let end=Math.min(n*m,a+65536);
               const s=ISL.survey(profiles.subarray(a*2,end*2),.05,[12800,12800],true);
               for(let i=a;i<end;i++){z[i]=s[4*(i-a)+3];z[n*m+i]=s[4*(i-a)+2];}
            }
            const bytes=new Uint8Array(z.buffer);let t='';
            for(let i=0;i<bytes.length;i+=32768)t+=String.fromCharCode(...bytes.subarray(i,i+32768));return btoa(t)
        }""",m)
        browser.close()
        return np.frombuffer(base64.b64decode(s),'<f4').reshape(2,-1,m).astype(float)
def unpack(binary):
    raw=gzip.decompress(binary.read_bytes())
    k=struct.unpack_from('<I',raw)[0]+4;hd=json.loads(raw[4:k]);data=raw[k:];a={};ptr=0
    for entry in hd['fields']:
        n=int(np.prod(entry['shape']));e=entry['enc']
        if e=='f4':a[entry['name']]=np.frombuffer(data,'<f4',n,ptr).astype(float)
        ptr+=n*{'d8':1,'d16':2,'f4':4}[e]
    assert ptr==len(data)
    return hd,data,a
def main(binary,out,report):
    hd,body,A=unpack(binary)
    assert 'area' not in A and 'rise' not in A and binary.stem==out.stem and binary!=out
    out.parent.mkdir(exist_ok=True,parents=True)
    m=33
    with tempfile.TemporaryDirectory() as td:
        html=Path(td)/'observer.html'
        subprocess.run([sys.executable,str(HERE/'build.py'),str(html),str(binary)],check=True)
        z=measure(html,binary.stem,m) if len(A['rx']) else np.zeros((0,m))
    if not len(A['rx']):
        shutil.copy2(binary,out);report.write_text('{"status":"no reaches"}');return
    u=np.linspace(-1,1,m)
    x=u[None,:]+A['rbend'][:,None]*(1-u**2)
    wt=np.diff(x,axis=1)*.25
    weights=np.pad(wt,((0,0),(1,0)))+np.pad(wt,((0,0),(0,1)))
    # Normalize panel roughness to the solved parabolic conveyance at each
    # knot. In the absence of obstacles it reproduces the prismatic depth.
    ref=A['rz']; ideal=A['rmean'][:,None]-A['rbank'][:,None]*u**2
    target=(weights*np.maximum(ideal,0)**(5/3)).sum(1)
    # The local vertical datum must be the normal plane of this cross section.
    # A world-height transect across an elbow samples downstream cells at lower
    # elevation. Do not mistake the longitudinal gradient for extra wet area.
    # Take the physical protrusions measured in place and add to this section.
    lag,incident=z
    if (lag<0).any(): raise ValueError('a negative clast displacement is invalid')
    z=np.minimum(ref[:,None]-ideal,incident)+lag
    stage,err=invert(z,target,weights)
    # The native head is a downstream control on the available volume.
    # In backed-up or submerged sections the width law gives minimum area.
    below=(stage<ref)
    stage=np.maximum(stage,ref)
    provisional=stage.copy()
    pond(stage,hd['rivers'])
    area=2*A['rw']*(weights*np.maximum(0.,stage[:,None]-z)).sum(1)
    for a,b,c in hd['rivers']:
        if c>=0:area[b-1]=area[c]
    dry=area<=0
    if dry.any():raise ValueError('zero hydraulic area at '+str(dry.sum())+' vertices')
    # Keep all native bytes unchanged and append the two observational fields.
    stats=dict(lowered_by_substrate=int((incident<ref[:,None]-ideal).sum()),head_restricted=int(below.sum()),seed=binary.stem,knots=len(z),panels=m-1,spacing_m=.05,inversion_error=err,
      stage_minus_nominal_m=np.percentile(stage-ref,[0,5,50,95,99,100]).tolist(),ponded=int(((stage-provisional)>.005).sum()),
      beyond_bank=int((stage>ref+A['rbank']-A['rmean']).sum()),max_velocity=float((A['rq']/area).max()),
      original_fields_sha256=hashlib.sha256(body).hexdigest())
    for name,arr in [('area',area),('rise',stage-ref)]:
        hd['fields'].append(dict(name=name,shape=[len(arr)],enc='f4'));body+=arr.astype('<f4').tobytes()
    hdr=json.dumps(hd).encode();hdr+=b' '*((-len(hdr))%4)
    out.write_bytes(gzip.compress(struct.pack('<I',len(hdr))+hdr+body,6,mtime=0))
    report.write_text(json.dumps(stats,indent=2,allow_nan=False))
    print(stats)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
