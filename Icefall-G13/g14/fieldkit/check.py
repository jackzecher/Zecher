"""Verify the extracted kit, every local link and offline launcher layout."""
import hashlib,json,os,sys
from pathlib import Path
from urllib.parse import unquote,urlsplit
from playwright.sync_api import sync_playwright

def check(folder,dest):
    folder=folder.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    checks={}
    for line in (folder/'SHA256SUMS.txt').read_text().splitlines():
        digest,name=line.split('  ')
        assert name==Path(name).name and name not in checks
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest
        checks[name]=digest
    assert len(checks)==19
    result={'checksums':checks,'layouts':[]}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'))
        result['browser']=browser.version
        for width,height in ((1380,970),(768,950),(390,844),(320,680)):
            p=browser.new_page(offline=True,viewport={'width':width,'height':height},
                               is_mobile=width<700,has_touch=width<700)
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto((folder/'index.html').as_uri())
            p.locator('summary').click()
            p.wait_for_function("document.querySelectorAll('figure img').length===3 && [...document.querySelectorAll('figure img')].every(i=>i.complete&&i.naturalWidth>0)")
            assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            if width in (1380,390):p.screenshot(path=dest/f'{width}-figures.jpg',quality=92,full_page=True)
            p.locator('summary').click()
            p.wait_for_function('Array.from(document.querySelectorAll("video")).every(v=>v.readyState>=1||v.error)')
            state=p.evaluate("""() => ({
             video:Array.from(document.querySelectorAll('video'),v=>[v.videoWidth,v.videoHeight,v.duration,v.error?.message||null]),
             links:Array.from(document.links,a=>a.href),
             scroll:document.documentElement.scrollWidth,
             size:window.innerWidth})""")
            assert state['size']==width and state['scroll']<=width and not errors
            urls={unquote(urlsplit(link).path) for link in state.pop('links') if link.startswith('file:')}
            expect=set(checks)-{'index.html'}|{'SHA256SUMS.txt'}
            assert len(urls)==19 and urls=={str(folder/n) for n in expect}
            state['links']=len(urls)
            assert len(state['video'])==2
            p.screenshot(path=dest/f'{width}.jpg',quality=90,full_page=True)
            print(state,flush=True)
            assert all(w>0 and h>0 and t>0 and not error for w,h,t,error in state['video'])
            result['layouts'].append(state)
            p.close()
        browser.close()
    (dest/'check.json').write_text(json.dumps(result,indent=1)+'\n')

if __name__=='__main__':check(*map(Path,sys.argv[1:]))
