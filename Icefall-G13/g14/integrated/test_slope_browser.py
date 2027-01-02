"""Run the offline user flow and check the rendered surveys against the solver."""
from pathlib import Path
import os,hashlib,argparse,time
import numpy as np
from playwright.sync_api import sync_playwright
from audit import SEEDS,digest,write

def truth(root,s):
    def checksum(x,dtype):return hashlib.sha256(np.asarray(x,dtype=dtype).tobytes()).hexdigest()
    work=root/'wood'/str(s)
    with np.load(root/'primary'/str(s)/'stage6.npz') as f,np.load(work/'slope1/mesh.npz') as m:
        base=f['f_bed']
        v=m['vertex']
        z=np.r_[base,np.sum(base[v]*m['bary'],axis=1)]
        before=dict(z=checksum(z,'<f4'))
        z[m['ids']]+=m['changes']
        after=dict(z=checksum(z,'<f4'))
        xy=f['xy']
        xy=np.vstack([xy,np.sum(xy[v]*m['bary'][:,:,None],axis=1)])
        tri=np.delete(f['tri'],m['retired'],axis=0)
        order=tri.min(1).argsort(kind='stable')
        tri=tri[order]
        first=tri.argmin(1)
        tri=tri[np.arange(len(tri))[:,None],(first[:,None]+np.arange(3))%3]
        common={k:checksum(a,'<i4') for k,a in zip('abc',np.vstack([tri,m['added']]).T)}
        common.update(x=checksum(xy[:,0]-19200,'<f4'),y=checksum(xy[:,1]-19200,'<f4'))
        with np.load(root/'slide'/str(s)/'a/primary.npz') as q:
            count=len(np.unique(q['release'][:,4]))
    with np.load(work/'riverSlide1/route.npz') as r:
        for d,name in [(before,'old'),(after,'')]:
            d.update(common,flow=checksum(r[name+'flow'],'<f4'),pond=checksum(r[name+'depth'],'<f4'),
                     rec=checksum(r[name+'rec'],'<i4'))
    return count,before,after

def run(root,s,src,out,mobile):
    out.mkdir(parents=True,exist_ok=False)
    count,before,after=truth(root,s)
    errors=[]
    requests=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
            args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                  '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        view=dict(width=390,height=844) if mobile else dict(width=1280,height=820)
        page=browser.new_page(viewport=view,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        page.set_default_timeout(120000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda q:requests.append(q.url[:120]) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        js=page.evaluate
        start=time.monotonic()
        def click(name):page.locator('#'+name).click()
        def tick():
            js("()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(1))))")
            if errors or requests or js('gl.getError()!==0'):raise AssertionError([errors,requests])
        def shot(name):
            tick()
            page.screenshot(path=str(out/f'{name}.png'))
            print(name,round(time.monotonic()-start,2),flush=True)
        def check(expected):
            actual=js("""async (keys)=>{
              const sums={};
              for(const key of keys){
                const q=await crypto.subtle.digest('SHA-256',scene.data[key]);
                sums[key]=Array.from(new Uint8Array(q),a=>a.toString(16).padStart(2,'0')).join('');
              }
              return sums;
            }""",list(expected))
            assert actual==expected,[k for k in actual if actual[k]!=expected[k]]
            return actual
        def cover():
            bad=js("""()=>Array.from(document.querySelectorAll('#ui button,#ui input')).filter(e=>{
              const r=e.getBoundingClientRect();
              return r.width>0&&(r.left<0||r.right>innerWidth||r.top<0||r.bottom>innerHeight||
                       !e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)));
            }).map(e=>e.id||e.textContent)""")
            assert not bad,bad
        page.goto(src.resolve().as_uri())
        page.wait_for_function("document.body.dataset.ready==='yes'||document.querySelector('#meter').hidden")
        if not js("document.body.dataset.ready==='yes'"):raise RuntimeError(page.locator('#progress').inner_text())
        assert js('M.seed')==s and js('M.slope.count')==count
        result=dict(seed=s,size=view,viewer=digest(src),count=count)
        click('review')
        page.locator('[data-summit]').first.click()
        assert js('selected===M.slope.summits[0].id')
        shot('summit')
        click('review')
        page.locator('[data-summit]').last.click()
        assert js('selected===M.slope.summits.at(-1).col.id')
        entry=js('JSON.stringify(cam)')
        click('stormMode')
        click('slipCheck')
        shot('first')
        cover()
        result['after']=check(after)
        click('treeNext')
        assert js('trees.event===1')
        click('treePrev')
        assert js('trees.event===0')
        click('treePrev')
        assert js('trees.event===M.slope.count-1')
        click('treeMax')
        assert js('trees.event===M.slope.largest')
        shot('largest')
        result['area']=js("eventStat('area')")
        click('treeLong')
        assert js('selected===M.slope.high.vertex')
        shot('fill')
        q=js('[selected,scene.data.z[selected],scene.data.delta[selected]]')
        assert q[2]>0.
        click('initial')
        shot('before')
        result['before']=check(before)
        a=js('[selected,scene.data.z[selected]]')
        assert a[0]==q[0] and abs(q[1]-a[1]-q[2])<.00015,(a,q)
        click('final')
        click('change')
        shot('relief')
        click('field')
        assert js('field.on&&Math.abs(cam.z-scene.data.z[selected]-1.7)<.0001')
        shot('eye')
        click('backMap')
        click('treeFlow')
        assert js('network&&selected===M.slope.link.vertex&&scene.data.pond[selected]>slopeData.gBeforePond[selected]')
        result['dep_m']=js('scene.data.pond[selected]')
        shot('pool')
        click('treeNotes')
        assert 'Annual supply' in page.locator('#inside').inner_text()
        click('close')
        click('windCheck')
        assert js('!trees.slope&&selected===D.gAnchor[M.storm.first]')
        click('slipCheck')
        assert js('trees.slope&&trees.event===M.slope.link.event')
        page.locator('[data-mode="land"]').click()
        assert js('JSON.stringify(cam)')==entry and js('scene===modern')
        click('waterMode')
        assert js('scene===modern&&mode==="water"')
        tick()
        browser.close()
    result.update(errors=errors,requests=requests)
    write(out/'report.json',result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--mobile',action='store_true')
    run(**vars(p.parse_args()))
