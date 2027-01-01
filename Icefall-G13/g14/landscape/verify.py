"""Exercise both complete meshes through the shipped page in offline Chromium."""
import argparse,time,os,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np

def run(root,seed,width,height):
    p=root/f'Icefall-Relief-{seed}.html'
    tag=f'{seed}-{width}'
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
        tab=b.new_page(viewport={'width':width,'height':height},offline=True,is_mobile=width<800,has_touch=width<800)
        errors=[]
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.on('request',lambda req:None if req.url==p.resolve().as_uri() else errors.append(req.url[:100]))
        tab.set_default_timeout(360000)
        result=dict(seed=seed,screen=[width,height],engine=b.version,sha=hashlib.sha256(p.read_bytes()).hexdigest(),tests=[])
        clock=time.monotonic()
        def inspect(label,capture=False):
            a=tab.evaluate("""() => {
                const h=camera(),q=sets[S.id],o=sample(q,S.x,S.y);
                const px=new Uint8Array(4);
                gl.readPixels(cv.width>>1,cv.height>>1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);
                return {id:S.id,E:S.x,N:S.y,elev:o.height,q:o.flow,K:o.erode,cover:o.cover,err:gl.getError(),
                    preset:S.site,light:S.east,face:S.face,mode:S.mode,dist:S.d,tilt:h.t,center:[...px],aspect:cv.width/cv.height,
                    mesh:q.n,submitted:q.drawn,canvas:[cv.width,cv.height],width:document.documentElement.scrollWidth,
                    errors:[sets.G13.maxErr,sets.F1.maxErr],
                    controls:[...document.querySelectorAll('header button,aside,section,nav,nav button,#key')].map(e=>{
                      let r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]
                    })};
            }""")
            print(tag,label,a['submitted'],round(time.monotonic()-clock,1),flush=True)
            assert a['submitted']>0 and a['err']==0 and min(a['center'][:3])>0 and a['width']==width
            assert max(a['errors'])<.01
            assert tab.evaluate('()=>{const nav=document.querySelector("nav");return nav.scrollWidth<=nav.clientWidth&&nav.scrollHeight<=nav.clientHeight}')
            for x,y,u,v in a['controls']:assert min(x,y)>=-1 and u<=width+1 and v<=height+1
            a['trial']=label
            if capture:
                output=root/f'{tag}-{label}.jpg'
                tab.screenshot(path=str(output),quality=90)
                rgb=np.array(Image.open(output).convert('RGB'))
                if np.std(rgb[height//3:2*height//3,width//3:2*width//3])<3:raise ValueError('blank')
            assert not errors,errors
            result['tests'].append(a)
            return a
        def action(label,cmd,capture=False):
            n=tab.evaluate('frames')
            tab.evaluate('()=>{'+cmd+'}')
            tab.wait_for_function(f'frames>{n}')
            return inspect(label,capture)
        def start(first):
            if first:tab.goto(p.resolve().as_uri())
            else:tab.reload()
            tab.wait_for_function('typeof frames==="number"&&frames>0')
            return inspect('overview' if first else 'reload',first)
        old=start(True)
        if width==1280:
            poses=tab.evaluate("""()=>{
              const prev={...S},arr=[];
              function shot(i,a,t,d){
                S.site=i;S.a=a;S.t=t;S.d=d;
                const h=camera();
                arr.push({seed:SEED,site:i,angle:a,tilt:t,request_m:d,actual_deg:h.t,range_m:h.D});
              }
              sites.forEach(([,x,y,d,a,t],i)=>{
                S.x=x;S.y=y;shot(i,a,t,d);
                for(let az=0;az<360;az+=30)for(let el of [9,15])
                   for(let range of [175,350,1550])shot(i,az,el,range);
              });
              Object.assign(S,prev);return arr;
            }""")
            assert len(poses)==73*tab.locator('#presets button').count()
            for row in poses:
                assert abs(row['range_m']-row['request_m'])<1e-6
                assert row['tilt']-1e-8<=row['actual_deg']<=90
            (root/f'{seed}-sweep.json').write_text(json.dumps(poses,indent=1,allow_nan=False)+'\n')
        count=tab.locator('#presets button').count()
        for site in range(count):
            if not site:h=old
            else:h=action('G13-'+str(site),f"$('stock').click();$('presets').children[{site}].click()",site in (2,4))
            j=action('F1-'+str(site),f"$('test').click();$('presets').children[{site}].click()",site in (0,4,5))
            for fld in ('E','N','dist','tilt'):assert h[fld]==j[fld],(site,fld,h[fld],j[fld])
        target=action('layers',"""$('presets').children[4].click();$('light').click();$('faces').click();$('mode').selectedIndex=2;legend()""",True)
        assert target['face'] and target['light'] and target['mode']==2
        for index in (1,3):
            approach=action('near-'+str(index),f"S.a+=167;zoom(.23);$('mode').selectedIndex={index};legend()",index==3)
            retreat=action('far-'+str(index),'zoom(1/.23)')
            for k in ('elev','q','K','cover','E','N'):assert approach[k]==target[k]==retreat[k]
        action('map',"$('north').click();pan(12,5);$('plus').click()")
        action('point',"center(innerWidth*.52,innerHeight*.47)")
        fresh=start(False)
        for k in ('elev','q','K','cover','E','N','mesh','tilt','center'):assert fresh[k]==old[k],k
        result['seconds']=time.monotonic()-clock
        (root/f'{tag}-checks.json').write_text(json.dumps(result,indent=1)+'\n')
        b.close()

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('root',type=Path);a.add_argument('seed',type=int);a.add_argument('--mobile',action='store_true')
    c=a.parse_args()
    run(c.root,c.seed,*((390,844) if c.mobile else (1280,850)))
