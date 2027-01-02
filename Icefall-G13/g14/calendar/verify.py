"""Check every day's code at independent stations, the selected date and map, offline."""
import numpy as np
import os,hashlib,json,time,base64
from playwright.sync_api import sync_playwright
from pathlib import Path
from argparse import ArgumentParser
def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify(data,seed,out,hist):
    out.mkdir(exist_ok=True,parents=True)
    filename=data/f'Icefall-River-Years-{seed}.html'
    report=dict(seed=seed,html_sha256=digest(filename),runs=[])
    m=json.loads((data/str(seed)/'measurements.json').read_text())
    runs=hist/str(seed)
    ledger=np.concatenate([np.load(runs/f'year-{j}.npz')['sea'] for j in (2,3,4)])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        for w,H in [(1440,950),(390,844),(320,680)]:
            tab=browser.new_page(viewport={'width':w,'height':H},offline=True,is_mobile=w<800,has_touch=w<800)
            errors=[];requests=[]
            tab.on('pageerror',lambda err:errors.append(str(err)))
            tab.on('console',lambda e:errors.append(e.text) if e.type=='error' else None)
            tab.on('request',lambda req:requests.append(req.url[:60]) if req.url.startswith('http') else None)
            tab.set_default_timeout(90000)
            start=time.monotonic()
            tab.goto(filename.resolve().as_uri())
            tab.wait_for_function('()=>ready||document.querySelector("#loading").textContent.includes("Unable")')
            print(seed,w,'launch',round(time.monotonic()-start,2),errors,flush=True)
            assert not errors and tab.evaluate('ready')
            np.testing.assert_allclose(tab.evaluate("Array.from(A.ocean,x=>x/86400)"),ledger,rtol=1e-7,atol=1e-9)
            r=int(tab.evaluate('t'))
            shown=tab.locator('#ocean').inner_text().split()
            rate=float(shown[0].replace(',',''))
            if shown[1]=='L/s':rate*=.001
            assert abs(rate-ledger[r])<.0051
            tab.screenshot(path=out/f'{seed}-{w}.png',full_page=True)
            assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert tab.evaluate('n')==m['count']
            assert tab.evaluate('A.id[i]')==m['first']
            assert tab.evaluate('A.days[i]')==m['source_days']
            rows=tab.evaluate('''ids=>ids.map(k=>[A.id[k], A.peakdate[k], A.days[k],btoa(String.fromCharCode(...Array.from({length:1095},(_,d)=>rate(k,d))))])''',[p['index'] for p in m['samples']])
            for (node,peak,n8,encoded),p in zip(rows,m['samples'],strict=True):
                assert (node,peak,n8)==(p['native'],p['peak'],p['n8'])
                assert hashlib.sha256(base64.b64decode(encoded)).hexdigest()==p['series']
            tab.locator('#top').click()
            assert tab.evaluate('t===A.peakdate[i]')
            tab.locator('#low').click()
            assert tab.evaluate('seq[t]===Math.min(...seq)')
            tab.locator('#day').focus()
            tab.keyboard.press('Home');tab.locator('#next').click()
            assert tab.evaluate('t===1')
            tab.locator('#back').click()
            assert tab.evaluate('t===0')
            tab.locator('#play').click()
            tab.wait_for_function('()=>t>0')
            tab.locator('#play').click()
            assert tab.evaluate('timer===0')
            colors={}
            for id in ['usual','freq','today','relief']:
                tab.locator('#'+id).click()
                tab.wait_for_function('()=>!redraw')
                colors[id]=tab.evaluate('''()=>{
                    const a=g.getImageData(0,0,M.width,M.height).data;
                    let b=0;for(let j=0;j<a.length;j+=68)b=(b*37+a[j]+a[j+1])>>>0;return b
                }''')
            assert len(set(colors.values()))==4
            tab.locator('#locate').click()
            assert tab.evaluate('cx===A.x[i]&&cy===A.y[i]')
            tab.locator('#home').click()
            for k in m['samples'][-3:]:
                tab.locator('#node').fill(str(k['native']))
                tab.locator('#find button').click()
                assert tab.evaluate('A.id[i]')==k['native']
            tab.locator('#node').fill('9999999')
            tab.locator('#find button').click()
            assert 'no archived' in tab.locator('#msg').text_content()
            tab.locator('#sites').select_option(str(tab.evaluate('meta.source')))
            if tab.locator('#down').is_enabled():
                k=tab.evaluate('A.rc[i]');tab.locator('#down').click();assert tab.evaluate('i')==k
            tab.locator('#home').click();tab.locator('#biggest').click()
            assert tab.evaluate('A.ocean[t]===Math.max(...A.ocean)')
            tab.locator('#about').click();tab.locator('#close').click()
            assert not errors and not requests
            report['runs'].append(dict(width=w,height=H,emulated_touch=w<800,
              checked_stations=len(rows),matched_daily_values=len(rows)*1095,canvas_checks=colors,
              errors=errors,external_requests=requests))
            tab.close()
        browser.close()
    (out/f'{seed}-browser.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('data',type=Path);p.add_argument('seed',type=int);p.add_argument('out',type=Path)
    p.add_argument('hist',type=Path)
    verify(**vars(p.parse_args()))
