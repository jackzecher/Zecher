"""Check an offline app in a real browser, without a web server."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys,shutil,json
fn=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
issues=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get("ICE_CHROMIUM") or shutil.which('chromium') or shutil.which('google-chrome'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-background-networking'])
 p=b.new_page(viewport={'width':820,'height':600},offline=True)
 p.set_default_timeout(180000)
 p.add_init_script("const orig=window.requestAnimationFrame.bind(window); window.requestAnimationFrame=fn=>fn.name==='frame'?0:orig(fn);")
 p.on('pageerror' ,lambda e:issues.append(str(e)))
 p.on('console',lambda m:print(m.type,m.text[:400],flush=True) if m.type in ('error','warning') else None)
 try:
  p.goto(fn.as_uri(),timeout=90000)
  p.wait_for_function('()=>window.ISL && ISL.ready && ISL.D',timeout=180000)
  ids=p.locator('#isl option').evaluate_all('l=>l.map(o=>o.value)')
  for seed in ids:
   if seed!=p.evaluate('String(ISL.D.id)'):
    p.select_option('#isl',seed);p.wait_for_function('seed=>ISL.ready && seed===String(ISL.D.id)',arg=seed,timeout=90000)
   print(seed,p.evaluate('Object.keys(ISL.D)'),flush=True)
   for layer in ((9,14,11,12,13,10,8,15) if not os.environ.get('FOCUS') else (9,14)):
    if p.locator('#layer option[value="'+str(layer)+'"]').count()==0:continue
    p.set_viewport_size(dict(width=820,height=600) if layer in (9,14,15) else dict(width=390,height=310))
    p.select_option('#layer',str(layer))
    # Measure identical cameras and small diagnostic layers. Large views keep their UI.
    p.evaluate('n=>{if(n===9||n===14||n===15){ISL.cam.pitch=68;ISL.cam.yaw=0}}',layer)
    status=p.evaluate("""()=>{ISL.render(innerWidth,innerHeight);const gl=document.getElementById('gl').getContext('webgl2');return [gl.getError(),gl.isContextLost(),ISL.st.layer,ISL.st.hist]}""")
    print(seed,layer,status,flush=True)
    assert status[:2]==[0,False]
    p.screenshot(path=str(out/f"{seed}-{layer}.jpg"),quality=92,timeout=180000)
   # Test a noncentral bookmark via the inspector.
   bookmark=p.evaluate('''()=>{const c=ISL.D.h.places[0].p[0].c;ISL.card(c.x+4,c.y+5);document.querySelector('#c4').click();
      const s=document.querySelector('#places optgroup:last-child option:last-child');
      const v=JSON.parse(s.value);document.querySelector('#cx').click();
      return [s.textContent,Math.abs(v.x-c.x-4)+Math.abs(v.y-c.y-5),s.parentElement.label]}''')
   print('bookmark',bookmark,flush=True)
   assert bookmark[1]==0 and bookmark[2]=='Saved on this device'
   h=p.evaluate('ISL.D.h.hist.t.length')
   for i in [0,h//2,h]:
    p.evaluate('i=>{document.querySelector("#time").value=i;ISL.setTime(i)}',i)
    assert p.evaluate('ISL.st.hist')==(i if i<h else -1)
   p.set_viewport_size({'width':400,'height':790})
   p.select_option('#layer','9');p.evaluate('ISL.render(innerWidth,innerHeight)')
   p.screenshot(path=str(out/f"{seed}-mobile.jpg"),quality=92)
   p.set_viewport_size({'width':820,'height':600})
   if not os.environ.get('QUICK'):
    for label,layer,group,site,dist,angle in [
       ('summit',9,0,0,1800,31),('river',9,1,3,205,46),('near',15,1,3,56,32),
       ('valley',15,1,2,620,34),('random',9,2,0,175,29)]:
     p.select_option('#layer',str(layer))
     status=p.evaluate('''([g,j,d,pitch])=>{const c=ISL.D.h.places[g].p[j].c;
       Object.assign(ISL.cam,c,{d,pitch});ISL.settle();ISL.render(innerWidth,innerHeight);
       const gl=document.querySelector('#gl').getContext('webgl2');
       return [gl.getError(),gl.isContextLost(),ISL.cam,ISL.st.bare]}''',[group,site,dist,angle])
     print(seed,label,status,flush=True)
     assert status[:2]==[0,False] and status[-1]==int(layer!=15)
     p.screenshot(path=str(out/f'{seed}-{label}.jpg'),quality=95)

  assert not issues
 finally:
  print('Page errors',issues);b.close()
