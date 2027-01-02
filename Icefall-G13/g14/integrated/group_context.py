"""Descriptive external context. No estimation, optimization or feedback to generation."""
from pathlib import Path
import argparse,json
import numpy as np
import reference_counts as rc
from audit import digest,write

HERE=Path(__file__).resolve().parent
fields=('area','land','height','gentle_share','gentle_patch','peak_density','grass')

def load(src):
    required=['roster_249.json','real_islands_249_v2.csv','peaks_249.csv','grass_249.csv']
    files={}
    for name in ('reference_counts','reference_grass'):
        covered=json.loads((HERE/(name+'.json')).read_text())['files']
        files.update(covered)
    for f in required:
        if files[f]!=digest(src/f):raise ValueError(f)
    roster=json.loads((src/required[0]).read_text())
    t,h,g=[rc.read(src/p) for p in required[1:]]
    rows=[]
    for geo in roster:
        i=geo['id']
        a=rc.record(t[i],h[i],geo)
        if a['state']!='ok':continue
        assert all(g[i][k]==t[i][k] for k in ('state','coast','area','top','land_km2'))
        rows.append(dict(area=a['area'],land=a['land'],height=a['top'],region=a['region'],
           gentle_share=100*a['g_share'],gentle_patch=a['g_km2'],peak_density=a['density'],
           grass=float(g[i]['grass50_ha']),mixed=a['both'],pair=a['paired'],gentle=a['gentle']))
    assert len(rows)==220
    return rows

def strict(a):
    return 1000<=a['height']<=2000 and 75<=a['area']<=250

def statistics(rows):
    def measure(k):
        v=[r[k] for r in rows]
        return [float(x) for x in np.quantile(v,[.1,.5,.9])]
    return dict(n=len(rows),p10_median_p90={k:measure(k) for k in fields},
         above_1300=sum(r['height']>1300 for r in rows),above_1500=sum(r['height']>1500 for r in rows),
         gentle=sum(r['gentle'] for r in rows),mixed=sum(r['mixed'] for r in rows),pair=sum(r['pair'] for r in rows))

def groups(src,out):
    rows=load(src)
    band=[r for r in rows if 1000<=r['height']<=2000]
    group=[r for r in rows if strict(r)]
    assert len(band)==35 and len(group)==21
    alternate=[r for r in band if 75<=r['land']<=250]
    result=dict(code=digest(Path(__file__)),full=statistics(rows),tall=statistics(band),
                overlap=statistics(group),by_raster_land=statistics(alternate),regions={},omitting={})
    for name in sorted(set(r['region'] for r in group)):
        keep=[r for r in group if r['region']==name]
        result['regions'][name]=statistics(keep) if len(keep)>=5 else dict(n=len(keep))
        result['omitting'][name]=statistics([r for r in group if r['region']!=name])
    write(out,result)
    print('Roster and raster counts',len(group),len(alternate))
    for name,a in [('pooled',result['overlap']),*result['regions'].items()]:
        print(name,a['n'],{k:round(v[1],3) for k,v in a.get('p10_median_p90',{}).items()})

def dots(src):
    rows=[r for r in load(src) if strict(r)]
    assert len(rows)==21
    # Supply anonymized marginal distributions only. Sorting is independent for each field.
    return {k:sorted(r[k] for r in rows) for k in ('land','height','gentle_share','gentle_patch','peak_density')}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    groups(**vars(p.parse_args()))
