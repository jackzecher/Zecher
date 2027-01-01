"""Nested observations of the actual browser geometry. No access to a feature generator.
Select on all land 20 m cell centers and encoded classes before viewing any sample.
Log rounded coordinates after local offset. Repeat center reads at a displaced origin.
"""
from pathlib import Path
import os,sys,shutil,hashlib,base64,json,csv
import numpy as np
from playwright.sync_api import sync_playwright
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
widths=[20000.,5000.,1000.,100.,10.,1.,.1,.01]
labels=['20 km','5 km','1 km','100 m','10 m','1 m','10 cm','1 cm']
names=['sea','lake / estuary','tidal','beach','dunes','river','floodplain','wetland','fan / gravel','forest','scrub','rock','grassland']
def select(p,seed):
    raw=p.evaluate("""async seed=>{
      if(String(ISL.D.id)!==String(seed))await ISL.load(String(seed));
      const A=ISL.D.A,a=new Uint8Array(A.a3.length);let s='';
      for(let i=0;i<a.length;i++)a[i]=A.a3[i]>>3;
      for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode(...a.subarray(i,i+32768));
      let k=-1;for(let i=0;i<A.rx.length;i++)if(k<0||A.rq[i]>A.rq[k])k=i;
      return [btoa(s),ISL.D.h.origin,k<0?null:[A.rx[k],A.ry[k]]]
    }""",int(seed))
    K=np.frombuffer(base64.b64decode(raw[0]),'u1')
    assert K.size==1280*1280 and K.max()<len(names)
    r=np.random.default_rng([int(seed),131607])
    sites=[]
    def add(i,g):
        sites.append(dict(x=10+20*int(i%1280),y=10+20*int(i//1280),group=g,cover=names[K[i]],index=int(i)))
    for i in r.choice(np.flatnonzero(K>=2),12,replace=False):add(i,'area')
    taken={s['index'] for s in sites}
    bins=[np.flatnonzero(K==j) for j in range(1,len(names))]
    while len(sites)<24:
        l=len(sites)
        for v in bins:
            rest=np.setdiff1d(v,np.array(sorted(taken)),assume_unique=True)
            if len(rest):
                k=int(r.choice(rest));taken.add(k);add(k,'class')
                if len(sites)==24:break
        if len(sites)==l:break
    audit=Path(__file__).resolve().parents[1]/'evidence'/'validation'/f'{seed}-audit.json'
    if audit.exists():
        # Primary path. The original pre-registered nodes take precedence over
        # the generic viewer-only fallback used on incomplete test checkpoints.
        draw=json.loads(audit.read_text())['inspection']
        assert np.allclose(draw['viewer_origin'],raw[1])
        sites=[]
        for g in ['random','strata','supplements']:
            for item in draw[g]:
                if item['node'] is None:continue
                x,y=item['viewer_xy']
                sites.append(dict(x=x,y=y,group=g,cover={'nonmarine area':'area draw','area supplement to unavailable strata':'extra draw'}.get(item['tag'],item['tag']),index=item['node']))
        assert len(sites)==24
    if raw[2]:sites.append(dict(x=raw[2][0],y=raw[2][1],group='stress',cover='highest Q',index=-1))
    return dict(sites=sites,origin=raw[1],side_m=widths,seed=seed)
def run(html,seed,folder):
    errors=[];folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':400,'height':400},offline=True)
        p.add_init_script("const orig=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:orig(f)")
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(Path(html).resolve().as_uri(),timeout=90000)
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=180000)
        plan=select(p,seed);s=plan['sites']
        (folder/f'{seed}-plan.json').write_text(json.dumps(plan,indent=2))
        xy=np.asarray([[v['x'],v['y']] for v in s])
        records=[];probes=[]
        n=65;mid=n//2
        # Sample height and water at each scale. At the center
        # change rendering origin by 512 m and reverse query order on the way out.
        for w in widths:
            dx=w/(n-1)
            pack=p.evaluate("""([xy,n,dx])=>{
             const a=new Float64Array(2*xy.length*n*n);let k=0;
             for(const [x,y] of xy)for(let i=0;i<n;i++)for(let j=0;j<n;j++){
              a[k++]=x+(j-(n-1)/2)*dx;a[k++]=y+(i-(n-1)/2)*dx;}
             const obs=new Float32Array(4*xy.length*n*n),move=new Float32Array(xy.length*4);
             for(let i=0;i<xy.length;i++){
              const O=xy[i].map(x=>512*Math.floor(x/512)),M=[O[0]+512,O[1]-512];
              obs.set(ISL.survey(a.subarray(i*n*n*2,(i+1)*n*n*2),dx,O),i*n*n*4);
              move.set(ISL.survey(xy[i],dx,M),i*4);
             }
             const bytes=new Uint8Array(obs.buffer,0,obs.byteLength);let s='';
             for(let i=0;i<bytes.length;i+=32768)s+=String.fromCharCode(...bytes.subarray(i,i+32768));
             if(document.querySelector('#gl').getContext('webgl2').getError())throw Error('GL error');
             return [btoa(s),Array.from(move)]
            }""",[xy.tolist(),n,dx])
            m=np.frombuffer(base64.b64decode(pack[0]),'<f4').reshape(len(s),n,n,4)
            if not np.isfinite(m).all():raise ValueError('invalid observation')
            move=np.asarray(pack[1]).reshape(-1,4)
            probes.append(m[:,:,:,[0,2]].copy())
            for j,t in enumerate(s):
                bed,top,dep,lag=map(float,m[j,mid,mid])
                coords=(xy[j][None,:]%512+dx*np.arange(-mid,mid+1)[:,None]).astype('f4')
                actual=coords.astype(float)+512*np.floor(xy[j]/512)
                valid=((actual>=0)&(actual<25600)).all(0)
                records.append(dict(id=j,**t,side_m=w,observation_step_m=dx,
                  distinct_axis_x=int(np.unique(coords[:,0]).size),distinct_axis_y=int(np.unique(coords[:,1]).size),
                  in_frame=bool(valid.all()),bed=bed,top=top,depth=dep,lag=lag,
                  max_local_closure_m=float(abs(m[j,:,:,1]-m[j,:,:,0]-m[j,:,:,2]).max()),
                  displaced_bed_error_m=abs(move[j,0]-bed),displaced_wet_switch=bool((move[j,2]>.004)!=(dep>.004))))
        for w in reversed(widths):
            ret=np.array(p.evaluate("a=>a[0].reverse().flatMap(pt=>Array.from(ISL.survey(pt,a[1],pt.map(x=>512*Math.floor(x/512)))))",[xy.tolist(),w/(n-1)])).reshape(-1,4)[::-1]
            for row in (r for r in records if r['side_m']==w):
                b0=ret[row['id']];row['return_bed_error_m']=abs(b0[0]-row['bed']);row['return_depth_error_m']=abs(b0[2]-row['depth'])
        assert not errors,errors
        b.close()
    with (folder/f'{seed}.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    a=np.asarray(probes);np.savez_compressed(folder/f'{seed}.npz',height=a[:,:,:,:,0],depth=a[:,:,:,:,1])
    z=a[:,:,mid,mid,0].astype('f8');h=a[:,:,mid,mid,1]
    print(seed,dict(center_count=len(s),observations=len(records),max_return_m=max(t['return_bed_error_m'] for t in records),
     max_origin_m=max(t['displaced_bed_error_m'] for t in records),wet_switches_origin=sum(t['displaced_wet_switch'] for t in records),
     max_center_range_m=float(np.ptp(z,axis=0).max()),centers_wet_switches=int(np.any((h>.004)!=(h[0]>.004),axis=0).sum()),
     one_cm_distinct_x=sorted(set(t['distinct_axis_x'] for t in records if t['side_m']==.01))),flush=True)
    for start in [0,12]:
        subset=s[start:12] if not start else s[start:]
        fig,axes=plt.subplots(len(subset),len(widths),figsize=(12,len(subset)*1.45+.8))
        fig.subplots_adjust(.115,.04,.993,.951,.042,.052)
        for i,t in enumerate(subset):
            for j,w in enumerate(widths):
                u=axes[i,j];bed,d=a[j,start+i].transpose(2,0,1)
                gy,gx=np.gradient(bed,w/(n-1));gray=np.clip(.18+.8*(.662+.53*gx-.53*gy)/np.sqrt(1+gx*gx+gy*gy),0,1)
                rgb=np.repeat(gray[:,:,None],3,-1)
                rgb[d>.004]*=[.2,.78,.95]
                coords=(np.array([t['x'],t['y']])[None,:]+np.arange(-mid,mid+1)[:,None]*(w/(n-1)))
                inside=(coords>=0)&(coords<25600)
                rgb[~(inside[:,1,None]&inside[:,0])]=[.96,.95,.92]
                u.imshow(rgb,origin='lower',interpolation='nearest')
                u.set(xticks=[],yticks=[]);u.set_frame_on(False)
                if i==0:u.set_title(labels[j],fontsize=10)
                if j==0:u.set_ylabel(f"{i+start:02}  {t['cover']}",rotation=0,ha='right',va='center',fontsize=8)
        fig.suptitle(f"{seed}   /   {['Area draw','Environment draw and high flow'][int(start>0)]}     ·     Simulated and reconstructed terrain     /     65 × 65 probes",x=.02,y=.99,ha='left')
        fig.text(.02,.008,"Blue where water depth exceeds 4 mm. Warm gray is out of frame. Below 20 m, apparent detail comes from reconstruction. See the CSV for probe precision.",size=9)
        fig.savefig(folder/f'{seed}-{start}.jpg',dpi=140);plt.close(fig)
if __name__=='__main__':run(*sys.argv[1:])
