from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,os,shutil
html,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),args=['--disable-dev-shm-usage','--disable-background-networking','--disable-gpu'])
    p=b.new_page(viewport={'width':1110,'height':972},offline=True)
    p.set_default_timeout(120000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(html.resolve().as_uri(),timeout=120000)
    print('errors',errors)
    assert not errors and p.locator('details').count()==184
    assert p.evaluate('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
    p.screenshot(path=str(out/'report.jpg'),quality=89)
    p.click('#seeds [data-s="321492"]')
    p.locator('#c1').click(position={'x':215,'y':216})
    print(p.locator('#sample').inner_text());assert 'G13' in p.locator('#sample').inner_text()
    p.select_option('#mode','2');p.click('#light')
    if p.locator('#wetmap').count():
        for seed,count,n in [('321492',31,28),('281115',49,20)]:
            p.click('#caseSeeds [data-s="'+seed+'"]')
            assert p.locator('#position').inner_text()=='1 / '+str(count)
            assert p.locator('#fall option').count()==n
            p.click('#prev');assert p.locator('#position').inner_text().startswith(str(count))
            p.click('#next')
            for mode in ['no','yes','some','all']:
                p.select_option('#which',mode)
                assert p.locator('#routeTitle').inner_text()
            p.select_option('#fall',index=1);p.click('#locateFall')
            assert 'G13' in p.locator('#sample').inner_text()
            p.click('#locate')
            assert p.evaluate('pos.every(k=>k>=0&&k<384)')
        p.locator('#cases').screenshot(path=str(out/'case.jpg'),quality=90)
        p.evaluate('scrollTo(0,0)')
    p.click('[data-page=items]');p.fill('#filter','Large waterfalls')
    p.wait_for_selector('details')
    assert 'Large waterfalls' in p.locator('#ledger').inner_text()
    p.locator('details summary').first.click()
    print(p.locator('#ledger').inner_text()[:305])
    p.click('#reset')
    assert p.locator('details').count()==184
    p.select_option('#status',index=1)
    assert p.locator('details').count()>0
    p.click('#reset')
    p.set_viewport_size({'width':390,'height':844})
    for section in ('items','maps','report'):
        p.click('[data-page='+section+']')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),section
        if section=='items':p.locator('details summary').first.click()
        p.screenshot(path=str(out/f'{section}-phone.jpg'),quality=89)
    assert not errors
    print('PASS',html,'desktop, mobile width, island switch, layer, coordinate, search, filter, detail, all tabs, offline')
    b.close()
