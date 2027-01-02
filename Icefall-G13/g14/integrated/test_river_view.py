"""Visit each river crossing, including missing width measurements, on the offline map."""
import argparse,os
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from audit import digest,SEEDS,write
from gauge import read
D=Path(__file__).resolve().parent

def run(src,out,version,s,mobile):
    course=D/version/f'{s}-course.json'
    data=read(course)
    rows=data['stations']
    size=dict(width=390,height=844) if mobile else dict(width=1376,height=860)
    out.mkdir(parents=True,exist_ok=False)
    errors=[]
    requests=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
             args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                   '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        page=browser.new_page(viewport=size,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        page.set_default_timeout(90000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url[:125]) if r.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
        js=page.evaluate
        tap=lambda el:page.locator(el).click()
        def shot(name):
            js('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(1))))')
            page.screenshot(path=str(out/(name+'.png')))
            assert not errors and not requests and not js('gl.getError()'),(errors,requests)
            bad=js("""()=>Array.from(document.querySelectorAll('#ui button,#ui input,#ui select,#reachStatus')).filter(e=>{
              const a=e.getBoundingClientRect();return a.width>0&&(a.left<0||a.top<0||a.right>innerWidth+.5||
               a.bottom>innerHeight+.5||!e.contains(document.elementFromPoint(a.left+a.width/2,a.top+a.height/2)));
            }).map(e=>e.id||e.textContent)""")
            assert not bad,bad
        page.goto(src.resolve().as_uri())
        page.wait_for_function("document.body.dataset.ready==='yes'||document.querySelector('#meter').hidden")
        assert not errors and js('mainCourse.survey')==digest(course),(errors,requests)
        assert js('M.id')==data['terrain'] and js('M.seed')==s
        tap('#cutMode')
        assert page.locator('#reachPanel').is_hidden()
        tap('[data-example="2"]')
        assert js("!$('reachPanel').hidden&&reachIndex===-1")
        tap('#reachUp')
        assert js("reachIndex===0&&$('reachDown').disabled")
        shot('near')
        tap('#reachUp')
        assert js('reachIndex===1')
        tap('#reachDown')
        assert js('reachIndex===0')
        # Dispatch each change in a single turn to exercise the geometry without
        # incurring one software GPU redraw per station on the test host.
        values=js("""()=>mainCourse.stations.map((s,i)=>{
          const x=$('reachSelect');x.value=String(i);x.dispatchEvent(new Event('change'));
          const z=alongCut(cut.at),a=cut.a,b=cut.b;
          const at=t=>alongCut(t)[1];
          const sides=[s.left,s.right].map((side,j)=>side.intercepts_m.map(t=>t===null?null:at(720+(2*j-1)*t)));
          return [reachIndex,reachRow().node,cut.length,cut.at,...a,...b,z[1],z[1]-z[2],sides,$('reachStatus').textContent]
        })""")
        assert len(values)==len(rows)
        worst=0.
        hits=0
        for i,(a,r) in enumerate(zip(values,rows,strict=True)):
            assert a[:2]==[i,r['node']] and a[11]
            if r['widths_m'][1] is None:assert 'No +40 m span' in a[11]
            else:assert 'at +40 m' in a[11]
            vec=np.asarray(r['left_unit'])*720
            pos=np.asarray(r['xy'])-19200
            np.testing.assert_allclose(a[2:8],np.r_[1440.,720.,pos+vec,pos-vec],rtol=0,atol=1.e-6)
            diffs=[abs(a[8]-r['bed_m']),abs(a[9]-r['sed_m'])]
            for j,key in enumerate(['left','right']):
                for m,h in enumerate([20,40,80]):
                    z=a[10][j][m]
                    if r[key]['intercepts_m'][m] is None:assert z is None
                    else:
                        hits+=1
                        diffs.append(abs(z-(r['bed_m']+h)))
            worst=max(worst,*diffs)
        assert worst<.05,worst
        assert js("$('reachUp').disabled")
        shot('high')
        k=next(i for i,r in enumerate(rows) if r['full'] and r['open'] and r['q_ls']>=30.)
        page.locator('#reachSelect').select_option(str(k))
        assert js('reachIndex')==k
        shot('measured')
        page.locator('#crossing').press('End')
        assert js('cut.at===cut.length') and js('reachIndex')==k
        tap('#cutAbout')
        content=page.locator('#inside').inner_text()
        assert 'River station' in content and 'Valley width at +40 m' in content
        tap('#close')
        tap('[data-example="1"]')
        assert js("$('reachPanel').hidden&&reachIndex===-1")
        tap('[data-example="2"]')
        tap('#reachDown')
        assert js('reachIndex')==len(rows)-1
        tap('#cutFollow')
        assert js("mode==='land'&&selected")==rows[-1]['node']
        assert not errors and not requests and not js('gl.getError()')
        browser.close()
    print(s,len(rows),hits,worst,size,flush=True)
    write(out/'report.json',dict(seed=s,viewer=digest(src),size=size,course=digest(course),stations=len(rows),
         crossings=hits,worst_m=worst,errors=errors,requests=requests))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('version',choices=['i5','i7'])
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('--mobile',action='store_true')
    run(**vars(p.parse_args()))
