"""Diagnose dry breaks between surveyed cross sections on the actual surface.
A positive screen means wet samples, not proof of a connected three-dimensional path.
"""
import json,sys,os,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(page,seed):
 return page.evaluate("""async seed=>{
   if(String(ISL.D.id)!==String(seed))await ISL.load(String(seed));
   const A=ISL.D.A,R=ISL.D.h.rivers,obs={seed,segments:0,zeroLength:0,profiles:0,
   centerDry:0,profiles17Dry:0,profiles129Dry:0,disconnectedSamples:0,highestFlowDry:0,issues:[]};
   let all=[];
   for(const [a,b] of R)for(let i=a;i<b-1;i++){
    obs.segments++;
    const u=A.rx[i+1]-A.rx[i],v=A.ry[i+1]-A.ry[i],d=Math.hypot(u,v);
    if(d<.0001){obs.zeroLength++;continue}
    for(let t of [.25,.5,.75]){
      const x=A.rx[i]+u*t,y=A.ry[i]+v*t,w=(1-t)*A.rw[i]+t*A.rw[i+1];
      all.push({i,t,x,y,w,nx:-v*w/d,ny:u*w/d,q:A.rq[i]});
    }
   }
   obs.profiles=all.length;
   const sample=sites=>ISL.survey(sites,.05,[12800,12800]);
   const across=(ls,n)=>{let xy=new Float64Array(ls.length*(2*n+1)*2);let k=0;
      for(let a of ls)for(let j=-n;j<=n;j++){xy[k++]=a.x+a.nx*j/n;xy[k++]=a.y+a.ny*j/n;}
      const data=sample(xy),bad=[];let offset=0;
      for(let a of ls){let wet=0,groups=0,prev=false;
        for(let j=-n;j<=n;j++){
          const depth=data[offset+2];offset+=4;
          if(!Number.isFinite(depth))throw Error('invalid depth');
          const ok=depth>.004;
          if(ok){wet++;if(!prev)groups++}prev=ok;
        }
        if(!wet)bad.push(a);
        if(groups>1&&n===8)obs.disconnectedSamples++;
      }
      return bad;
   };
   const center=sample(all.flatMap(a=>[a.x,a.y]));
   const dry=all.filter((a,i)=>!(center[4*i+2]>.004));
   obs.centerDry=dry.length;
   const residual=across(dry,8);obs.profiles17Dry=residual.length;
   const breaks=across(residual,64);obs.profiles129Dry=breaks.length;
   obs.issues=breaks.sort((a,b)=>b.q-a.q);obs.highestFlowDry=breaks[0]?.q||0;
   return obs;
 }""",seed)
if __name__=='__main__':
 with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    p=b.new_page(viewport={'width':410,'height':500},offline=True)
    p.add_init_script("const orig=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:orig(f)")
    p.goto(Path(sys.argv[1]).resolve().as_uri(),timeout=180000)
    p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=240000)
    for seed in sys.argv[2:]:
        records=run(p,seed)
        (Path(os.getenv('FLOW_DIR','evidence/flow'))/(seed+'-between.json')).write_text(json.dumps(records,indent=2))
        print({k:v for k,v in records.items() if k!='issues'},flush=True)
    b.close()
