"""Offline functional checks, real Chromium, no requests except the local file."""
from pathlib import Path
import os,sys,json,hashlib
from playwright.sync_api import sync_playwright


def exercise(browser,path,w,h,snap):
    tab = browser.new_page(viewport=dict(width=w,height=h),offline=True,
                           has_touch=w<800,is_mobile=w<800)
    url = path.resolve().as_uri()
    tab.set_default_timeout(60000)
    errors = []
    tab.on('pageerror',lambda exc:errors.append(str(exc)))
    tab.on('request',lambda req:None if req.url==url else errors.append(req.url[:100]))
    tab.goto(url)
    ev = tab.evaluate
    def ready():
        tab.wait_for_function("document.body.dataset.ready==='1'||document.body.dataset.ready==='error'")
        assert ev('document.body.dataset.ready')=='1' and not errors,errors
        assert ev('document.documentElement.scrollWidth<=innerWidth')
        assert ev('frame!==null && route.every((i,k)=>k===route.length-1||data.rec[i]===route[k+1])')
    def photo(name):
        if snap:
            tab.screenshot(path=str(snap/f'{name}_{w}.png'),full_page=True)
    def click(label):
        tab.locator('#'+label).click()
        tab.wait_for_function('!pending && !!frame')
    ready()
    assert '20.41' in tab.inner_text('#length')
    assert '42.38' in tab.inner_text('#area')
    photo('opening')
    report = []
    for seed in (281115,321492):
        tab.select_option('#seed',str(seed))
        ready()
        for k in (range(320,333) if w>=800 else (320,326,331,332)):
            ev("k=>{const t=document.querySelector('#moment');t.value=k-320;t.dispatchEvent(new Event('input'))}",k)
            ready()
            assert ev('route.join()===data.st.path.join()')
            point = ev('[data.st.seed,data.st.k,data.st.source,data.st.outlet,route.length,pos.at(-1),data.st.bad]')
            assert point[:2]==[seed,k]
            report.append(point)
        assert ev('!!data.st.checks')
        click('rise')
        assert ev('localView && (data.bits[route[station]] & 8) && zoom>=6')
        assert "Bed rises" in tab.inner_text('#condition')
        assert '1,562.5' in tab.inner_text('#change')
        photo('detail'+str(seed))
        click('reach')
        assert ev('!localView')
        click('reset')
        assert ev('auto && zoom===1')
    for val in ['plain','change','basins','sed','relief']:
        tab.select_option('#layer',val)
        tab.wait_for_function('!pending && !!frame')
        assert ev("document.querySelector('#layer').value")==val
    for btn in ['tilt','streams','alerts','lighting','basin']:
        click(btn)
    assert ev('light===-1 && camera()[1]>0')
    photo('tilt')
    for btn in ['tilt','streams','alerts','lighting','basin']:
        click(btn)
    click('in')
    assert ev('zoom>1')
    click('out')
    click('fit')
    box = tab.locator('#view')
    box.scroll_into_view_if_needed()
    pos = ev("""()=>{
        const i=data.st.path[Math.floor(route.length*.3)];
        return [frame.x[i]/dp,frame.y[i]/dp]
    }""")
    (box.tap if w<800 else box.click)(position=dict(zip(('x','y'),pos)))
    tab.wait_for_function('!pending && !!frame && !auto')
    assert ev('route.includes(selected) && data.rec[route.at(-1)]===route.at(-1)')
    click('follow')
    click('locate')
    assert ev('zoom>=6')
    tab.locator('#cursor').press('Home')
    assert ev('station===0')
    click('earlier')
    ready()
    assert ev('data.st.k===331')
    click('later')
    ready()
    click('guide')
    assert ev("document.getElementById('help').open")
    tab.locator('#help button').click()
    assert not errors,errors
    tab.close()
    assert not errors,errors
    print(json.dumps(dict(width=w,height=h,frames=report)),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require assertions')
    path = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv)>2 else None
    if out:
        out.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as engine:
        chrome = engine.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),
                 args=['--disable-dev-shm-usage','--disable-gpu','--renderer-process-limit=1'])
        for w,h in [(1340,890),(390,844),(320,680)]:
            exercise(chrome,path,w,h,out)
        chrome.close()
    print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
