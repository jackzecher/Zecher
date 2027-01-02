"""Optional replay of old viewer inputs. This never validates the revised viewer."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from oblique import HERE, LAND, SEEDS, digest
from capture import STILLS

SOURCE = HERE.parent/'landscape'
CANDIDATE = LAND.parent/'g14-candidate'


def check_hash(raw,expected):
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError('archive identity mismatch')


def archive(modern,seed,expected,dest=None):
    name = f'Icefall-Relief-{seed}.html'
    data = (modern/name).read_bytes()
    for k in ('range.js','range.css'):
        original = (SOURCE/'replay'/('original-'+k)).read_bytes()
        current = (SOURCE/k).read_bytes()
        if data.count(current)!=1:
            raise ValueError('archive is not the archived camera revision')
        data = data.replace(current,original)
    check_hash(data,expected)
    if dest is not None:
        dest.mkdir(exist_ok=True,parents=True)
        files = [f'{key}-{seed}.{ext}' for key in ('F1','G13') for ext in ('json','gz')]
        if any((dest/f).exists() for f in [name,*files]):
            raise FileExistsError('replay needs fresh output paths')
        with (dest/name).open('xb') as out:
            out.write(data)
        for f in files:
            with (dest/f).open('xb') as out:
                out.write((modern/f).read_bytes())


def poses(seed):
    # Retain the original named cameras. Angle and distance changes are sequential.
    n = 6 if seed=='281115' else 5
    yield 'overview','G13',0,0,''
    for i in range(n):
        for model in ('G13','F1'):
            if i or model=='F1':
                yield f'{model}-{i}',model,i,0,f"choose('{model}'); site({i})"
    select = lambda m: f"$('mode').selectedIndex={m}; legend()"
    yield 'layers','F1',4,2,"site(4); $('light').click(); $('faces').click(); "+select(2)
    for i in (1,3):
        yield f'near-{i}','F1',4,i,"S.a+=167; zoom(.23); "+select(i)
        yield f'far-{i}','F1',4,i,'zoom(1/.23)'


def verify(records,seed):
    for trial,model,i,mode,_ in poses(seed):
        row, = [r for r in records if r['trial']==trial]
        if (row['id'],row['preset'],row['mode'],row['light'],row['face'])!=(model,i,mode,mode>0,mode>0):
            raise ValueError(trial)
        if row['err'] or row['submitted']<1:
            raise ValueError('invalid frame')


def capture(folder,seed,sha,width):
    """Record the legacy camera, including discrepancies. No pass criteria for a current build."""
    from playwright.sync_api import sync_playwright
    height = {390:844,1280:850}[width]
    html = folder/f'Icefall-Relief-{seed}.html'
    if digest(html)!=sha:
        raise ValueError('unexpected legacy archive')
    base = f'{seed}-{width}-'
    log = folder/(base+'checks.json')
    if log.exists() or any((folder/(base+k+'.jpg')).exists() for k in STILLS):
        raise FileExistsError('replay needs fresh capture paths')
    with sync_playwright() as pw:
        errors=[]
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),
                               args=['--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
        p = b.new_page(offline=True,viewport={'width':width,'height':height},
                       is_mobile=width==390,has_touch=width==390)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(360000)
        p.goto(html.resolve().as_uri())
        p.wait_for_function('typeof frames==="number"&&frames>0')
        result = dict(seed=int(seed),screen=[width,height],engine=b.version,sha=sha,tests=[])
        for name,_,_,_,action in poses(seed):
            if action:
                n = p.evaluate('frames')
                p.evaluate('()=>{'+action+'}')
                p.wait_for_function('t=>frames>t',arg=n)
            row = p.evaluate("""()=>{
                const h=camera(),q=sets[S.id],nav=$('presets');
                return {id:S.id,E:S.x,N:S.y,elev:h.c.height,q:h.c.flow,preset:S.site,
                    light:S.east,face:S.face,mode:S.mode,dist:S.d,actual:h.D,tilt:h.t,
                    err:gl.getError(),submitted:q.drawn,overflow:nav.scrollWidth-nav.clientWidth}
            }""")
            result['tests'].append(dict(trial=name,**row))
            if name in STILLS:
                p.screenshot(path=str(folder/(base+name+'.jpg')),quality=90)
        b.close()
        if errors:
            raise RuntimeError(errors)
    verify(result['tests'],seed)
    with log.open('x') as f:
        json.dump(result,f,indent=1,allow_nan=False)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['verify','restore','capture'])
    p.add_argument('--modern',type=Path,default=CANDIDATE)
    p.add_argument('--land',type=Path,default=LAND)
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    c=p.parse_args()
    before = json.loads((c.evidence/'before-sources.json').read_text())
    for s in SEEDS:
        sha = before[s]['archive']
        if c.mode=='restore':
            archive(c.modern,s,sha,c.land)
            continue
        if c.mode=='verify':
            archive(c.modern,s,sha)
        for width in (390,1280):
            if c.mode=='capture':
                capture(c.land,s,sha,width)
            state = json.loads((c.land/f'{s}-{width}-checks.json').read_text())
            if state['sha']!=sha:
                raise ValueError('wrong source')
            verify(state['tests'],s)
            print(s,width,sha,flush=True)
