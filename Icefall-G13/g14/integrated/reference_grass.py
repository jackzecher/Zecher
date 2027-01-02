"""Independent joins from reported numerical measurements. Never imports external code."""
from pathlib import Path
import argparse,csv,json
from collections import Counter
import numpy as np
from reference_counts import read,mixed,quantile,yes
from audit import write,digest

def shape(rows):
    return dict(n=len(rows),**{k:quantile(float(x[k]) for x in rows)
              for k in ('mirror_60','half_60','hull_60','inland_60','mirror_120','half_120')})

def measure(group,grass,land,terrain,shores):
    def field(k):return np.array([float(grass[i][k]) for i in group])
    def test(k):return np.array([float(land[i][k])>=1. for i in group])
    def counts(k):return [int(np.sum(field(k)>=n)) for n in (1,10,100)]
    ref=np.array([mixed(terrain[i]) for i in group])
    patch=field('grass50_ha')
    setting=field('low_ha')>=1.
    if np.any((patch>=1.)&(~setting)):raise ValueError('grass without setting')
    return dict(n=len(group),mixed=ref.sum(),setting=setting.sum(),
                lowland={k:test(k).sum() for k in ('gentle','half','none','open','above2')},
                mixed_without_water=(test('half')&(field('steep')>=3)).sum(),
                joint=[int((ref&(patch>=n)).sum()) for n in (1,10,100)],
                intervals_ha=quantile(patch),at_most_1p44=(patch<=1.44).sum(),at_most_2p88=(patch<=2.88).sum(),
                patch_counts={k:counts(k) for k in ('grass50_ha','grass50_four_ha','grass80_ha','grass50_2m_ha')},
                outline=shape([shores[i] for i in group]))

def run(src,out):
    files=['real_islands_249_v2.csv','lowland_cover_249.csv','grass_249.csv','outline_275.csv']
    terrain,land,grass=[read(src/k) for k in files[:3]]
    with (src/files[3]).open(newline='') as f:raw=list(csv.DictReader(f))
    if Counter(x['set'] for x in raw)!=dict(main249=249,local26=26):raise ValueError('survey')
    main={x['id']:x for x in raw if x['set']=='main249'}
    extra=[x for x in raw if x['set']=='local26']
    assert grass.keys()==land.keys()==terrain.keys()==main.keys()
    for k,g in grass.items():
        r,t,c=terrain[k],land[k],main[k]
        for key in ['id','lat','lon','coast','area','state','land_km2','top']:
            assert t[key]==g[key]==r[key]
            if key in ('id','lat','lon','coast'):assert g[key]==c[key]
        assert abs(float(g['area'])-float(c['list_km2']))<=.050001
        assert g['gentle_original_km2']==r['gentle_km2']==t['gentle']
        assert g['gentle']==t['half'] and g['steep']==r['steep_cells']==t['steep']
        assert yes(g['mixed_original'])==mixed(r)
        for n in (1,10,100):
            big=float(g['grass50_ha'])>=n
            if (int(g[f'patches_{n}ha'])>0)!=big:raise ValueError(('patches',k,n))
            if yes(g[f'mixed_and_{n}ha'])!=(mixed(r) and big):raise ValueError(('joint',k,n))
        for var in ('grass50_ha','grass80_ha','grass50_four_ha','grass50_2m_ha'):
            size=float(g[var])/.36
            assert abs(size-round(size))<1.e-6 and size>=0.
            assert size*.36<=float(g['grass50_ha'])+1.e-7
    good=[k for k,g in grass.items() if g['state']=='ok']
    tall=[k for k in good if 1000.<=float(grass[k]['top'])<=2000.]
    groups=dict(resolved=good,unresolved=[k for k in grass if k not in good],tall=tall,
                overlap=[k for k in tall if 75.<=float(grass[k]['area'])<=250.],
                wooded=[k for k in good if float(grass[k]['tree'])>=.5],
                little_crop=[k for k in good if float(grass[k]['crop_built'])<.01])
    for region in sorted(set(g['coast'] for g in grass.values())):
        groups[region]=[k for k in good if grass[k]['coast']==region]
    report=dict(files={p:digest(src/p) for p in files},observer=digest(Path(__file__)),
                all_shapes=shape(list(main.values())),extra_shapes=shape(extra),
                groups={k:measure(v,grass,land,terrain,main) for k,v in groups.items()})
    write(out,report)
    for k,r in report['groups'].items():
        print(k,r['n'],r['patch_counts']['grass50_ha'],r['intervals_ha'],r['mixed'],r['joint'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['src','out']:p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))
