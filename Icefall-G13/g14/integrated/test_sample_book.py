"""Check both layouts and every view of the archived survey."""
import argparse,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from audit import digest,write

def test(src,out,control,partial=None):
    out.mkdir(exist_ok=False,parents=True)
    n=2 if control else 6
    assert partial is None or (not control and 1<=partial<6)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['ATLAS_BROWSER'],headless=True,
                args=['--no-sandbox','--disable-dev-shm-usage'])
        reports=[]
        for name,w,h in [('desktop',1440,1200),('phone',390,850)]:
            page=browser.new_page(viewport=dict(width=w,height=h))
            errors=[];network=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:network.append(r.url) if r.url.startswith(('http:','https:')) else None)
            page.goto(src.resolve().as_uri())
            page.wait_for_function('document.body.dataset.ready==="yes" || document.querySelector("#error").textContent.length>0')
            assert not page.locator('#error').inner_text(),page.locator('#error').inner_text()
            assert page.locator('article').count()==n
            if partial is None:
                assert page.locator('canvas').count()==n
            else:
                assert page.locator('canvas').count()==partial
                assert page.get_by_text('No complete map',exact=True).count()==6-partial
                assert page.evaluate('data.maps.filter(a=>a.z && a.z.length===384*384 && a.t.length===384*384).length')==partial
            assert page.locator('#rates').is_visible()!=control
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            for view in ['relief','mix','grass','peaks']:
                selector=page.locator('[data-view="'+view+'"]')
                selector.click()
                assert selector.get_attribute('aria-pressed')=='true'
                assert page.locator('#legend').inner_text()
                page.screenshot(path=str(out/(name+view+'.png')),full_page=True)
            page.locator('[data-view="relief"]').click()
            first=page.locator('canvas').first
            before=first.evaluate("c=>c.toDataURL()")
            page.locator('#light').click()
            assert before!=first.evaluate("c=>c.toDataURL()")
            page.locator('#light').click()
            assert before==first.evaluate("c=>c.toDataURL()")
            first.click()
            item=page.locator('article').first
            assert ' E, ' in item.inner_text()
            target=page.evaluate('data.maps[0].cell')
            first.press('ArrowRight')
            assert page.evaluate('data.maps[0].cell')==target+1
            first.press('Escape')
            assert before==first.evaluate("c=>c.toDataURL()")
            if not control:
                for mode in ['setting','given_setting','whole']:
                    page.locator('#which').select_option(mode)
                    assert page.locator('#rows tr').count()==10
                    assert 'undefined' not in page.locator('#rates').inner_text()
                    cells=page.evaluate("""()=>Array.from(document.querySelectorAll('#rows tr'),r=>{
                      const v=data.results.results[r.cells[0].textContent][document.querySelector('#which').value];
                      return r.cells[2].textContent===v.positive+' / '+v.observed &&
                             r.cells[3].textContent===String(v.unknown) &&
                             r.cells[6].textContent===bounded(v.marginal95) &&
                             r.cells[7].textContent===bounded(v.simultaneous95)})""")
                    assert len(cells)==10 and all(cells)
                page.locator('#byMap > summary').click()
                keys=['4','167','5','19','10','11','16','25','166','166+167']
                for key in keys:
                    page.locator('#fieldChoice').select_option(key)
                    assert page.locator('#inspect .field').count()==6
                    assert page.locator('#rule').inner_text()
                    for word in ['undefined','NaN','null']:
                        assert word not in page.locator('#inspect').inner_text()
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    labels=page.locator('#inspect small').all_inner_texts()
                    states=page.evaluate('k=>data.maps.map(a=>a.calls[k])',key)
                    for state,status in zip(states,labels,strict=True):
                        assert (status=='Observed')==(state==[2])
                        assert (status.startswith('Absent'))==(2 not in state)
                page.locator('#byMap').screenshot(path=str(out/(name+'inspect.png')))
                if page.evaluate('Boolean(data.background)'):
                    assert page.locator('#context').is_visible()
                    for metric in ('height','land','peak_density','gentle_patch','gentle_share'):
                        page.locator('#metric').select_option(metric)
                        assert page.locator('#chart .group b').count()==21
                        assert page.locator('#chart .track').count()==8
                        assert page.locator('#chart b.test').count()==page.evaluate('data.maps.filter(a=>a.contrast?.overlap).length')
                        assert page.locator('#chart b.outside').count()==page.evaluate('data.maps.filter(a=>a.contrast && !a.contrast.overlap).length')
                        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                        assert page.evaluate("""()=>[...document.querySelectorAll('#chart b')].every(x=>{
                            const r=x.getBoundingClientRect();return r.x>=0 && r.right<=innerWidth;
                        })""")
                        for bad in ('NaN','undefined','null'):
                            assert bad not in page.locator('#chart').inner_text()
                    page.locator('#context').screenshot(path=str(out/(name+'contrast.png')))
            assert not errors and not network
            reports.append(dict(mode=name,width=w,height=h,errors=errors,requests=network,
                                n=n,partial=partial,selected=target,first=hashlib.sha256(before.encode()).hexdigest()))
            page.close()
        browser.close()
        print(reports)
        write(out/'report.json',dict(book=digest(src),tests=reports))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('src','out'):p.add_argument(key,type=Path)
    p.add_argument('--control',action='store_true')
    p.add_argument('--partial',type=int,choices=range(1,6))
    test(**vars(p.parse_args()))
