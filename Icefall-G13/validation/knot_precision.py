"""Retain individual changes of wet classification during an origin shift.
Distinguish precision several km from the camera from a genuinely local approach.
"""
import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path('evidence/controls')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':384,'height':485},offline=True)
    page.add_init_script("const baseRAF=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:baseRAF(f)")
    page.goto(Path('out/controls/Icefall-G13.html').resolve().as_uri(),timeout=180000)
    page.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=180000)
    for s in ('281115','321492'):
        result=page.evaluate("""async seed=>{
        if(String(ISL.D.id)!==seed)await ISL.load(seed);
        if(String(ISL.D.id)!==seed)throw Error('seed');
        const A=ISL.D.A,n=A.rx.length,P=new Float64Array(2*n);
        const O=[12800,12800],B=[13312,12288];
        for(let i=0;i<n;i++){P[i*2]=A.rx[i];P[i*2+1]=A.ry[i]}
        const a=ISL.survey(P,.05,O),b=ISL.survey(P,.05,B);
        let details=[],maxDepthError=0;
        for(let i=0;i<n;i++){
            const j=4*i;
            if(!Number.isFinite(a[j+2]+b[j+2]))throw Error('Nonfinite');
            maxDepthError=Math.max(maxDepthError,Math.abs(a[j+2]-b[j+2]));
            if((a[j+2]>.004)===(b[j+2]>.004))continue;
            let pt=[A.rx[i],A.ry[i]],local=pt.map(v=>512*Math.floor(v/512));
            let localDepths=[];
            for(let x of [-1,0,1])for(let y of [-1,0,1]){
                const org=[local[0]+512*x,local[1]+512*y];
                const depth=ISL.survey(pt,.05,org)[2];
                if(!Number.isFinite(depth))throw Error('Nonfinite local');
                localDepths.push({org,depth})
            }
            details.push({i,pt,q:A.rq[i],depthA:a[j+2],depthB:b[j+2],localDepths});
        }
        return {seed,n,O,B,maxDepthError,details}
        }""",s)
        print(result,flush=True)
        (root/f'{s}-precision.json').write_text(json.dumps(result,indent=2,allow_nan=False))
        assert len(result['details'])==json.loads((root/f'{s}-channels.json').read_text())['originShiftWetChanges']
    b.close()
