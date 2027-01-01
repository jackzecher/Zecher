"""Independent illumination and triangle-normal changes at the two fixed targets."""
from pathlib import Path
import argparse
import hashlib
import json
import os
from playwright.sync_api import sync_playwright


def run(base,seed):
    src=base/f'Icefall-Relief-{seed}.html'
    path=base/'angles'
    path.mkdir(exist_ok=True)
    clock={}
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),
                                   args=['--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
        p=browser.new_page(viewport={'width':1280,'height':850},offline=True)
        p.set_default_timeout(360000)
        p.on('pageerror',lambda x:errors.append(str(x)))
        p.goto(src.resolve().as_uri())
        p.wait_for_function('typeof frames==="number"&&frames>0')
        positions={}
        for site in (4,3):
            for key in ('G13','F1'):
                for light in ('NW','NE'):
                    for normal in ('flat','smooth'):
                        x=[site,key,light=='NE',normal=='flat']
                        old=p.evaluate("""([i,k,e,f])=>{
                            const n=frames;
                            choose(k);site(i);
                            if(S.east!==e)$('light').click();
                            if(S.face!==f)$('faces').click();
                            $('mode').selectedIndex=3;legend();
                            return n;
                        }""",x)
                        p.wait_for_function('t=>frames>t',arg=old)
                        result=p.evaluate("""()=>({pair:[S.site,S.id,S.east,S.face],v:S.mode,
                            view:[S.x,S.y,S.a,S.d,S.t],tilt:camera().t,
                            submitted:sets[S.id].drawn,err:gl.getError()})""")
                        if (result['pair']!=x or result['v']!=3 or result['submitted']<1 or
                            result['err'] or errors or positions.setdefault(site,result['view'])!=result['view']):
                            raise AssertionError((result,errors))
                        label=f'{seed}-{key}-{site}-{light}-{normal}'
                        image=p.screenshot(type='jpeg',quality=95)
                        (path/(label+'.jpg')).write_bytes(image)
                        result['sha256']=hashlib.sha256(image).hexdigest()
                        clock[label]=result
                        print(label,result['tilt'],flush=True)
        browser.close()
    (path/f'{seed}-angles.json').write_text(json.dumps(clock,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('base',type=Path)
    args.add_argument('seed',type=int)
    run(**vars(args.parse_args()))
