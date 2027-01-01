"""Prepare two-site, two-waterline views of the T17 event histories."""
from pathlib import Path
from hashlib import sha256
import json,sys
import numpy as np
from pack11 import cm,packed,root,HERE,digest
from boundary17 import RULES
from record17 import SIZES,SEEDS,read


def collect(out,seed,atlas,folders):
    published = read(HERE/'boundary',f'event{seed}')['trials']
    with np.load(atlas/'start.npz') as x:
        x = dict(x)
    n = len(x['area'])
    assert n<65536 and x['tri'].shape[1]==3
    mesh = packed([(x['xy'],'<f4'),(x['area'],'<f4'),(x['tri'],'<u2'),
                   (cm(x['bed']),'<i4'),(cm(x['sed']),'<i4')])
    items = []
    for size,folder,rec in zip(SIZES,folders,published,strict=True):
        assert json.loads((folder/'closing.json').read_text())==rec
        assert rec['n']==size and seed==rec['seed']
        cases,heights = [],[]
        for name in RULES:
            path = folder/name
            info = rec['cases'][name]
            r = info['advance']
            with np.load(path/'ground332.npz') as g:
                g = dict(g)
            b = g['bed']
            heights.append(b)
            assert digest(b)==r['bed'] and digest(g['rain'])==info['rain']
            H,old = g['H'],g['rec']
            land = (g['ocean']==0)&(g['mode']==0)
            flagged = land&land[old]&(old!=np.arange(n))&(b< b[old]-.08)
            assert [int(flagged.sum()),float(g['Q'][flagged].sum())]==r['current']
            ground = [(cm(b)-cm(x['bed']),'<i4'),(cm(g['sed']),'<i4'),
                      (cm(g['cum']-x['cum']),'<i4'),(cm(g['marine']-x['marine']),'<i4'),
                      (cm(g['river']-x['river']),'<i4'),(cm(H),'<i4'),(old,'<u2')]
            states = []
            raw = []
            for when in ('before','after'):
                with np.load(path/(when+'.npz')) as f:
                    raw.append(dict(f))
            before,after = (a['sea_mask'].astype(bool) for a in raw)
            assert not np.any(after&~before)
            band = before&~after
            added = float(x['area'][band].sum()*1.e-6)
            s = info['surveys']
            assert abs(s['after']['land_km2']-s['before']['land_km2']-added)<1.e-7
            ground.append((band,'u1'))

            for y,when in zip(raw,('before','after')):
                t = s[when]
                route,pond,main = y['rec'],y['pond'],y['main']
                sea = y['sea_mask'].astype(bool)
                assert main[0]==t['source'] and main[-1]==t['outlet']
                assert np.all(sea[root(route)]) and np.array_equal(route[main[:-1]],main[1:])
                short = (~sea[route])&(b+H+pond<b[route]+H[route]-1.e-8)
                assert short[main[:-1]].sum()==t['annual_gaps']
                rise = (~sea[route])&(b<b[route]-.08)
                sensitive = abs(pond-y['alternative'])>.05
                bits = sea.astype('u1')+2*flagged+4*short+8*rise+16*sensitive
                bits += 32*(y['capacity']>.05)+64*(pond>.05)+128*(H>0.)
                water = [(y['Q']/3.156e7,'<f4'),(y['area']/1.e6,'<f4'),
                         (cm(pond),'<i4'),(cm(y['capacity']),'<i4'),(route,'<u2'),(bits,'u1')]
                states.append(dict(seed=seed,k=332,sea=t['sea'],land=t['land_km2'],
                    peak=float(b.max()-t['sea']),bad=t['flagged'][0],warn=r['ledger'][20]*100,
                    source=t['source'],outlet=t['outlet'],flow=t['outlet_m3s'],length=t['route_km'],
                    basin=t['upstream_km2'],path=main.tolist(),hash=t['bed'],data=packed(water)))
            cases.append(dict(ground=packed(ground),states=states,added=added,n=size,
                rock=r['marine']['rock_m3']/1.e6,ice=info['ice_m3']/1.e6,forcing=r['ledger'][1]))
        delta = abs(heights[1]-heights[0])
        for j,when in enumerate(('before','after')):
            with np.load(folder/'original'/(when+'.npz')) as q:
                river = q['main']
                basin = np.flatnonzero(root(q['rec'])==river[-1])
                choices = (np.arange(n),basin,river)
                cases[0]['states'][j]['sites'] = [int(ii[delta[ii].argmax()]) for ii in choices]
        items.append(cases)
    with out.open('x') as f:
        json.dump(dict(seed=seed,n=n,triangles=len(x['tri']),mesh=mesh,frames=items),f,
            allow_nan=False,separators=(',',':'))


