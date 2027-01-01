"""Topology check for every transverse failure. Conservative and permissive
adjacency, with nested sampling of the same 5 cm footprint, no model edits.
"""
import json,os,shutil,base64
from pathlib import Path
import numpy as np
from scipy.ndimage import label,generate_binary_structure
from playwright.sync_api import sync_playwright
out=Path('evidence/controls')
def inspect(a,w,step,adj):
    m=(a.shape[1]-1)//2
    cols=np.abs(np.arange(a.shape[1])-m)*step<=w+1e-8
    labels,n=label(a,generate_binary_structure(2,adj))
    def connects(src,dst):
        return bool((set(src.flat)&set(dst.flat))-{0})
    return dict(any_path=connects(labels[0],labels[-1]),
        bank_to_bank_along_flow=connects(labels[0,cols],labels[-1,cols]),
        both_ends_have_water=bool(a[0].any() and a[-1].any()),
        both_inner_ends_have_water=bool(a[0,cols].any() and a[-1,cols].any()),
        min_wet_samples=int(a.sum(axis=1).min()),components=int(n))
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    p=b.new_page(viewport={'width':320,'height':390},offline=True)
    p.add_init_script("const orig=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:orig(f)")
    p.goto(Path('out/controls/Icefall-G13.html').resolve().as_uri(),timeout=240000)
    p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready',timeout=360000)
    for seed in ('281115','321492'):
        issues=json.loads((out/(seed+'-between.json')).read_text())['issues']
        grids=p.evaluate("""async ([seed,issues])=>{
            if(String(ISL.D.id)!==seed)await ISL.load(seed);
            if(String(ISL.D.id)!==seed)throw Error('wrong seed');
            let result=[];
            for(let {x,y,w,nx,ny} of issues){
                const m=2*Math.ceil(w*3/.05), pts=[];
                for(let j=-48;j<=48;j++)for(let k=-m;k<=m;k++)
                    pts.push(x+.025*(ny*j+nx*k)/w,y+.025*(-nx*j+ny*k)/w);
                const data=ISL.survey(pts,.05,[12800,12800]);
                let bitstr='';
                for(let i=0;i<pts.length/2;i++){
                    const h=data[4*i+2];
                    if(!Number.isFinite(h))throw Error('nonfinite depth');
                    bitstr+=h>.004?'1':'0';
                }
                result.push(bitstr)
            }
            return result;
        }""",[seed,issues])
        cases=[]; rasters={}
        for k,(issue,bits) in enumerate(zip(issues,grids,strict=True)):
            a=np.frombuffer(bits.encode(),'u1').reshape(97,-1)==49
            assert (a.shape[1]-1)%4==0
            rasters[str(k)]=a
            metrics={f'{step}m_{adj*4}way':inspect(a[::factor,::factor],issue['w'],step,adj)
                 for step,factor in [(.05,2),(.025,1)] for adj in (1,2)}
            cases.append(dict(**issue,test=metrics))
        keys=list(cases[0]['test'])
        summary={k:{p:sum(c['test'][k][p] for c in cases) for p in ['any_path','bank_to_bank_along_flow','both_ends_have_water','both_inner_ends_have_water']} for k in keys}
        summary['all_4_screens_any']=sum(all(c['test'][k]['any_path'] for k in keys) for c in cases)
        summary['all_4_screens_inner']=sum(all(c['test'][k]['bank_to_bank_along_flow'] for k in keys) for c in cases)
        summary['none_of_4_screens']=sum(not any(c['test'][k]['any_path'] for k in keys) for c in cases)
        np.savez_compressed(out/(seed+'-bypass.npz'),**rasters)
        (out/(seed+'-bypass.json')).write_text(json.dumps(dict(seed=seed,summary=summary,cases=cases),indent=2))
        print(seed,len(cases),summary,flush=True)
    b.close()
