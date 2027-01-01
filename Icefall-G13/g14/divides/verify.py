"""Check both drainage paths against native graph controls in an offline browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import hashlib,os,sys,json

def run(folder,seed):
    name=f'Icefall-Divides-{seed}.html'
    html=folder/name
    controls=json.loads((folder/f'{seed}-controls.json').read_text())
    results=dict(sha256=hashlib.sha256(html.read_bytes()).hexdigest(),seed=seed,file=name,checks=[])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        results['browser']=browser.version
        for w,h in ((1380,915),(390,844),(320,720)):
            errors=[]
            tab=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,offline=True)
            tab.set_default_timeout(180000)
            tab.on('pageerror',lambda error: errors.append(str(error)))
            tab.goto(html.resolve().as_uri(),wait_until='domcontentloaded')
            tab.wait_for_selector('html[data-ready]')
            assert tab.evaluate('document.body.scrollWidth')<=w
            tab.screenshot(path=folder/f'{seed}-{w}.jpg',quality=88,full_page=True)
            audit=tab.evaluate("""controls=>{
               let peakDepth=0,peakLength=0,peakEnd=0;
               for(const r of controls){
                 let j=id.indexOf(r.id);
                 if(j<0)throw Error('missing control');
                 let t=[pathOf(j,0),pathOf(j,1)];
                 peakEnd=Math.max(peakEnd,Math.abs(separation(t)-r.outlet_m));
                 t.forEach((a,v)=>{
                   const [end,count,length,z,d]=r.branches[v];
                   if(id[a.end]!==end||a.list.length!==count+1)throw Error('wrong path');
                   peakDepth=Math.max(peakDepth,Math.abs(a.a.z[j]/1000-z),Math.abs(a.a.s[j]/1000-d));
                   peakLength=Math.max(peakLength,Math.abs(a.total-length));
                 })
               }
               return {peakDepth,peakLength,peakEnd,paths:2*controls.length,common:common.length,shifted:marked.length};
             }""",controls)
            assert audit['peakDepth']<.000501 and audit['peakEnd']<.0015 and audit['peakLength']<.1,audit
            tab.locator('#inspect').click()
            tab.locator('#right').click()
            assert tab.evaluate('cut===0 && K>initial')
            tab.locator('#mantle').click()
            assert tab.evaluate('L===1')
            tab.locator('#shift').check()
            tab.locator('#rivers').uncheck()
            tab.locator('#left').click()
            tab.locator('#split').click()
            tab.locator('#drag').press('ArrowRight')
            assert abs(tab.evaluate('cut')-.55)<1.e-8
            tab.locator('#watch').select_option('0')
            tab.locator('#fit').click()
            tab.screenshot(path=folder/f'{seed}-{w}-fit.jpg',quality=88,full_page=True)
            tab.locator('#home').click()
            assert tab.evaluate('K===initial')
            tab.locator('#map').press('Enter')
            tab.locator('#watch').select_option('2')
            tab.locator('#inspect').click()
            tab.locator('#map').press('Enter')
            assert tab.evaluate('id[site]===watch[2]')
            tab.locator('#relief').click()
            tab.locator('#watch').select_option('4')
            assert tab.evaluate('L===0 && id[site]===watch[4]')
            assert tab.evaluate('document.body.scrollWidth')<=w
            tab.close()
            assert not errors,errors
            results['checks'].append(dict(width=w,height=h,controls=audit))
            print(seed,w,audit,flush=True)
        browser.close()
    (folder/f'{seed}-browser.json').write_text(json.dumps(results,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]))
