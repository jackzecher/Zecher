"""Tabulate the two registered P1 comparison subsets and exploratory abundance at 60 m."""
import argparse,json,statistics,hashlib,math
from pathlib import Path
from recount import ids,recount
D=Path(__file__).resolve().parent

def row(r):
    p=r.get('pair',{})
    g=r.get('grid')
    if not p or not g:return None
    a=p['eight']
    v=p['survey']
    if v['clipped'] or g['land_nodes_outside_b1'] or not a['area_km2']:return None
    gentle=g['mixed']['gentle']
    assert math.isclose(gentle['largest_cells']*.0036,gentle['largest_km2'])
    assert gentle==v['original']['gentle']
    n=sum(x['drop']>=150 for x in a['peaks'])
    assert n==a['summits']['central']['n']
    good=gentle['largest_cells']*.0036>=1
    assert r['classification']['5']==[2] if good else 2 not in r['classification']['5']
    area=a['area_km2']
    h=a['maximum_m']
    return dict(land=area,height=h,gentle_share=100*v['gentle_share_dry'],gentle_patch=gentle['largest_km2'],
        peak_density=100*n/area,peaks=n,tall=1000<=h<=2000,overlap=1000<=h<=2000 and 75<=area<=250,
        hit=good,grass=100*r['cover']['experiments']['mobile_wind']['grass60']['largest_km2'] if r.get('cover') else None)

def tables(src,summary,out):
    recount(src,summary)
    ref=json.loads((D/'group_context.json').read_text())
    assert hashlib.sha256((D/'group_context.py').read_bytes()).hexdigest()==ref['code']
    rows={}
    for s in ids:
        p=src/f'{s}.json'
        r=json.loads(p.read_text()) if p.is_file() else {}
        if r:assert r['seed']==s
        rows[s]=row(r)
    def fmt(x):
        if x is None:return '—'
        if type(x)==bool:return 'Yes' if x else 'No'
        if type(x)==int:return str(x)
        return f'{x:.2f}'
    lines=['# Which islands overlap the reference survey?','',
      'The [protocol](../PILOT.md) asks whether a gentle patch reaches 1 km² on islands in two height and area bands. '
      'Use the largest eight-connected land component for height, area and peaks, and the original full-window test for the gentle patch. '
      'The area band applies inside the height band. Classification uses unrounded values. '
      'Missing or clipped terrain contributes to neither band count. A dash is unknown. [All draws and denominators](TABLES.md).','',
      '| Seed | Height m | Area km² | 1,000–2,000 m | Also 75–250 km² | Gentle km² | ≥1 km² | Gentle % dry | Peaks | Peaks per 100 km² | Grass ha |',
      '|---|---:|---:|---|---|---:|---|---:|---:|---:|---:|']
    for s,r in rows.items():
        fields='height land tall overlap gentle_patch hit gentle_share peaks peak_density grass'.split()
        label=f'[{s}]({s}.json)' if r else str(s)
        lines.append('| '+label+' | '+' | '.join(fmt(r[k] if r else None) for k in fields)+' |')
    valid=[r for r in rows.values() if r]
    lines+=['',f'{len(rows)-len(valid)} of the six draws have unresolved band membership. '
            'Gentle km² and grass hectares give the largest connected patches on the 60 m survey. '
            'The gentle share counts all gentle cells over all dry cells. Each retained peak has at least 150 m of prominence.','',
            '| Band | Simulated with patch / measured | Real with patch / measured |','|---|---:|---:|']
    for group,label in [('tall','Height'),('overlap','Height and area')]:
        subset=[r for r in valid if r[group]]
        n=ref[group]
        x=f"{sum(r['hit'] for r in subset)}/{len(subset)}" if subset else '—'
        lines.append(f"| {label} | {x} | {n['gentle']}/{n['n']} |")
    lines+=['','## Exploratory comparison within both bands','',
            'These are descriptive medians. The real group uses outline area for selection and raster area for density. '
            'The pilot has raster area for both. The alternative selection by raster area is shown separately. '
            'Apart from the two occurrence counts, the comparisons below were chosen after seeing initial results. '
            'They do not establish equivalence or constitute a test of the original population requirements.','',
            '| Quantity | Pilot n | Pilot median | Real n | Real median | Real by raster area n | Real by raster area median |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for k,label in [('height','Highest point m'),('land','Area km²'),('gentle_patch','Largest gentle patch km²'),
                    ('gentle_share','Gentle % of dry land'),('peak_density','Peaks per 100 km²'),('grass','Largest grass patch ha')]:
        a=[r[k] for r in subset if r[k] is not None]
        cells=[label,str(len(a)),fmt(statistics.median(a) if a else None)]
        for key in ('overlap','by_raster_land'):
            v=ref[key]
            cells.extend((str(v['n']),fmt(v['p10_median_p90'][k][1])))
        lines.append('| '+' | '.join(cells)+' |')
    lines+=['','Only two of the 21 real islands in the outline overlap rise above 1,300 m. Ages, lithology, glacial exposure and climate are unmatched. '
        'Modeled cover potential differs from satellite classification. The reference grass median changes sharply when Norway is excluded. '
        'See [survey coverage](../REFERENCE.md), [grass identification](../REFERENCE_GRASS.md) and [reference subdivisions](../group_context.json).']
    with out.open('x') as f:f.write('\n'.join(lines)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('src','summary','out'):p.add_argument(k,type=Path)
    tables(**vars(p.parse_args()))
