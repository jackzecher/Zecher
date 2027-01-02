"""Offline field projection, ray/terrain closure, navigation and bookmark checks."""
import argparse,os,time,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from audit import digest,write

def run(src,out,mobile=False):
    out.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
             args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                   '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        dev=dict(width=390,height=844) if mobile else dict(width=1030,height=704)
        page=b.new_page(viewport=dev,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        page.set_default_timeout(90000)
        errors=[];requests=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda msg:print(msg.type,msg.text[:400],flush=True))
        page.on('request',lambda q:requests.append(q.url[:120]) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        def ready():
            page.wait_for_function("document.body.dataset.ready==='yes'||document.querySelector('#meter').hidden")
            if not page.evaluate("document.body.dataset.ready==='yes'"):
                raise RuntimeError(page.locator('#progress').inner_text())
        begin=time.monotonic()
        page.goto(src.resolve().as_uri())
        ready()
        record={'viewer':digest(src),'seconds':time.monotonic()-begin,'size':dev}
        print('ready',round(record['seconds'],2),flush=True)
        js=page.evaluate
        def shot(tag):
            js('()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>res(true))))')
            page.screenshot(path=str(out/f'{tag}.png'))
            print(tag,round(time.monotonic()-begin,2),flush=True)
        js("document.getElementById('field').click()")
        assert js("field.on && selected===M.crest && Math.abs(cam.z-height(D,selected)-1.7)<1.e-4")
        shot('summit')
        js("document.getElementById('backMap').click()")
        assert js('!field.on')
        # Revisit the exact first sample of the original survey, including
        # on histories whose current vertex IDs differ. No snapped camera.
        first=js('M.sites.area[0]')
        sites=Path(__file__).parent/'i1'/f"{js('M.seed')}-sites.json"
        point=json.loads(sites.read_text())['area'][0]
        x,y=point['x_m']-19200.,point['y_m']-19200.
        srcpoint=js('([x,y])=>cast([x,y,30000],[0,0,-1])',[x,y])
        record['first']=first
        record['cast']=srcpoint
        js('hit=>{focus(hit.i,1350);cam.x=hit.x;cam.y=hit.y;cam.z=hit.z;cam.yaw=-12;cam.elev=53}',srcpoint)
        shot('area')
        js('hit=>{startField();cam.elev=17;resite(hit.x,hit.y,56)}',srcpoint)
        shot('areaHigh')
        js("document.getElementById('stand').click()")
        shot('areaEye')
        record['ray']=js("""()=>{
          let error=0,missing=0,n=0;
          for(const row of [...M.sites.area,...M.sites.stratified,...M.sites.worst,...M.sites.prior]){
            const i=row.node,hit=cast([D.x[i],D.y[i],30000],[0,0,-1]);
            if(!hit){missing++;continue}
            error=Math.max(error,Math.abs(hit.bed-height(D,i)));n++;
          }
          return {error,n,missing};
        }""")
        assert record['ray']['error']<.001 and record['ray']['missing']==0,record['ray']
        here=js('({x:cam.x,y:cam.y})')
        js('fieldMove(3,4)')
        assert js('p=>Math.abs(Math.hypot(cam.x-p.x,cam.y-p.y)-5)<1.e-6',here)
        js("()=>{cam.elev=73;resite(cam.x,cam.y,50)}")
        hit=js("fieldPick(w/2,h/2)")
        assert hit and abs(hit['x']-js('cam.x'))<100
        back=js("hit=>cast([hit.x,hit.y,30000],[0,0,-1])",hit)
        assert abs(hit['z']-back['z'])<1.e-5,(hit,back)
        js("()=>{pins();document.getElementById('saveSite').click()}")
        saved=js('({...cam,above:field.above})')
        page.reload()
        ready()
        js("()=>{pins();document.querySelector('[data-pin]').click()}")
        assert js("field.on")
        assert saved==js('({...cam,above:field.above})')
        js('()=>{stopField();home()}')
        assert not js('field.on')
        assert js('gl.getError()')==0
        assert not errors and not requests,(errors,requests)
        record.update(bookmark=saved,reflected=back,errors=errors,external=requests)
        write(out/'record.json',record)
        b.close()
        print('passed',record['ray'],flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('src',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--mobile',action='store_true')
    run(**vars(ap.parse_args()))
