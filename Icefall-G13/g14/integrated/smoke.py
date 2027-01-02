"""Local, network-disabled Chromium walkthrough of the generated static HTML."""
from pathlib import Path
import json,os,time,argparse
from playwright.sync_api import sync_playwright
from audit import digest,write

def walk(src,d,short=False,mobile=False):
    d.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
             args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                   '--ignore-gpu-blocklist','--disable-dev-shm-usage'])
        dev=dict(width=390,height=844) if mobile else dict(width=1440,height=920)
        page=b.new_page(viewport=dev,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        errors=[];requests=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda msg:print('console',msg.type,msg.text[:450],flush=True))
        page.on('request',lambda q:requests.append(q.url[:120]) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        start=time.monotonic()
        page.goto(src.resolve().as_uri(),timeout=90000)
        page.wait_for_function("document.body.dataset.ready==='yes'||document.querySelector('#meter').hidden",timeout=90000)
        seconds=time.monotonic()-start
        if page.locator('#meter').is_hidden() and not page.evaluate("document.body.dataset.ready==='yes'"):
            raise RuntimeError(page.locator('#progress').inner_text())
        print('ready',seconds,'s',flush=True)
        def shot(name):
            page.evaluate('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
            page.screenshot(path=str(d/(name+'.png')),timeout=90000)
            print(name,page.locator('#caption').inner_text(),flush=True)
        def click(css):
            page.locator(css).click(timeout=20000)
        def ui(script):
            return page.evaluate(script)
        shot('opening')
        if short:return
        click('[data-layer="1"]')
        shot('relief')
        click('#light')
        shot('otherlight')
        click('[data-layer="3"]')
        shot('basin')
        click('[data-layer="0"]')
        click('[data-mode="path"]')
        click('#source')
        head=ui('selected')
        click('#next')
        assert ui('selected===D.rec['+str(head)+']')
        shot('route')
        click('#mouth')
        assert ui('D.state[D.rec[selected]]===3')
        shot('mouth')
        click('[data-mode="land"]')
        click('#review')
        click('[data-row="0"]')
        assert ui('selected===M.sites.area[0].node')
        shot('area')
        point=ui('selected')
        click('#more')
        click('#saveSite')
        click('#home')
        click('#pin')
        click('[data-pin="0"]')
        assert point==ui('selected')
        click('[data-mode="past"]')
        shot('paleo')
        page.locator('#time').press('End')
        assert ui('M.history.year[frame]===0')
        shot('last')
        click('[data-mode="land"]')
        page.mouse.click(dev['width']*.5,dev['height']*.5)
        assert ui('selected>=0')
        click('#more')
        shot('details')
        page.keyboard.press('Escape')
        stats=ui("""() => ({seed:M.seed,vertices:M.n,faces:M.faces,sha:M.bed,
                    webglError:gl.getError(),screen:document.documentElement.scrollWidth,
                    bounds:[...document.querySelectorAll('header,#station,#layers,#tools')].map(e=>{
                       const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})})""")
        page.reload(timeout=90000)
        page.wait_for_function("document.body.dataset.ready==='yes'",timeout=90000)
        click('#pin')
        click('[data-pin="0"]')
        assert point==ui('selected')
        write(d/'record.json',dict(file_sha256=digest(src),browser=b.version,device=dev,first_ready_s=seconds,
             external_requests=requests,errors=errors,bookmark_revisit=point,stats=stats))
        b.close()
        assert not errors and not requests and not stats['webglError']
        assert stats['screen']==dev['width']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('d',type=Path)
    p.add_argument('--short',action='store_true')
    p.add_argument('--mobile',action='store_true')
    walk(**vars(p.parse_args()))
