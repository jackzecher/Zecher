"""Compare the browser's continuous material sections with raw double precision states."""
import argparse,os,sys,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from audit import SEEDS,digest,write
from gauge import load
import numpy as np
from scipy.spatial import cKDTree

def dot(x,y):return np.sum(x*y,axis=-1)
def det(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]

def verify(w,s,samples):
    p=w/'primary'/str(s)/'stage6.npz'
    b=load(p,keys='xy tri f_bed f_sed f_cum'.split())
    sys.path.insert(0,str(w/'build/engine'))
    import world
    geo=world.Geology(s)
    g=geo.at(b.xy)
    vals=np.stack([b.f_bed,b.f_bed-b.f_sed,b.f_cum+g['zu']+g['warp']],axis=1)
    if (w/'sheets.json').exists():
        across=(b.xy[:,1]-19200)*np.cos(geo.strike)-(b.xy[:,0]-19200)*np.sin(geo.strike)
        vals=np.column_stack((vals,b.f_cum+g['warp']+.70*across))
    # Locate independent barycentric containment using triangle centres and
    # the original horizontal coordinates. Never use browser triangle IDs.
    tree=cKDTree(b.xy[b.tri].mean(1))
    ans={}
    for kind,d in samples.items():
        u=np.asarray(d['positions'])
        loc=u[:,:2]+19200.
        dist,ids=tree.query(loc,k=64)
        corners=b.tri[ids]
        a,x,y=np.moveaxis(b.xy[corners],2,0)
        e=loc[:,None]-a
        area=det(x-a,y-a)
        m=det(e,y-a)/area
        n=det(x-a,e)/area
        bary=np.stack((1.-m-n,m,n),axis=-1)
        ok=bary.min(axis=2)
        j=ok.argmax(1)
        i=np.arange(len(loc))
        if ok[i,j].min()< -1.e-8:raise ArithmeticError('outside surface')
        ref=np.einsum('ij,ijk->ik',bary[i,j],vals[corners[i,j]])
        error=np.max(abs(ref-u[:,2:2+vals.shape[1]]),axis=0)
        ans[kind]=dict(n=len(loc),distance_m=d['length'],max_error_m=error,ends=d['ends'])
        if np.max(error)>.02:raise ValueError((kind,error))
    return ans

def run(w,s,src,out,mobile):
    out.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    samples={}
    errors=[]
    requests=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
             args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                   '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        size=dict(width=390,height=844) if mobile else dict(width=1376,height=860)
        page=browser.new_page(viewport=size,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        page.set_default_timeout(90000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url[:125]) if r.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
        js=page.evaluate
        def tick():
            js('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(1))))')
            if errors or requests or js('gl.getError()!==0'):raise ValueError([errors,requests])
        def shot(k):
            tick()
            page.screenshot(path=str(out/f'{k}.png'))
            print(s,k,round(time.monotonic()-start,2),flush=True)
        def click(s):page.locator('#'+s).click()
        def record(k):
            shot(k)
            bad=js("""()=>Array.from(document.querySelectorAll('#ui button,#ui input')).filter(e=>{
              const a=e.getBoundingClientRect();return a.width>0&&(a.left<0||a.top<0||a.right>innerWidth+.5||
               a.bottom>innerHeight+.5||!e.contains(document.elementFromPoint(a.left+a.width/2,a.top+a.height/2)));
            }).map(e=>e.id||e.textContent)""")
            assert not bad,bad
            samples[k]=js("""()=>({ends:[cut.a.slice(0,2),cut.b.slice(0,2)],length:cut.length,
               positions:Array.from({length:101},(_,i)=>{const t=i*cut.length/100;
                 return [...cutXYZ(t).slice(0,2),...alongCut(t).slice(1,5)]})})""")
        page.goto(src.resolve().as_uri())
        page.wait_for_function("document.body.dataset.ready==='yes'||document.querySelector('#meter').hidden")
        if not js("document.body.dataset.ready==='yes'"):raise ValueError(page.locator('#progress').inner_text())
        assert js('M.seed')==s and js('M.id')==digest(w/f'primary/{s}/stage6.npz')
        shot('initial')
        click('cutMode')
        labels=js("M.section.sections.map(e=>e.label)")
        for i,k in enumerate(labels):
            if i:page.locator(f'[data-example="{i}"]').click()
            assert js('cut.chosen')==i
            record(k)
        click('cutAbout')
        assert 'Loose thickness' in page.locator('#inside').inner_text()
        shot('key')
        click('close')
        page.locator('[data-example="1"]').click()
        click('drawCut')
        vw,vh=size.values()
        for x,y in [(.27,.38),(.66,.42)]:page.mouse.click(x*vw,y*vh)
        assert js('cut.chosen===-1&&cut.pending===null')
        record('custom')
        page.locator('#crossing').press('Home')
        assert js('cut.at===0')
        page.locator('#crossing').press('End')
        assert js('cut.at===cut.length')
        page.locator('#sectionGraph').click()
        assert js('cut.at>0&&cut.at<cut.length')
        expected=js("locate(...cutXYZ(cut.at).slice(0,2))")
        click('cutFollow')
        assert js("mode==='land'&&selected") == expected
        click('review')
        page.locator('[data-summit]').first.click()
        assert js("mode==='land'&&selected===M.section.summits[0].id")
        page.locator('[data-mode="past"]').click()
        click('cutMode')
        assert js("scene===modern&&mode==='section'&&cut.chosen===-1")
        tick()
        browser.close()
    checked=verify(w,s,samples)
    print(checked,flush=True)
    write(out/'report.json',dict(seed=s,viewer=digest(src),size=size,sections=checked,errors=errors,requests=requests))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--mobile',action='store_true')
    run(**vars(p.parse_args()))
