"""Run the offline user flow and check the rendered surveys against the solver."""
from pathlib import Path
import os,hashlib,argparse,time
import numpy as np
from playwright.sync_api import sync_playwright
from audit import SEEDS,digest,write

def truth(root,s):
    def checksum(x,dtype):return hashlib.sha256(np.asarray(x,dtype=dtype).tobytes()).hexdigest()
    work=root/'wood'/str(s)
    with np.load(root/'primary'/str(s)/'stage6.npz') as f,np.load(work/'mesh2/mesh.npz') as m:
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
        count=len(m['events'])
    with np.load(work/'river4/route.npz') as r:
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
        assert js('M.seed')==s and js('M.storm.count')==count
        entry=js('JSON.stringify(cam)')
        result=dict(seed=s,size=view,viewer=digest(src),count=count)
        click('stormMode')
        shot('first')
        cover()
        result['after']=check(after)
        click('treeNext')
        assert js('trees.event===(M.storm.first+1)%M.storm.count')
        click('treePrev')
        click('treeMax')
        assert js('trees.event===M.storm.largest')
        shot('largest')
        q=js('[selected,scene.data.z[selected],D.gDelta[selected]]')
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
        click('treeLong')
        assert js('trees.event===M.storm.farthest')
        click('treeFlow')
        assert js('network&&selected===M.storm.link.vertex&&scene.data.pond[selected]>D.gBeforePond[selected]')
        result['dep_m']=js('scene.data.pond[selected]')
        shot('pool')
        click('treeNotes')
        assert 'Annual supply' in page.locator('#inside').inner_text()
        click('close')
        page.locator('[data-mode="land"]').first.click()
        assert js("scene===modern&&trees.mesh===null&&mode==='land'") and js('JSON.stringify(cam)')==entry
        if js('!!M.hydro'):
            from hydrograph import encode
            from gauge import check as register,series
            click('waterMode')
            def verify_calendar(field):
                sums=js("""async ()=>{
                  const result={};
                  for(const key of ['wQ','wStock','wRelease','wLevel','wSea']){
                    const buf=await crypto.subtle.digest('SHA-256',D[key]);
                    result[key]=Array.from(new Uint8Array(buf),n=>n.toString(16).padStart(2,'0')).join('');
                  }
                  return result;
                }""")
                if field:
                    h=hashlib.sha256()
                    v=hashlib.sha256()
                    for a in series(register(root,s,'season')):
                        h.update(encode(getattr(a,field)).astype('<u2').tobytes())
                        v.update((a.wet_capacity if field=='Q' else a.dry_capacity).astype('<f4').tobytes())
                    assert h.hexdigest()==sums['wQ'] and v.hexdigest()==sums['wStock']
                return sums
            result['calendar']=verify_calendar('Q')
            click('empty')
            assert js('calendarState.empty')
            result['empty']=verify_calendar('dry')
            if not page.locator('#gap').is_disabled():
                click('gap')
                assert js('selected===M.twin.peak')
                result['gap']=js('[selected,calendarState.day,dailyAt(selected,calendarState.day)]')
                shot('empty')
            click('filled')
            assert result['calendar']==verify_calendar(None) and not js('calendarState.empty')
            if 'gap' in result:
                result['other_flow']=js('dailyAt(selected,calendarState.day)')
                assert result['other_flow']!=result['gap'][-1]
                shot('full')
            click('lakeGauge')
            assert js("mode==='water'&&poolIndex(selected)>=0")
            i=js('selected')
            click('stormMode')
            click('waterMode')
            assert js("mode==='water'&&scene===modern&&poolIndex(selected)>=0") and js('selected')==i
            assert js('M.leak.deficit.length===M.hydro.pools')
            js('()=>{const k=M.leak.deficit.findIndex(v=>v>0);focus(D.wMember.indexOf(k+1),650)}')
            assert 'leak risk' in page.locator('#dailyName').inner_text()
            click('methodGauge')
            assert 'Full-lake shortfall' in page.locator('#inside').inner_text()
            shot('warning')
            click('close')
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
