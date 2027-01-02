"""Reach every registered site in the delivered HTML and revisit the largest mapped bed step."""
import argparse,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
from audit import digest,SEEDS,write

D=Path(__file__).resolve().parent

def run(src,s,out):
    report=D/'i7'/f'{s}-delivery.json'
    data=json.loads(report.read_text())
    assert data['viewer']==digest(src) and data['seed']==s
    out.mkdir(exist_ok=False,parents=True)
    errors=[]
    external=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
            args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                  '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        page=browser.new_page(viewport=dict(width=1280,height=800),device_scale_factor=1)
        page.set_default_timeout(90000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda q:external.append(q.url) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        js=page.evaluate
        def ready():
            page.wait_for_function("document.body.dataset.ready==='yes'")
            assert js('M.id')==data['terrain'] and js('M.seed')==s
        def capture(tag):
            js('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
            page.screenshot(path=str(out/(tag+'.png')))
            assert not errors and not external and not js('gl.getError()')
        page.goto(src.resolve().as_uri())
        ready()
        # Exercise the DOM in one task. This verifies coordinates and state, not a
        # rendered image per station, camera visibility or eight inspection scales.
        checks=js("""()=>{
            const checks=[];
            let n=0;
            for(const group of ['area','stratified','worst','prior']){
              for(const r of M.sites[group]){
                if(r.node===null)continue;
                const id=r.node;
                $('review').click();
                document.querySelector('[data-row="'+(n++)+'"]').click();
                const listed=selected===id && cam.x===D.x[id] && cam.y===D.y[id];
                $('home').click();
                $('review').click();
                $('east').value=r.x_m;$('northing').value=r.y_m;$('go').click();
                const coordinate=selected===id;
                $('pin').click();$('saveSite').click();$('home').click();
                $('pin').click();document.querySelector('[data-pin="0"]').click();
                const restored=selected===id && cam.x===D.x[id] && cam.y===D.y[id];
                $('field').click();
                const ground=field.on && selected===id && cam.x===D.x[id] && cam.y===D.y[id];
                const error=Math.abs(cam.z-1.7-shown(D,id));
                if(field.on)$('backMap').click();
                checks.push({group,id,listed,coordinate,restored,ground,error});
              }
            }
            return checks;
        }""")
        assert len(checks)==sum(data['sites'].values())
        print(s,'read',len(checks),'sites',flush=True)
        screen=next(r for r in data['thresholds'] if r['cut_ls']==30)
        step=screen['largest_bed_step']
        names=[]
        for tag,site in [('start',screen['largest_first']),('step',step['upstream'])]:
            i=site['node']
            js("""i=>{
                $('pin').click();$('id').value=i;$('goto').click();
                document.querySelector('[data-mode="path"]').click();
                cam.span=770;cam.elev=56;cam.yaw=0;schedule();
            }""",i)
            assert js('selected')==i and js('path[station]')==i
            if tag=='step':
                assert js('path[station+1]')==step['receiver']
                assert js('path.slice(0,station+1)')==step['path']
            capture(tag)
            names.append(i)
        js("""()=>{$('pin').click();$('saveSite').click()}""")
        page.reload()
        ready()
        restored=js("""ids=>{
           const out=[];
           for (const id of ids){
             const k=bookmarks.findIndex(b=>b.id===id);
             if(k<0){out.push(false);continue}
             $('pin').click();document.querySelector('[data-pin="'+k+'"]').click();
             out.push(id===selected && cam.x===D.x[id] && cam.y===D.y[id]);
           }
           return out;
        }""",list(dict.fromkeys([v['id'] for v in checks]+[names[-1]])))
        assert not errors and not external and not js('gl.getError()')
        browser.close()
    issues=[v for v in checks if not all(v[k] for k in ['listed','coordinate','restored','ground'])
            or v['error']>1.e-4]
    result=dict(seed=s,viewer=data['viewer'],delivery=digest(report),observer=digest(Path(__file__)),
                checked=len(checks),unique_with_step=len(restored),reloaded=sum(restored),
                worst_contact_m=max(v['error'] for v in checks),issues=issues,visits=names,
                errors=errors,requests=external)
    write(out/'report.json',result)
    print(result,flush=True)
    assert not issues and all(restored)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
