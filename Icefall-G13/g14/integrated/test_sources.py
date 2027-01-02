"""Reconstruct source composition independently, then exercise the map's tributary picker."""
from pathlib import Path
import argparse,os,json
import numpy as np
from playwright.sync_api import sync_playwright
from audit import digest,write,SEEDS,YEAR
from delivery import unpack,trace

def oracle(w,s,src):
    meta,d=unpack(src)
    raw=w/'primary'/str(s)/'stage6.npz'
    assert meta['id']==digest(raw) and meta['seed']==s
    with np.load(raw,allow_pickle=False) as b,np.load(w/'supply'/f'{s}-new.npz',allow_pickle=False) as g:
        assert str(g['input_sha256'])==meta['id']
        rec=b['l_rec']
        sea=b['l_ocean'].astype(bool)
        total=np.column_stack([g['fast']/YEAR,g['returns']/YEAR,b['area']])
        q=g['Q']/YEAR
        order=b['l_ord']
    # Check the original order independently of the JS leaves-first queue.
    rank=np.empty(len(rec),int)
    rank[order]=np.arange(len(rec))
    land=np.flatnonzero(~sea)
    assert np.all(rank[rec[land]]<rank[land])
    for i in order[::-1]:
        if not sea[i] and not sea[rec[i]]:total[rec[i]]+=total[i]
    np.testing.assert_allclose(np.sum(total[land,:2],axis=1),q[land],rtol=1.e-11,atol=1.e-15)
    root=meta['outlet']
    route=trace(rec,sea,q,root)
    def incoming(i):
        donors=land[rec[land]==i]
        return sorted(map(int,donors),key=lambda k:(-q[k],k))
    top=None
    score=0.
    for i in route:
        rows=incoming(i)
        if len(rows)>1 and q[rows[1]]>score:
            top=i
            score=q[rows[1]]
    assert top is not None
    branches=incoming(top)
    ids=[root,top,route[0],*branches]+[r['node'] for group in ['area','stratified','worst','prior']
                                       for r in meta['sites'][group] if r['node'] is not None and not sea[r['node']]]
    return dict(terrain=meta['id'],main=route,root=root,fork=top,branches=branches,side=branches[1],
                vertices=ids,values=total[ids],nonmarine=len(land))

def walk(w,s,src,out,phone=False):
    out.mkdir(exist_ok=False,parents=True)
    a=oracle(w,s,src)
    print('source reference',s,a['fork'],a['side'],a['values'][:2],flush=True)
    errors=[]
    requests=[]
    size=dict(width=390,height=844) if phone else dict(width=1280,height=800)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('ATLAS_BROWSER'),headless=True,
            args=['--enable-webgl','--enable-unsafe-swiftshader','--use-angle=swiftshader',
                  '--ignore-gpu-blocklist','--disable-dev-shm-usage','--num-raster-threads=2'])
        page=b.new_page(viewport=size,device_scale_factor=1,is_mobile=phone,has_touch=phone)
        page.set_default_timeout(90000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda q:requests.append(q.url[:100]) if q.url.startswith(('http:','https:')) else None)
        page.route('**/*',lambda q:q.continue_() if q.request.url.startswith('file:') else q.abort())
        page.goto(src.resolve().as_uri())
        page.wait_for_function("document.body.dataset.ready==='yes'")
        js=page.evaluate
        tap=lambda sel:page.locator(sel).click()
        def photo(name):
            assert not js("document.documentElement.scrollWidth>innerWidth||$('info').scrollWidth>$('info').clientWidth+1&&$('info').open")
            page.screenshot(path=str(out/(name+'.png')))
            assert not errors and not requests and not js('gl.getError()'),(errors,requests)
        tap('[data-mode="path"]')
        assert js('path.slice(0,-1)')==a['main']
        assert js('selected')==a['root']
        tap('#supplyTrace')
        assert js('inputsCache.land')==a['nonmarine']
        v=js("ids=>ids.map(i=>[inputsCache.quick[i],inputsCache.base[i],inputsCache.area[i]])",a['vertices'])
        np.testing.assert_allclose(v,a['values'],rtol=7.e-8,atol=1.e-14)
        photo('supply')
        if a['root']!=a['fork']:tap('#bigJoin')
        assert js('selected')==a['fork']
        members=js("all('[data-branch]').map(k=>+k.dataset.branch)")
        assert members[:len(a['branches'])]==a['branches']
        photo('junction')
        tap('[data-branch="'+str(a['side'])+'"]')
        assert js('selected')==a['side'] and js('path[station+1]')==a['fork']
        photo('tributary')
        tap('#next')
        assert js('selected')==a['fork']
        # The narrow River layout uses the footer. Test the separate map
        # inspector through its visible controls after returning to Explore.
        if phone:
            tap('[data-mode="land"]')
            tap('#pin')
            page.locator('#id').fill(str(a['fork']))
            tap('#goto')
            assert js('selected')==a['fork']
        tap('#more')
        tap('#pointSupply')
        assert js("$('info').open && $('sourceTotal')!==null")
        tap('#close')
        if phone:
            tap('[data-mode="path"]')
            assert js('selected')==a['fork']
        tap('#source')
        tap('#supplyTrace')
        assert js("branches(selected).length===0 && $('inside').innerText.includes('First donor')")
        tap('#close')
        tap('#mouth')
        assert js('selected')==a['root']
        tap('#cutMode')
        tap('[data-example="2"]')
        tap('#reachUp')
        assert js("reachIndex===0 && !$('reachPanel').hidden")
        assert not errors and not requests and not js('gl.getError()')
        worst=js('inputsCache.worst')
        b.close()
    a.pop('main')
    write(out/'report.json',dict(seed=s,viewer=digest(src),observer=digest(Path(__file__)),size=size,
          errors=errors,requests=requests,worst_relative=worst,reference=a))
    print('verified',s,size,worst,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--phone',action='store_true')
    walk(**vars(p.parse_args()))
