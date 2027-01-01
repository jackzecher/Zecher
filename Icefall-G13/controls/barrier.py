"""Revisit every previously dry quarter profile. Read only. No fix or score changes.
Checks 513 transverse samples with 13 streamwise slices over +/-0.6 m,
and visible water to three nominal half-widths at the dry section itself.
The trial bed without lag is diagnostic only, with hydraulic head held fixed.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,shutil,json,sys
out=Path('evidence/controls')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    p=b.new_page(viewport={'width':320,'height':390},offline=True)
    p.add_init_script("const orig=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:orig(f)")
    p.goto(Path('out/controls/Icefall-G13.html').resolve().as_uri(),timeout=240000)
    p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=360000)
    for seed in ('281115','321492'):
        inp=json.loads((out/(seed+'-between.json')).read_text())
        result=p.evaluate("""async ([seed,issues])=>{
        if(String(ISL.D.id)!==seed)await ISL.load(seed);
        if(String(ISL.D.id)!==seed)throw Error('wrong model');
        const A=ISL.D.A;
        const r=[];
        for(const iss of issues){
          const {x,y,t,i,nx,ny,w,q}=iss;
          const d=Math.hypot(A.rx[i+1]-A.rx[i],A.ry[i+1]-A.ry[i]);
          const xy=[];
          for(let k=-6;k<=6;k++)for(let l=-256;l<=256;l++)
            xy.push(x+ny/w*k*.1+nx*l/256,y-nx/w*k*.1+ny*l/256);
          for(let l=-768;l<=768;l++)xy.push(x+nx*l/256,y+ny*l/256);
          const data=ISL.survey(xy,.05,[12800,12800]);
          const j=A.ctlOffset[i],n=A.ctlOffset[i+1]-j;
          const m=Math.min(n-1,Math.floor(t*n)),f=t*n-m;
          const eta=(1-t)*A.rz[i]+t*A.rz[i+1]+(1-f)*A.ctlRise[j+m]+f*A.ctlRise[j+m+1];
          let a=0,wetWidths=[],unblocked=0,deepest=-1e9,lower=-1e9,centerMax=0;
          for(let k=-6;k<=6;k++){
            let wet=0;
            for(let l=-256;l<=256;l++){
              const h=data[a+2],z=data[a],lag=data[a+3];
              if(!Number.isFinite(h+z+lag))throw Error('nonfinite survey');
              if(h>.004)wet+=Math.abs(l)===256?.5:1;
              if(!k){
                if(eta-z+lag>.004)unblocked++;
                deepest=Math.max(deepest,eta-z);lower=Math.max(lower,eta-z+lag);
                centerMax=Math.max(centerMax,h);
              }
              a+=4;
            }
            wetWidths.push(wet*w/256);
          }
          let outer=0;for(let l=-768;l<=768;l++){if(Math.abs(l)>256&&data[a+2]>.004)outer++;a+=4}
          r.push({i,t,q,x,y,eta,declaredHalfWidth_m:w,maxObservedDepth_m:centerMax,
            wetWidths_m:wetWidths,nativeEdgeLength_m:d,extraWetOutsideBank:outer,
            clearanceToStage_m:deepest,clearanceWithoutLag_m:lower,
            hypotheticalNoLagWetCount:unblocked});
        }
        return r
        }""",[seed,inp['issues']])
        dry=[e for e in result if e['maxObservedDepth_m']<=.004]
        vals=dict(seed=seed,first_flags=len(result),dry513=len(dry),
          dryAll13=sum(not any(e['wetWidths_m']) for e in dry),
          dryCenterAndTwoNeighbors=sum(not any(e['wetWidths_m'][5:8]) for e in dry),
          outsideWet=sum(e['extraWetOutsideBank']>0 for e in dry),
          potentialBelowStageOnBed=sum(e['clearanceToStage_m']>.004 for e in dry),
          potentialWithoutLag=sum(e['hypotheticalNoLagWetCount']>0 for e in dry))
        print(vals,flush=True)
        (out/f'{seed}-barrier.json').write_text(json.dumps(dict(summary=vals,observations=result),indent=2))
    b.close()
