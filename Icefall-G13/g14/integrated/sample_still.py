"""Capture one complete card from a previously tested survey, without resampling the data."""
from pathlib import Path
import argparse,os,json,hashlib
from playwright.sync_api import sync_playwright
from audit import digest,write
from observe_draw import ROSTER

def run(book,report,seed,out):
    index=ROSTER.index(seed)
    evidence=json.loads(report.read_text())
    assert evidence['book']==digest(book)
    assert all(not x['errors'] and not x['requests'] for x in evidence['tests'])
    out.mkdir(exist_ok=False)
    with sync_playwright() as client:
        browser=client.chromium.launch(executable_path=os.environ['ATLAS_BROWSER'],headless=True,
                                args=['--no-sandbox','--disable-dev-shm-usage'])
        errors=[];requests=[]
        page=browser.new_page(viewport=dict(width=640,height=940),device_scale_factor=2)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.goto(book.resolve().as_uri())
        page.wait_for_function('document.body.dataset.ready==="yes"')
        item=page.locator('article').nth(index)
        assert str(seed) in item.inner_text()
        assert page.evaluate('i=>data.maps[i].z.length',index)==384**2
        assert page.locator('[data-view="relief"]').get_attribute('aria-pressed')=='true'
        assert item.locator('canvas').count()==1
        ident=page.evaluate('i=>data.maps[i].identity',index)
        src=Path(__file__).resolve().parent/'p1'/f'{seed}.json'
        assert ident==json.loads(src.read_text())['raw']
        output=out/'field.png'
        picture=item.screenshot(path=str(output))
        assert hashlib.sha256(picture).hexdigest()==digest(output)
        assert not errors and not requests
        write(out/'record.json',dict(book=evidence['book'],seed=seed,terrain=ident,packet=digest(src),
                    frame=digest(output),errors=errors,requests=requests,script=digest(Path(__file__))))
        browser.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('book',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('seed',type=int,choices=ROSTER)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
