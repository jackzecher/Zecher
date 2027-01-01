from pathlib import Path
import os,sys,shutil,json
from playwright.sync_api import sync_playwright
out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome'),args=['--disable-dev-shm-usage','--disable-background-networking'])
    p=b.new_page(viewport={'width':1370,'height':920},offline=True)
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:print(m.type,m.text[:300]) if m.type=='error' else None)
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    p.wait_for_function('()=>document.querySelector("#error").hidden')
    for seed in p.locator('#islands button').all_text_contents():
        p.get_by_role('button',name=seed).click()
        p.wait_for_function('seed=>document.querySelector("#error").hidden&&String(m.seed)===seed',arg=seed)
        p.select_option('#mode',index=0)
        state=p.evaluate('()=>[m.seed,Math.max(...Array.from({length:n},(_,i)=>Math.max(...z.subarray(n*i,n*(i+1)))))/4,m.peak,m.count,path.length,at,Q(path[at]),m.area]')
        print(state,flush=True);assert 0<state[1]<=state[2]+1 and state[4]>0 and state[6]>0
        p.screenshot(path=str(out/(seed+'-river.jpg')),quality=95)
        p.locator('#trace').hover(position={'x':54,'y':30})
        p.click('#locate')
        assert p.evaluate('mag')>1
        p.click('#reset')
        p.click('#sun');p.select_option('#mode',index=1)
        p.screenshot(path=str(out/(seed+'-bare.jpg')),quality=92)
        p.select_option('#mode',index=2);p.click('#streams');p.click('#streams')
        p.mouse.click(500,433);p.click('#mouth')
        for i in range(3):p.click('#sun')
    p.set_viewport_size({'width':390,'height':840});p.select_option('#mode',index=0)
    p.wait_for_timeout(200)
    p.screenshot(path=str(out/'mobile.jpg'),quality=90,full_page=True)
    assert not errors,errors
    print('PASS offline seeds, terrain, light, profiles, zoom, rivers, mobile')
    b.close()
