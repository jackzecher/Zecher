"""Bind the six map views to the predeclared results. Separate mode for development checks."""
import argparse,json,base64,zlib,hashlib
from pathlib import Path
from audit import digest,SEEDS
from gauge import read
from frequencies import summarize,ROSTER,classify
HERE=Path(__file__).resolve().parent

def measures(r):
    # Raw magnitudes for each prospectively defined outcome. Keep missing fields null.
    out={}
    v=r.get('valleys')
    b=r.get('state') or v
    if b:
        out['10']=[b['basins']['marine_exits']['1.0']['n']]
        scars=b['scars']
        out['25']=[x['exposed_m2']/1.e4 for x in [scars['zero'],scars['older']['2000']]]
    if v:
        col=v['saddles']
        out['16']=[col['counts']['8_50']['distinct'],col['eligible']]
        climate=[v['climate'][k]['all'] for k in ('wetter','drier')]
        if all(climate):out['11']=[x['channels']['8']['km_per_km2'] for x in climate]
    if 'summits' in r:
        m=r['summits']['results']['central']
        out['4']=[m['n'],m['range_m']]
    if 'grid' in r:
        m=r['grid']['mixed']
        out['5']=[m['gentle']['largest_km2']]
        out['19']=[m['steep']['largest_cells']]
        out['167']=out['5']+out['19']
    if 'cover' in r:
        out['166']=[r['cover']['experiments']['mobile_wind']['grass60']['largest_km2']*100.]
        if '167' in out:out['166+167']=out['166']+out['167']
    tests=[]
    for k in ('rank','random'):
        for level in ('p75_2m','p75_10m'):
            f=r.get('fine',{}).get('result',{}).get(k,{}).get(level,{})
            tests.append([f.get('verdict'),f.get('ratio')])
    return dict(items=out,fine=tests,missing=r.get('unavailable'),steps=r.get('state',{}).get('steps_clipped'),
                water=[x['number'] for x in r.get('iterations',[]) if x.get('failed')])

def island(s,r,folder):
    path=folder/f'{s}.json'
    state=r.get('state',{})
    p=dict(seed=s,area=state.get('land_km2'),peak=state.get('highest_m'),
           calls=classify(r),grid=None,field=measures(r))
    if not r or not path.exists() or 'grid' not in r:return p
    assert r['seed']==s and r['classification']==p['calls']
    header=read(path)
    assert header['code']==digest(HERE/'map_samples.py') and header['seed']==s
    assert header['terrain']==r['raw'] and r['grid']['support_sha256']==header['grid']
    packed=(folder/f'{s}.bin').read_bytes()
    assert hashlib.sha256(packed).hexdigest()==header['packed']
    decoded=zlib.decompress(packed)
    assert hashlib.sha256(decoded).hexdigest()==header['decoded'] and len(decoded)==384**2*5
    v=r['grid']['mixed']
    pair=r.get('pair',{})
    q=pair.get('eight') or {}
    clipped=r['grid']['land_nodes_outside_b1']>0 or pair.get('survey',{}).get('clipped',0)>0
    peaks=[[b['rc'][1],b['rc'][0],round(b['height'],2)] for b in q.get('peaks',[]) if b['drop']>=150.]
    if q:assert len(peaks)==q['summits']['central']['n']
    grass=None
    if 'cover' in r:
        grass=r['cover']['experiments']['mobile_wind']['grass60']['largest_km2']*100.
    p.update(clipped=clipped,grass=grass,native=r.get('summits',{}).get('results',{}).get('central',{}).get('n'),
             peaks=peaks if q else None,mixed=v['gentle']['largest_km2'],steep=v['steep']['largest_km2'],
             grassMap=header['grass'] is not None,identity=r['raw'],screens=r['grid']['macro_passes'],
             grid=base64.b64encode(packed).decode())
    return p

def render(folder,maps,out,control,reference=None):
    ids=tuple(SEEDS) if control else ROSTER
    data={}
    for s in ids:
        p=folder/f'{s}.json'
        if p.exists():data[s]=read(p)
    summary=None
    if not control:
        summary=read(folder/'summary.json')
        check=json.loads(json.dumps(summarize(data)))
        assert all(summary[k]==x for k,x in check.items())
        assert summary['files']=={str(s):digest(folder/f'{s}.json') for s in data}
    records=[island(s,data.get(s,{}),maps) for s in ids]
    background=None
    if reference:
        if control:raise ValueError('reference for evaluation only')
        from group_context import dots
        background=dots(reference)
        for rec in records:
            r=data.get(rec['seed'],{})
            if not r.get('pair') or not r.get('grid') or rec.get('clipped',True):continue
            p=r['pair']['eight']
            h=p['maximum_m']
            area=p['area_km2']
            if not area:continue
            rec['contrast']=dict(height=h,land=area,peak_density=100*p['summits']['central']['n']/area,
                    gentle_share=100*r['pair']['survey']['gentle_share_dry'],gentle_patch=rec['mixed'],
                    overlap=1000<=h<=2000 and 75<=area<=250)
    body=json.dumps(dict(control=control,results=summary,maps=records,background=background),allow_nan=False,
                    separators=(',',':')).replace('<','\\u003c')
    source=(HERE/'sample_book.html').read_text()
    assert source.count('%%DATA%%')==1
    with out.open('x') as f:f.write(source.replace('%%DATA%%',body))
    print(out.name,out.stat().st_size,digest(out))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('folder','maps','out'):p.add_argument(key,type=Path)
    p.add_argument('--control',action='store_true')
    p.add_argument('--reference',type=Path)
    render(**vars(p.parse_args()))
