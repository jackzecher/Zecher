"""Offline browser checks including exact navigation, source anchors and full data coverage."""
from pathlib import Path
import sys,json,os,hashlib
from playwright.sync_api import sync_playwright

def run(folder):
    path=folder/'Icefall-Review.html'
    url=path.resolve().as_uri()
    book=Path(__file__).resolve().parents[1]/'coverage'
    tables=[json.loads((book/name).read_bytes()) for name in ('inventory.json','gates.json')]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        result=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),browser=b.version,runs=[])
        for w,h in ((1380,905),(820,1100),(390,844),(320,650)):
            tab=b.new_page(viewport={'width':w,'height':h},offline=True,is_mobile=w<800,has_touch=w<800)
            tab.set_default_timeout(30000)
            errors=[]
            tab.on('pageerror',lambda e:errors.append(str(e)))
            tab.on('request',lambda r:None if r.url.split('#')[0]==url else errors.append(r.url[:80]))
            tab.goto(url+'#48')
            assert tab.locator('#list button[aria-current=true]').get_attribute('data-row')=='48',errors
            tab.screenshot(path=folder/f'{w}-open.jpg',quality=89,full_page=True)
            assert tab.evaluate('()=>[...document.images].every(x=>x.complete&&x.naturalWidth===640)')
            tab.click('#compare');tab.click('#other')
            assert tab.locator('#dtitle').inner_text()=='Island 321492'
            tab.screenshot(path=folder/f'{w}-dialog.jpg',quality=89)
            tab.click('#close');tab.click('#seed')
            assert tab.locator('#seed').inner_text().startswith('281115')
            tab.fill('#search','unfindable989')
            assert tab.locator('#list button').count()==0
            tab.click('#reset')
            tab.select_option('#family',label='Waterfalls')
            assert tab.locator('#list button').count()==16
            tab.click('#reset')
            tab.select_option('#kind','none')
            assert tab.locator('#list button').count()==96
            tab.click('#reset')
            tab.fill('#search','#48')
            assert tab.locator('#list button').count()==1
            tab.click('#list button')
            assert tab.locator('#detail').inner_text().find('193556')!=-1
            tab.click('#gates')
            tab.fill('#search','#time')
            assert tab.locator('#list button').count()==1
            tab.click('#list button')
            tab.screenshot(path=folder/f'{w}-time.jpg',quality=88)
            tab.click('#reset')
            tab.locator('#detail').focus()
            tab.keyboard.press('ArrowRight')
            assert tab.locator('#list button[aria-current=true]').get_attribute('data-row')=='BRIEF'
            tab.keyboard.press('/')
            assert tab.evaluate("document.activeElement.id")=='search'
            checked=0
            links=0
            for idx,src in enumerate(tables):
                tab.click('#'+['inventory','gates'][idx])
                assert tab.locator('#list button').count()==len(src)
                ids=tab.evaluate("""() => {
                    const answer=[];
                    for(let i=0; i<current.length; i++){
                     const id=current[i].id;
                     choose(id,false);
                     const a=[...document.querySelectorAll('.chips a')];
                     if(!a.length || a.some(x=>!x.href.startsWith(root)) || document.body.scrollWidth>innerWidth+1 || $('detail').scrollWidth>$('detail').clientWidth+1)throw Error('overflow or links '+id);
                     if($('detail').innerText.includes('undefined') || $('detail').innerText.includes('null')) throw Error('missing data '+id);
                     answer.push([id,$('detail').querySelector('h2').innerText,a.length]);
                    }
                    return answer
                }""")
                assert [r[:2] for r in ids]==[[t['id'],t['name']] for t in src]
                checked+=len(ids);links+=sum(x[-1] for x in ids)
            if errors:raise AssertionError(errors)
            result['runs'].append(dict(width=w,height=h,entries_checked=checked,anchor_instances=links,errors=errors))
            print(result['runs'][-1],flush=True)
            tab.close()
        b.close()
    (folder/'verification.json').write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':run(Path(sys.argv[1]))
