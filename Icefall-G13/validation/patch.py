"""Read a local Icefall viewer's exact height sampler through headless WebGL2.
Usage: python validation/patch.py page.html sites.json outdir
Matches patch.mjs, including the south-to-north row order and 32-bit little-endian output.
"""
from pathlib import Path
import base64, json, os, re, shutil, sys
import numpy as np

def fetch(html, sites):
    from playwright.sync_api import sync_playwright
    errors=[]
    with sync_playwright() as pw:
        exe=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
        browser=pw.chromium.launch(executable_path=exe,headless=True,args=[
            '--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader',
            '--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-background-networking'])
        try:
            page=browser.new_page(viewport={'width':300,'height':300},offline=True)
            page.add_init_script("const baseRAF=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=fn=>fn.name==='frame'?0:baseRAF(fn)")
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(Path(html).resolve().as_uri(),timeout=60000)
            page.wait_for_function("()=>window.ISL && ISL.ready && ISL.D",timeout=120000)
            for s in sites:
                n=int(s['N'])
                if n<1 or n>4096 or not re.fullmatch(r'[-a-zA-Z0-9_.]+',s['n']): raise ValueError(s)
                data=page.evaluate("""async s=>{
                    if(String(ISL.D.id)!==String(s.seed)) await ISL.load(String(s.seed));
                    if(String(ISL.D.id)!==String(s.seed)) throw Error('Wrong map loaded');
                    const a=ISL.patch(s.x,s.y,s.N,s.dx,s.what??1);
                    const gl=document.getElementById('gl').getContext('webgl2');
                    if(gl.isContextLost() || gl.getError()!==gl.NO_ERROR) throw Error('Invalid WebGL sample');
                    const u=new Uint8Array(a.buffer);
                    let t=''; for(let i=0;i<u.length;i+=32768)t+=String.fromCharCode(...u.subarray(i,i+32768));
                    return {b:btoa(t),ref:Math.round(ISL.H(s.x,s.y))};
                }""",s)
                if errors:raise RuntimeError(errors)
                a=np.frombuffer(base64.b64decode(data['b'],validate=True),dtype='<f4').reshape(n,n)
                if not np.isfinite(a).all():raise ValueError('Nonfinite samples')
                if s.get('what',1) in (0,1) and np.any(np.abs(a-data['ref'])>=1023.999):
                    raise ValueError(f"Viewer height packing range exceeded at {s['n']}")
                yield s,a
        except Exception:
            if errors:print('Viewer errors',errors,file=sys.stderr)
            raise
        finally:
            browser.close()

if __name__=='__main__':
    html,json_path,outdir=sys.argv[1:]
    out=Path(outdir)
    out.mkdir(exist_ok=True,parents=True)
    for site,raster in fetch(html,json.loads(Path(json_path).read_text())):
        raster.tofile(out/(site['n']+'.f32'))
