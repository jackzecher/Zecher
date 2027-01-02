"""Verify offline decoding and all outlets against unrounded measurements."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse,os,hashlib,json,time

def test(folder,maps,seeds):
    app=(folder/'Icefall-River-Mouths.html').resolve()
    report=dict(sha256=hashlib.sha256(app.read_bytes()).hexdigest(),bytes=app.stat().st_size,runs=[])
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        for label,w,h,touch in [('small',390,844,True),('desktop',1440,940,False)]:
            p=br.new_page(viewport=dict(width=w,height=h),has_touch=touch,is_mobile=touch,offline=True)
            p.set_default_timeout(100000)
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            urls=[]
            p.on('request',lambda req: urls.append(req.url[:50]) if req.url.startswith('http') else None)
            begin=time.monotonic()
            p.goto(app.as_uri(),wait_until='domcontentloaded')
            p.wait_for_function('()=>ready')
            wait=time.monotonic()-begin
            print(label,round(wait,3),flush=True)
            for seed in seeds:
                expected=json.loads((maps/f'{seed}-mouths.json').read_text())
                rows=next(d for d in expected['measurements'] if d['dx_m']==20)['outlets']
                p.locator('#islands button',has_text=str(seed)).click()
                p.wait_for_function('s=>ready&&data.seed===s',arg=seed)
                assert p.locator('#mouth option').count()==len(rows)
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                checked=p.evaluate('''()=>{
                  let q=[];
                  for(let i=0;i<sites.length;i++){
                    const m=document.querySelector('#mouth');
                    m.value=String(i);m.dispatchEvent(new Event('change'));
                    const s=sites[index];
                    q.push([index,s.node,s.q_m3s,s.edge.attached_m2,s.exclusive_m2,
                       document.querySelector('#node').textContent,...[cx,cy]]);
                  }
                  return q;
                }''')
                for i,(pnt,r) in enumerate(zip(checked,rows)):
                    assert pnt==[i,r['node'],r['q_m3s'],r['edge']['attached_m2'],r['exclusive_m2'],
                                 'Node '+str(r['node']),r['east_m'],r['north_m']]
                assert len(checked)==len(rows)
                p.locator('#next').click()
                assert p.evaluate('index===0')
                p.locator('#prev').click()
                assert p.evaluate('index===sites.length-1')
                largest=max(range(len(rows)),key=lambda i:rows[i]['edge']['attached_m2'])
                p.select_option('#mouth',value=str(largest))
                colors={}
                for key in ('then','now','divert','trace','split'):
                    p.locator('[data-key='+key+']').click()
                    assert p.evaluate('()=>layer')==key
                    colors[key]=p.evaluate('''()=>{
                     const r=map.getContext('2d').getImageData(0,0,map.width,map.height).data;
                     let n=0;
                     for(let k=0;k<r.length;k+=116)n=(n*31+r[k])>>>0;
                     return n;
                    }''')
                    if key in ('trace','split'):
                        p.evaluate('window.scrollTo(0,0)')
                        p.screenshot(path=folder/f'{label}-{seed}-{key}.png',full_page=True)
                assert len(set(colors.values()))==5
                p.locator('#split').focus()
                p.keyboard.press('Home')
                assert p.locator('#split').input_value()=='0'
                p.locator('#split').press('End')
                assert p.locator('#split').input_value()=='100'
                p.locator('#split').evaluate("e=>{e.value=48;e.dispatchEvent(new Event('input'))}")
                p.locator('#overview').click()
                assert p.evaluate('span===25600&&cx===0&&cy===0')
                p.locator('#plus').click()
                assert p.evaluate('span<25600')
                p.locator('#minus').click()
                p.locator('#center').click()
                assert p.evaluate('cx===sites[index].east_m&&span===2050')
                assert not (urls or errors),(urls,errors)
                report['runs'].append(dict(viewport=[w,h],emulated_touch=touch,seed=seed,stations=len(rows),
                    sampled_RGB_checksums=colors,external_requests=urls,page_errors=errors))
                print(seed,len(rows),'ok',flush=True)
            p.close()
        br.close()
    print('verified')
    (folder/'browser.json').write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('maps',type=Path)
    p.add_argument('--seeds',nargs='+',type=int,default=[281115,321492])
    test(**vars(p.parse_args()))
