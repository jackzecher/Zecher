"""Read only the grid vertices needed by horizontal launches.
Sample at the exact centers of the regular 200 m patch including all bilinear
stencils from release to patch exit or the original ballistic horizon. Values
are raw WebGL floats. Unrequested pixels are NaNs. Every depth and contact
stencil actually read is tested before use. At the first location also check
these samples against the full original RGB24 patch.
"""
from pathlib import Path
import numpy as np
import os,shutil,base64
from playwright.sync_api import sync_playwright
class Reader:
 def __init__(self,html,seed):
    self.pw=sync_playwright().start()
    self.b=self.pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    self.p=self.b.new_page(viewport={'width':300,'height':300},offline=True)
    self.p.add_init_script("const base=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:base(f)")
    self.p.goto(Path(html).resolve().as_uri(),timeout=260000)
    self.p.wait_for_function('()=>window.ISL&&ISL.ready&&ISL.D',timeout=260000)
    self.p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s)}',str(seed))
    assert self.p.evaluate('String(ISL.D.id)')==str(seed)
    self.check=True
 def close(self):
    self.b.close();self.pw.stop()
 def survey(self,x,y,dx,launches):
    n=int(200/dx);off=(n-1)*.5
    sites=np.zeros((n,n),bool)
    for u,v,d,*args in launches:
      speed=args[-1];ix=(u-x)/dx+off;iy=(v-y)/dx+off
      if not (0<=ix<n-1 and 0<=iy<n-1):continue
      vx,vy=d*speed/dx
      def knots(u,v):
         if abs(v)<1.e-12:return np.array([np.inf])
         return (np.arange(int(np.floor(u))+1,n)-u)/v if v>0 else (np.arange(int(np.ceil(u))-1,-1,-1)-u)/v
      tx,ty=knots(ix,vx),knots(iy,vy)
      maxt=min(tx[-1],ty[-1],np.sqrt(2*2050/9.80665))
      t=np.unique(np.r_[0,tx[tx<maxt],ty[ty<maxt],maxt])
      t=np.r_[t,(t[1:]+t[:-1])*.5]
      a=np.clip(np.floor(ix+vx*t).astype(int),0,n-2)
      b=np.clip(np.floor(iy+vy*t).astype(int),0,n-2)
      for j in (0,1):
       for k in (0,1):sites[b+j,a+k]=True
    ids=np.flatnonzero(sites).astype('<u4')
    raw=self.p.evaluate("""([raw,x,y,n,dx,check])=>{
       const buf=Uint8Array.from(atob(raw),s=>s.charCodeAt(0)),idx=new Uint32Array(buf.buffer);
       const O=[Math.floor(x/512)*512,Math.floor(y/512)*512],off=.5*(n-1);
       const xy=new Float64Array(idx.length*2);
       for(let i=0;i<idx.length;i++){xy[2*i]=x+(idx[i]%n-off)*dx;xy[2*i+1]=y+(Math.floor(idx[i]/n)-off)*dx}
       const a=ISL.survey(xy,dx,O),r=new Float32Array(idx.length*2);let err=0;
       const top=check?ISL.patch(x,y,n,dx,0):null,dep=check?ISL.patch(x,y,n,dx,2):null;
       for(let i=0;i<idx.length;i++){
        r[2*i]=a[4*i+1];r[2*i+1]=a[4*i+2];
        if(check)err=Math.max(err,Math.abs(r[2*i]-top[idx[i]]),Math.abs(r[2*i+1]-dep[idx[i]]))
       }
       const b=new Uint8Array(r.buffer);let s='';
       for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode(...b.subarray(i,i+32768));
       return [btoa(s),err]
    }""",[base64.b64encode(ids.tobytes()).decode(),x,y,n,dx,self.check])
    if self.check:
        print('dense RGB24 vs float, dx',dx,'n',len(ids),'max difference m',raw[1],flush=True)
        assert raw[1]<.001
        if dx==.25:self.check=False
    z=np.full((n*n,2),np.nan,dtype=np.float32)
    z[ids]=np.frombuffer(base64.b64decode(raw[0]),'<f4').reshape(-1,2)
    return (z[:,i].reshape(n,n) for i in [0,1])
