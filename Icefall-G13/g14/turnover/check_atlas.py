"""Offline browser checks. No server, external assets or network."""
import os,sys,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright


def verify(path,out=None):
    url = path.resolve().as_uri()
    failures = []
    stats = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),
                                    args=['--disable-dev-shm-usage','--disable-gpu'])
        for w,h in [(1360,920),(390,844),(320,680)]:
            tab = browser.new_page(viewport=dict(width=w,height=h),offline=True,
                                   is_mobile=w<800,has_touch=w<800)
            tab.set_default_timeout(100000)
            tab.on('pageerror',lambda e:failures.append(str(e)))
            tab.on('request',lambda r:None if r.url==url else failures.append(r.url[:100]))
            tab.goto(url)
            def ready():
                tab.wait_for_function('["1","error"].includes(document.body.dataset.ready)')
                assert tab.get_attribute('body','data-ready')=='1' and not failures,failures
                assert tab.inner_text('#note')==''
                assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
            def shot(key):
                if out:
                    tab.screenshot(path=str(out/f'{key}{w}.png'),full_page=True)
            ready()
            assert tab.inner_text('#number')=='#21372'
            assert '998.76' in tab.inner_text('#read')
            assert '7.58' in tab.inner_text('#read')
            shot('start')
            tab.locator('#feature').click()
            tab.locator('#warn').check()
            tab.locator('#tilt').check()
            tab.locator('#net').check()
            shot('detail')
            tab.locator('#handle').press('ArrowLeft')
            assert abs(tab.evaluate('split')-.56)<1.e-6
            tab.locator('#reset').click()
            tab.locator('#swap').click()
            assert tab.locator('#b').input_value()=='5'
            tab.locator('#river').click()
            assert tab.evaluate('data.flag[focus]&(1<<5)')
            tab.locator('#tilt').uncheck()
            tab.locator('#warn').uncheck()
            tab.locator('#net').uncheck()
            tab.locator('#reset').click()
            tab.locator('#scene').click(position=dict(x=round(w*.25),y=210))
            assert tab.evaluate('focus>=0&&focus<data.n')
            tab.locator('#in').click()
            assert tab.evaluate('zoom')>1.
            tab.locator('#out').click()
            tab.locator('#sequence button').first.click()
            assert tab.locator('#b').input_value()=='0'
            for seed in ('281115','321492'):
                tab.select_option('#seed',seed)
                ready()
                for k in ([73,150,237,288,320,332] if w>800 else [332,320]):
                    tab.select_option('#date',str(k))
                    ready()
                    sample = tab.evaluate('''[data.n, data.tri.length/3, data.st.ice,
                        data.st.sea, data.st.details.map(x=>x.pct), focus]''')
                    assert sample[0]==(37881 if seed=='281115' else 37914)
                    assert sample[2]==((198 if seed=='281115' else 162) if k==332 else 0)
                    stats.append([w,seed,k,*sample])
            tab.close()
            print(w,h,'OK',flush=True)
        browser.close()
    assert not failures,failures
    print(json.dumps(dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          samples=stats,unexpected=failures),allow_nan=False))


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
