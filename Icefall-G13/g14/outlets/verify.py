"""Offline browser verification including every published day and all fixed outlets."""
import csv,json,os,hashlib,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
def verify(folder):
    path=folder/'Icefall-Outlets.html'
    report=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),viewports=[])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        report['browser']=browser.version
        for w,h in [(1440,1000),(390,844),(820,1120),(320,680)]:
            errors=[]
            page=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<760,has_touch=w<760,offline=True)
            page.set_default_timeout(90000)
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto(path.resolve().as_uri())
            page.wait_for_selector('html[data-ready]')
            assert page.locator('#verdict').inner_text()=='Shortfall'
            page.screenshot(path=folder/f'view{w}.jpg',quality=88,full_page=True)
            assert page.evaluate('document.body.scrollWidth')<=w
            if w==1440:
                counts=page.evaluate("""()=>{
                  let n=0,d=0,k=0,r=0,groups=0,worst=0;
                  for(let a of Object.values(data))for(let p of a.sites){
                    ++n;
                    if(p.next!=='sea'&&!a.sites.find(m=>m.id===Number(p.next)))throw Error('no next');
                    if(p.rim.filter(e=>e.includes(p.s)).length<2)throw Error('saddle');
                    const z=new Float64Array(bytes(p.series).buffer),F=bytes(p.flags);
                    if(z.length!==2190||F.length!==365||!z.every(v=>isFinite(v)&&v>=0))throw Error('payload');
                    let f=0,o=0;
                    for(let i=0;i<365;++i){
                      ++d;let h=z[6*i],q=z[6*i+1],c=z[6*i+2];
                      if(p.groups===1){
                        ++groups;
                        if(F[i]!==Number(q>c*(1+1e-9)+1e-12))throw Error('threshold');
                        if(i>=30&&q>=.03){f+=F[i];o++}
                        worst=Math.max(worst,Math.abs(q-1.6*p.width*h**1.5));
                      }
                    }
                    if(p.fail!==f||p.days!==o)throw Error('bad count');
                    k+=f;r+=o;
                  }
                  return {n,d,k,r,groups,worst};
                }""")
                assert [counts[k] for k in ('n','d','k','r','groups')]==[753,753*365,33554,39299,534*365] and counts['worst']<1.e-9
                report['audit']=counts
            hits=0
            for seed in (321492,281115):
                page.locator(f'[data-seed="{seed}"]').click()
                page.wait_for_function(f'seed==="{seed}"')
                rows=Path(__file__).resolve().parents[1]/'lakes'/'energy'/f'{seed}-fixed.csv'
                with rows.open() as stream:
                    for row in csv.DictReader(stream):
                        if row['model']!='original':continue
                        page.locator('#basin').select_option(row['basin'])
                        page.locator('[data-date="'+row['day']+'"]').click()
                        values=page.evaluate('[val(1),val(0),val(2),val(3)]')
                        assert values==[float(row[k]) for k in ('rate','h','ideal','min_head')]
                        hits+=1
                page.locator('[data-mode="3"]').click()
                assert page.evaluate('mode===3')
                page.locator('[data-mode="4"]').click()
                assert page.evaluate('mode===4')
                for kind in ('p.groups===0','p.groups>1','p.faces.length>200','p.next!=="sea"'):
                    site=page.evaluate('sites.find(p=>'+kind+')?.id')
                    if site is None:continue
                    page.locator('#basin').select_option(str(site))
                    if 'groups' in kind:assert page.locator('#verdict').inner_text()=='Trial only'
                    if 'sea' in kind:
                        nxt=page.evaluate('b.next')
                        page.locator('#down').click()
                        assert page.evaluate('b.id')==int(nxt)
                page.locator('#next').click()
                page.locator('#prev').click()
                page.locator('#mesh').click()
                assert page.evaluate('document.body.scrollWidth')<=w
            page.locator('#day').press('End')
            assert page.evaluate('day')==364
            page.locator('#play').click()
            page.wait_for_function('day!==364')
            page.locator('#play').click()
            assert not errors and hits==6,errors
            page.close()
            report['viewports'].append(dict(width=w,height=h,fixtures=hits,errors=errors))
            print(w,'ok',flush=True)
        browser.close()
    (folder/'offline.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':verify(Path(sys.argv[1]))
