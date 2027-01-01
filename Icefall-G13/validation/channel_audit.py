"""Exercise the browser's exact surface on every exported knot, including off-channel controls.
This observer never changes viewer coordinates or terrain. No dry point is automatically a severed river."""
import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
def audit(html,seed):
    errors=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':560,'height':460},offline=True)
        page.add_init_script("const originalRAF=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:originalRAF(f);")
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:print(m.text[:600]) if m.type=='error' else None)
        page.goto(Path(html).resolve().as_uri())
        page.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=120000)
        result=page.evaluate("""async seed=>{
         if(String(ISL.D.id)!==String(seed))await ISL.load(String(seed));
         const A=ISL.D.A,n=A.rx.length,xy=new Float32Array(2*n);
         for(let i=0;i<n;i++){xy[2*i]=A.rx[i];xy[2*i+1]=A.ry[i]}
         const dx=[1,.5,.25,.05],obs={seed,n,dx,results:[]};let old,final;
         for(const step of dx){
            const v=ISL.survey(xy,step,[12800,12800]);
            let worst=0,dry=0,lag=0,depth=0,wetChanges=0,last=0,top=0,closure=0,rocks=0,closed=[],howmany=0;
            for(let i=0;i<n;i++){
             const j=4*i,bed=v[j],level=v[j+1],h=v[j+2],w=v[j+3];
             if(!Number.isFinite(bed+level+h+w))throw Error('Nonfinite readback');
             closure=Math.max(closure,Math.abs(level-bed-h));
             if(w>0)lag++;
             if(h<=.004){
               dry++;if(bed>A.rz[i]+.004)rocks++;
               if(A.rq[i]>worst){worst=A.rq[i];last=i}
             }
             if(old){wetChanges+=((old[j+2]>.004)!==(h>.004));depth=Math.max(depth,Math.abs(bed-old[j]));top=Math.max(top,Math.abs(level-old[j+1]));}
            }
            obs.results.push({step,lag,dry,higherThanDatum:rocks,worstDryFlow:worst,worstIndex:last,maxClosure:closure,wetChanges:old?wetChanges:null,maxBedChange:old?depth:null,maxTopChange:old?top:null});old=v;final=v;
         }
         let samples=[],knots=[];
         for(const [a,b,d] of ISL.D.h.rivers)for(let i=a+1;i<b-1;i++){
            if(final[4*i+2]>.004)continue;
            const u=A.rx[i+1]-A.rx[i-1],v=A.ry[i+1]-A.ry[i-1],s=Math.hypot(u,v);
            if(s<.001)continue;knots.push(i);
            for(let k=-8;k<=8;k++){samples.push(A.rx[i]-v*A.rw[i]*k/(8*s),A.ry[i]+u*A.rw[i]*k/(8*s))}
         }
         const crosses=ISL.survey(samples,.05,[12800,12800]);
         const dry=[];
         for(let i=0;i<knots.length;i++){
            let wet=false;
            for(let k=0;k<17;k++)wet=wet||crosses[(17*i+k)*4+2]>.004;
            if(!wet)dry.push(knots[i]);
         }
         obs.dryCenterInteriors=knots.length;obs.dryProfiles=dry.length;
         obs.largestDryProfiles=dry.sort((a,b)=>A.rq[b]-A.rq[a]).slice(0,12).map(i=>({i,x:A.rx[i],y:A.ry[i],flow:A.rq[i],w:2*A.rw[i],dz:final[4*i]-A.rz[i]}));
         const moved=ISL.survey(xy,.05,[13312,12288]);let drift=0,changes=0;
         for(let i=0;i<4*n;i+=4){drift=Math.max(drift,Math.abs(moved[i]-final[i]));changes+=((final[i+2]>.004)!==(moved[i+2]>.004))}
         obs.originShiftMaxBed=drift;obs.originShiftWetChanges=changes;
         const a=[A.rx[0]-10,A.ry[0]],b=[A.rx[0]+10,A.ry[0]];
         ISL.section(a,b);
         const sec=document.querySelector('#sec');if(!sec.width||!sec.height)throw Error('empty cross-section');
         obs.section=[sec.width,sec.height];
         const samplesAgain=ISL.survey(xy,.05,[12800,12800]);obs.repeatExact=final.every((v,i)=>v===samplesAgain[i]);return obs;
        }""",str(seed))
        assert not errors,errors;b.close()
    return result
if __name__=='__main__':
    result=audit(*sys.argv[1:3])
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2,allow_nan=False))
    print(result['seed'],result['n'],result['results'][-1],result['dryProfiles'],result['originShiftMaxBed'],result['originShiftWetChanges'],result['repeatExact'])
