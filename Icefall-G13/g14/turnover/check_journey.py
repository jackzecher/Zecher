"""Exercise all T11–T18 formation maps in an offline browser."""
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
        assert ev('document.querySelectorAll(".ledger").length===3')
    def photo(name):
        if snap:
            tab.screenshot(path=str(snap/f'{name}_{w}.png'),full_page=True)
    def click(label):
        tab.locator('#'+label).click()
        tab.wait_for_function('!pending && !!frame')
    ready()
    assert '18.33' in tab.inner_text('#length')
    assert ev('data.version===1 && data.st.k===336 && data.st.size===8')
    photo('opening')
    report = []
    for seed in (281115,321492):
        tab.select_option('#seed',str(seed))
        ready()
        for step,k in enumerate([320,326,331,332,333,334,336]):
            ev("k=>{const t=document.querySelector('#moment');t.value=k;t.dispatchEvent(new Event('input'))}",step)
            ready()
            click('reset')
            point = ev('route[station]')
            for model in [0,2,3,1]:
                tab.select_option('#model',str(model))
                ready()
                rec = ev('[data.st.seed,data.version,data.st.k,data.st.size,route[station],data.st.hash]')
                assert rec[:5]==[seed,model,k,8 if model<2 else 16,point],rec
                assert ev('data.st.k>=332 || (data.st.hash===data.other.hash && !data.fine.some(Boolean))')
                assert ev('data.st.k<332 || data.st.hash!==data.other.hash')
                assert ev('data.st.path.every((i,k,a)=> k===a.length-1||data.rec[i]===a[k+1])')
                assert ev('Math.abs(data.q[data.st.outlet]-data.st.flow)<1.e-5')
                report.append(rec)
            click('reset')
            assert ev('route.join()===data.st.path.join()')
        photo('island'+str(seed))
        click('other')
        click('swap')
        ready()
        assert ev('data.version===0')
        click('swap')
        ready()
        assert ev('data.version===1')
        click('other')
        for layer in ['compare','resolution']:
            tab.select_option('#layer',layer)
            tab.select_option('#worst','2')
            click('jump')
            assert ev('Math.abs(data.offsets[route[station]])===Math.max(...data.st.path.map(i=>Math.abs(data.offsets[i])))')
            photo(layer+str(seed))
        click('pin')
        first = ev('[data.st.hash,route[station],data.version,data.st.size]')
        tab.reload()
        ready()
        assert ev('[data.st.hash,route[station],data.version,data.st.size]')==first
        click('guide')
        assert tab.locator('#help').is_visible()
        tab.locator('#help button').click()
        click('tilt')
        click('lighting')
        click('reset')
    assert not errors and len(report)==56,errors
    tab.close()
    assert not errors,errors
    print(json.dumps(dict(width=w,height=h,frames=len(report))),flush=True)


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