def replace_span(text,left,right,part):
    assert text.count(left)==1 and text.count(right)==1
    return text[:text.index(left)]+part+'\n'+text[text.index(right):]


def templates():
    text = (HERE/'fieldmap.html').read_text()
    text = text.replace('Field atlas · Stage 1','Shoreline · 2.700 Ma').replace('Field atlas','Shoreline study')
    text = text.replace('<option value="compare">Difference</option>',
      '<option value="compare">Timing effect</option><option value="band">Exposed coast</option>')
    text = replace_span(text,'<label for="model">','<button id="swap">','''<label for="model">Last step</label>
  <select id="model" aria-label="Timing of sea change">
   <option value="0">Early drop · original</option>
   <option value="1" selected>Drop at boundary</option>
   <option value="2">Boundary · cold held</option>
  </select>''')
    text = text.replace('<div class="time">','''<div class="water">
  <select id="sea" aria-label="Survey waterline"><option value="1">Low sea · final</option><option value="0">High sea · test</option></select>
  <span id="release"></span></div><div class="time">''')
    text = text.replace('Earlier date','Longer step').replace('Later date','Shorter step')
    text = text.replace('max="3" step="1" value="3" aria-label="Date"',
        'max="2" step="1" value="1" aria-label="Time step"')
    text = text.replace('<span>3.000 Ma</span><span>4 survey dates</span><span>2.700 Ma</span>',
        '<span>6,250 yr</span><span>3,125 yr</span><span>1,562.5 yr</span>')
    text = text.replace('What moved this point','Compare timing at this point')
    text = replace_span(text,'<h2>Reading the island','<h3>What the lines mean', (HERE/'tideguide.html').read_text())
    text = replace_span(text,'<h3>What changed','<p>Geometry comes','''<p>Old slopes show opening paths rising over 8 cm at the end of the selected step. River and bank change includes channel-adjacent failures. Coastal change includes waves, deposits and spreading. Those terms omit other processes and do not sum to net change.</p>''')

    js = (HERE/'fieldmap.js').read_text()
    js = replace_span(js,'let alternate=','function choose(', (HERE/'tideload.js').read_text())
    js = replace_span(js,'const labels=["Uplift"','function hold()', (HERE/'tidepoint.js').read_text())
    js = js.replace('const compareField=data.version?data.offsets:data.fine;', 'const compareField=data.fine;')
    js = js.replace('if(mode==="compare"){','''if(mode==="band"&&data.band[id]){R=245;G=153;B=56}
    if(mode==="compare"){''')
    js = js.replace('const key={relief:', 'const key={band:["Exposed ground","","#f59938,#f59938"],relief:')
    js = js.replace('$("moment").oninput=()=>load()', '$("moment").oninput=()=>hold()')
    js = js.replace('.stepUp();load()', '.stepUp();hold()').replace('.stepDown();load()', '.stepDown();hold()')
    css = '\n'.join((HERE/name).read_text() for name in ['island.css','fieldmap.css','tidemap.css'])
    return text.replace('@@STYLE@@',css).replace('@@SCRIPT@@',js)


def page(out,files):
    start,end = templates().split('@@ARCHIVE@@')
    with out.open('x') as stream:
        stream.write(start+'{"281115":')
        stream.write(files[0].read_text())
        stream.write(',"321492":')
        stream.write(files[1].read_text())
        stream.write('}'+end)
    print(out.name,out.stat().st_size,sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    mode,out,*args = sys.argv[1:]
    if mode=='data':
        seed = int(args[0])
        assert seed in SEEDS and len(args)==5
        collect(Path(out),seed,Path(args[1]),list(map(Path,args[2:])))
    elif mode=='page' and len(args)==2:
        page(Path(out),list(map(Path,args)))
    else:
        raise ValueError(mode)
