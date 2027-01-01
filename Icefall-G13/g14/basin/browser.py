"""Test offline, interactive maps against paired double precision queries."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

def verify(page,source,seed,out):
    file=(source/f'Icefall-Watershed-{seed}.html').resolve()
    folder=source/str(seed)
    begin=time.monotonic()
    page.goto(file.as_uri(),timeout=260000,wait_until='domcontentloaded')
    page.wait_for_function("()=>window.atlas || document.getElementById('loading').textContent.includes('Cannot')",timeout=190000)
    if not page.evaluate('!!window.atlas'):raise RuntimeError(page.inner_text('#loading'))
    elapsed=time.monotonic()-begin
    page.screenshot(path=out/f'{seed}-desktop.png')
    peak={}
    ref=json.loads((folder/'queries.json').read_text())
    assert len(ref)==28
    for row in ref:
        got=page.evaluate("""i=>{
          const {M,meta}=atlas;
          const t=M.query(M.byID[i]);
          const {hit,delivery,profile,...values}=t;
          return {...values,limit:meta.stats.limit_m3s,seed:meta.seed};
        }""",row['i'])
        if got['seed']!=seed:raise ValueError('wrong seed')
        for k in ('i','nodes','outlet'):
            if got[k]!=row[k]:raise ValueError((k,got[k],row[k]))
        for k in ('x','y','z','area','fast','slow','q','outside','direct','cross'):
            e=abs(got[k]-row[k])
            peak[k]=max(peak.get(k,0),e)
            lim=1.e-6*row['q']+got['limit']
            if k=='area':lim=1.e-6*row['area']
            if k in ('x','y'):lim=.003
            if k=='z':lim=.0005
            if e>lim:raise ValueError((k,e,lim))
    print('reference tests complete',seed,peak,flush=True)
    page.locator('#layer').select_option('ne')
    page.locator('#rivers').click()
    page.locator('#map').focus()
    page.keyboard.press('=')
    page.keyboard.press('ArrowLeft')
    page.locator('#gauge').select_option(index=2)
    saved=page.evaluate('atlas.code()')
    page.locator('#plot').focus()
    page.keyboard.press('ArrowLeft')
    assert page.evaluate('atlas.code()')!=saved
    page.locator('#fit').click()
    page.locator('#layer').select_option('sediment')
    page.locator('#origin').click()
    page.locator('summary').click()
    page.locator('#jump').fill(saved)
    page.locator('#jump').press('Enter')
    assert page.evaluate('atlas.code()')==saved
    assert not page.evaluate("atlas.restore('999999/10/nw/0/4/1/1/0/0')")
    page.locator('#focus').click()
    page.screenshot(path=out/f'{seed}-reach.png')
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#fit').tap()
    page.locator('#layer').select_option('habitat')
    page.locator('#rivers').tap()
    page.wait_for_function("()=>document.querySelector('canvas').width<=780")
    xy=page.evaluate('''()=>atlas.screen(atlas.M.sites[0])''')
    box=page.locator('#map').bounding_box()
    page.touchscreen.tap(box['x']+xy[0],box['y']+xy[1])
    j=page.evaluate('atlas.reading.index')
    p=page.evaluate("()=>atlas.screen(atlas.reading.index)")
    assert abs(p[0]-xy[0])<8 and abs(p[1]-xy[1])<8,(xy,p)
    page.screenshot(path=out/f'{seed}-mobile.png')
    page.locator('#open').tap()
    page.wait_for_function("()=>document.querySelector('#open').getAttribute('aria-expanded')==='true'")
    assert page.evaluate("atlas.reading.index")==j
    page.locator('#about').tap()
    assert page.locator('dialog').is_visible()
    page.locator('#close').tap()
    page.screenshot(path=out/f'{seed}-observations.png')
    for w,h in [(320,650),(393,852),(844,390),(1220,730)]:
        page.set_viewport_size({'width':w,'height':h})
        widths=page.evaluate("""()=>['#controls','#reading','#bar','body'].map(
          q=>{const a=document.querySelector(q);return a.scrollWidth-a.clientWidth})""")
        if max(widths)>2:raise ValueError((w,widths))
    with file.open('rb') as fp:identity=hashlib.file_digest(fp,'sha256').hexdigest()
    return dict(viewer_sha256=identity,queries=len(ref),max_abs_error=peak,
                desktop_ready_s=elapsed,bookmark=saved,gesture='Chromium touch emulation, tap',seed=seed)

def main(root,seed,out):
    out.mkdir(exist_ok=True,parents=True)
    errors=[]
    with sync_playwright() as playwright:
        options=dict(headless=True,args=['--disable-gpu','--no-sandbox','--disable-dev-shm-usage'])
        if os.environ.get('ICE_CHROMIUM'):options['executable_path']=os.environ['ICE_CHROMIUM']
        browser=playwright.chromium.launch(**options)
        page=browser.new_page(viewport={'width':1360,'height':860},has_touch=True,offline=True)
        page.set_default_timeout(65000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if r.url.startswith(('http:','https:')) else None)
        try:
            result=verify(page,root,seed,out)
            result['chromium']=browser.version
        finally:
            browser.close()
        if errors: raise ValueError(errors)
        (out/f'{seed}-browser.json').write_text(json.dumps(result,indent=1)+'\n')
        print('passed',result,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    main(**vars(p.parse_args()))
