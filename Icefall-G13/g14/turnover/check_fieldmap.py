"""Field map checks, real Chromium, no requests except the local file."""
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
    report,heap = [],[]
    for seed in (281115,321492):
        tab.select_option('#seed',str(seed))
        ready()
        for j,k in enumerate((320,326,331,332)):
            tab.select_option('#model','0')
            ready()
            click('reset')
            ev("k=>{const t=document.querySelector('#moment');t.value=k;t.dispatchEvent(new Event('input'))}",j)
            ready()
            assert ev('route.join()===data.st.path.join()')
            click('jump')
            v = ev('route[station]')
            assert ev('data.atlas.sites[0]')==v
            for model in (1,2,3,4):
                tab.select_option('#model',str(model))
                ready()
                assert ev('[route[station],data.st.seed,data.st.k,data.version]')==[v,seed,k,model]
                assert ev('document.querySelectorAll(".ledger").length===14')
                click('reset')
                assert ev('route.join()===data.st.path.join()')
                report.append(ev('[data.st.seed,data.st.k,data.version,data.st.bad,route.length]'))
                heap.append(ev('performance.memory?.usedJSHeapSize||0'))
                click('jump')
        tab.select_option('#layer','compare')
        click('swap')
        ready()
        assert ev('data.version===0')
        for region in (1,2):
            tab.select_option('#worst',str(region))
            click('jump')
            assert ev('route[station]===data.atlas.sites['+str(region)+']')
        photo('worst'+str(seed))
        click('swap')
        ready()
        assert ev('data.version===4')
        click('pin')
        first = ev('[data.st.hash,route[station],data.version,data.st.k]')
        tab.reload()
        ready()
        assert ev('[data.st.hash,route[station],data.version,data.st.k]')==first
        click('guide')
        assert tab.locator('#help').is_visible()
        tab.locator('#help button').click()
        click('tilt')
        click('lighting')
        click('reset')
        photo('outlet'+str(seed))
    assert not errors,errors
    tab.close()
    assert not errors,errors
    print(json.dumps(dict(width=w,height=h,frames=report,sampled_heap=heap)),flush=True)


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
