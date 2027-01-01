"""Compare two fixed legacy cameras and exercise the native-menu upstream route offline."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,os,shutil,json
html,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
issues=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get("ICE_CHROMIUM") or shutil.which("chromium"),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-background-networking'])
 p=b.new_page(viewport=dict(width=820,height=600),offline=True)
 p.set_default_timeout(600000)
 p.on("pageerror",lambda e:(print("error",str(e),flush=True),issues.append(str(e))))
 p.on("console",lambda e:print(e.type,e.text[:900],flush=True) if e.type=="error" else None)
 p.add_init_script('const raf=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=fn=>fn.name==="frame"?(window.stepFrame=fn,0):raf(fn)')
 try:
  p.goto(html.resolve().as_uri())
  p.wait_for_function('()=>window.ISL&&ISL.ready&&ISL.D')
  for seed in ['281115','321492']:
   if seed!=p.evaluate("String(ISL.D.id)"):
    p.select_option('#isl',seed)
    p.wait_for_function("s=>ISL.ready && s===String(ISL.D.id)",arg=seed)
   print(seed,p.evaluate("ISL.D.h.places[1].p.map(x=>x.n)"),flush=True)
   views=[('river',9,205,46),('near',15,56,32)] if seed=='281115' else []
   for label,layer,d,pitch in views+[('through',15,560,39)]:
    p.select_option('#layer',str(layer))
    data=p.evaluate('''([legacy,d,pitch])=>{
      const c=legacy?{x:11748.333984375,y:5417.03515625,yaw:0}:ISL.D.h.places[1].p[3].c;
      Object.assign(ISL.cam,c,{d,pitch});ISL.settle();ISL.render(innerWidth,innerHeight);
      const gl=document.querySelector('#gl').getContext('webgl2');
      return [gl.getError(),gl.isContextLost(),ISL.cam,ISL.st.bare];
     }''',[label!='through',d,pitch])
    print(seed,label,data,flush=True)
    assert data[:2]==[0,False] and data[-1]==int(layer!=15)
    p.screenshot(path=str(out/f'{seed}-{label}.jpg'),quality=95)
   p.set_viewport_size(dict(width=390,height=460))
   p.select_option('#layer','9')
   end=p.evaluate('''()=>{
      const g=document.querySelectorAll("#places optgroup")[1],o=g.querySelector("option:last-child");
      const sel=g.parentElement;sel.value=o.value;sel.dispatchEvent(new Event('change'));
      window.stepFrame(100);window.stepFrame(3500);
      const c=JSON.parse(o.value);ISL.render(innerWidth,innerHeight);
      return [o.textContent,Math.hypot(ISL.cam.x-c.x,ISL.cam.y-c.y),ISL.st.mark]
    }''')
   print(seed,'menu',end,flush=True)
   assert 'head' in end[0] and end[1]<1.e-6
   p.screenshot(path=str(out/f'{seed}-head.jpg'),quality=95)
   p.set_viewport_size(dict(width=820,height=600))
  assert not issues
 finally:
  print('page errors',issues,flush=True)
  b.close()
