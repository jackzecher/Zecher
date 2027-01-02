"""Run an actual offline user path and compare decoded values with the archive."""
import os,time,argparse,json
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from audit import digest,write

def probe(src,archive,out,mobile):
    out.mkdir(parents=True,exist_ok=False)
    audit=json.loads((archive/'audit.json').read_text())
    errors=[]
    net=[]
    start=time.monotonic()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
            args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                  '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        size=dict(width=390,height=844) if mobile else dict(width=1280,height=820)
        page=b.new_page(viewport=size,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        page.set_default_timeout(100000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda q:net.append(q.url[:120]) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        js=page.evaluate
        def ready():
            page.wait_for_function("document.body.dataset.ready==='yes'||document.getElementById('meter').hidden")
            if not js("document.body.dataset.ready==='yes'"):raise RuntimeError(page.locator('#progress').inner_text())
        def tick():
            js('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
            if errors or net or js("gl.getError()!==gl.NO_ERROR"):raise AssertionError([errors,net])
        def shot(tag):
            tick()
            page.screenshot(path=str(out/f'{tag}.png'))
            print(tag,round(time.monotonic()-start,2),flush=True)
        def click(id):
            page.locator('#'+id).click()
        page.goto(src.resolve().as_uri())
        ready()
        report=dict(size=size,viewer=digest(src),startup=time.monotonic()-start)
        assert js('M.id')==audit['start']['input'] and js('M.hydro.source')==audit['ledger']
        click('waterMode')
        assert js("mode==='water'&&selected===M.outlet&&calendarState.day===0")
        shot('year')
        visual=js("""()=>{
          const bad=[];
          for(const e of document.querySelectorAll('#ui button,#ui input,#series')){
            const box=e.getBoundingClientRect();
            if(!box.width)continue;
            const a=document.elementFromPoint(box.x+box.width/2,box.y+box.height/2);
            if(!e.contains(a)||box.left<0||box.top<0||box.bottom>innerHeight||box.right>innerWidth)bad.push(e.id||e.textContent);
          }
          return bad;
        }""")
        report['border_gap_px']=js("""()=>{
           const b=basis(),edge=document.getElementById('context').getBoundingClientRect().top;
           let margin=Infinity;
           for(let i=0;i<M.n;i++)if(D.state[i]!==3){
             const y=project(D.x[i],D.y[i],height(D,i),b)[1];margin=Math.min(margin,edge-y);
           }
           return margin;
        }""")
        if size['height']>=700:assert report['border_gap_px']>=8,report
        report['covered']=visual
        assert not visual,visual
        for key,button in (('outlet','mainGauge'),('first','firstGauge')):
            click(button)
            node=js('selected')
            info=audit[key]
            assert node==info['node']
            q=np.asarray(js("Array.from({length:M.hydro.count},(_,j)=>dailyAt(selected,j))"))
            lo,hi=info['daily_m3s']['minimum'],info['daily_m3s']['maximum']
            if not info['is_pool']:
                np.testing.assert_allclose([q.min(),q.max()],[lo,hi],rtol=.0003,atol=2.5e-7)
                counts=[(q>0).sum()]+[(q>=k).sum() for k in (.008,.03,.3)]
                np.testing.assert_array_equal(counts,info['days'])
            report[key]=dict(node=node,peak=q.max(),minimum=q.min())
            click('wettest')
            assert js('calendarState.day')==int(q.argmax())
            if key=='outlet':shot('peak')
            click('driest')
            assert js('calendarState.day')==int(q.argmin())
            if key=='outlet':shot('low')
        click('lakeGauge')
        click('wettest')
        shot('lake')
        assert js("poolIndex(selected)>=0&&calendarState.surface.used>0&&calendarState.lines.used>0")
        click('methodGauge')
        assert 'Stored' in page.locator('#inside').inner_text()
        click('close')
        js("()=>{const s=document.getElementById('day');s.value=2;s.dispatchEvent(new Event('input'))}")
        assert js('calendarState.day===2')
        click('runYear')
        page.wait_for_function('calendarState.day>2')
        js('pauseWater()')
        assert js('calendarState.timer===null')
        if not mobile:
            js("setWaterDay(2)")
            mark=js('[selected,cam.x,cam.y,cam.span]')
            click('pin')
            click('saveSite')
            page.reload()
            ready()
            click('pin')
            page.locator('[data-pin="0"]').click()
            tick()
            assert js("mode==='water'&&calendarState.day===2")
            assert js('[selected,cam.x,cam.y,cam.span]')==mark
        page.locator('[data-mode="past"]').click()
        tick()
        page.locator('[data-mode="path"]').click()
        tick()
        page.locator('[data-mode="land"]').click()
        tick()
        assert js("!field.on&&mode==='land'&&!calendarState.timer")
        b.close()
    write(out/'report.json',dict(**report,total_s=time.monotonic()-start,network=net,errors=errors))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('archive',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--mobile',action='store_true')
    probe(**vars(p.parse_args()))
