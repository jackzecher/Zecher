"""Two severe cross-slopes, measured from fixed observations on the same planes."""
import argparse
import csv
import json
from math import log10
from pathlib import Path
from xml.sax.saxutils import escape

PAPER='#fcfbf7'
INK='#172e39'
MUTED='#495e67'
COLORS={281115:'#0d6861',321492:'#bb472b'}


def data(work,seed):
    ledger = json.loads((work/f'{seed}-inlet.json').read_text())
    rows = [r for r in ledger['records'] if r['label']=='peakCross']
    with (work/f'{seed}-pulses.csv').open() as f:
        name = csv.DictReader(f)
        cases = [v for v in name if v['label']=='peakCross' and int(v['radius_m'])==60
                 and v['case'] in ('ref','refine')]
    take = []
    for v in rows:
        match, = [a for a in cases if int(a['division'])==v['division'] and float(a['dt_s'])==v['dt']]
        take.append(dict(division=v['division'],dt=v['dt'],minimum=v['minimum_over_input'],
                          dry=float(match['origin_dry_share']),settled=float(match['fine_settled360'])))
    if [r['division'] for r in take]!=[1,2,4,8,16]:
        raise ValueError('incomplete data')
    return take


def plot(work):
    values = {s:data(work,s) for s in COLORS}
    elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="762" viewBox="0 0 1280 762">',
                '<title>Can the entire pulse wet the inlet?</title>',
                '<desc>The minimum storage volume under each incident source fan decreases by eight '
                'with each doubling of intervals along an edge. At the two steepest cross-slopes, '
                'the modeled deposit of fine grains rises as the mesh becomes finer.</desc>',
                f'<rect width="1280" height="762" fill="{PAPER}"/>',
                '<g font-family="DejaVu Sans,sans-serif">']
    add=elements.append
    def text(x,y,label,size=16,color=INK,anchor='start',weight=400):
        add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(label)}</text>')
    def line(x1,y1,x2,y2,color='#cdd7d5',width=1,dash=''):
        add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{color}" stroke-width="{width}" {dash}/>')
    def series(x,y,shade,fmt):
        for j in range(len(x)-1):
            line(x[j],y[j],x[j+1],y[j+1],shade,3.4)
        for a,b,v in zip(x,y,fmt):
            add(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6.2" stroke="{PAPER}" stroke-width="2" fill="{shade}"/>')
            text(a+12,b+(20 if len(x)==3 and a!=x[-1] else 5),v,15,shade,weight=700)
    text(40,39,'G14   /   UNCHANGED NATIVE TRIANGLES',15,'#0d6861',weight=700)
    text(40,86,'Can the entire pulse wet the inlet?',34,weight=700)
    text(40,120,'Steepest transverse descent on each island  ·  60 m patch  ·  120 s of inflow and 240 s of recovery',18,MUTED)
    for j,(s,color) in enumerate(COLORS.items()):
        x=902+167*j
        line(x,74,x+36,74,color,4)
        text(x+48,81,str(s),19,color,weight=700)
    line(40,144,1240,144)
    text(40,184,'Minimum volume to reach the source',22,weight=700)
    text(40,214,'Multiple of the full water pulse  ·  logarithmic scale',16,MUTED)
    text(678,184,'Fine grains deposited by 360 s',22,weight=700)
    text(678,214,'Share of the 20 µm input  ·  constant forcing at each site',16,MUTED)
    line(644,170,644,660)
    y1=lambda a:244+(4-log10(a))*65
    y2=lambda b:569-b*406.25
    x1=[126+102*j for j in range(5)]
    x2=[766+171*j for j in range(3)]
    for y in (10000,1000,100,10,1,.1):
        line(112,y1(y),608,y1(y),MUTED if y==1 else '#cdd7d5',
             1.6 if y==1 else 1.,'stroke-dasharray="6 4"' if y==1 else '')
        text(98,y1(y)+5,f'{y:,}',15,MUTED,'end')
    for j in range(5):
        y=y2(j/5)
        line(748,y,1222,y)
        text(735,y+5,f'{j*20}%',15,MUTED,'end')
    for seed,items in values.items():
        series(x1,[y1(v['minimum']) for v in items],COLORS[seed],
               [f"{v['minimum']:,.3g}×" if j==4 else '' for j,v in enumerate(items)])
        series(x2,[y2(v['settled']) for v in items[-3:]],COLORS[seed],
               [f"{v['settled']*100:.1f}%" for v in items[-3:]])
    for xs,group in ((x1,items),(x2,items[-3:])):
        for x,v in zip(xs,group):
            text(x,596,str(v['division']),17,INK,'middle',700)
            text(x,620,f"{v['dt']:g} s",14,MUTED,'middle')
    text(356,656,'Subdivisions per edge and time step',16,MUTED,'middle')
    text(958,656,'Subdivisions per edge and time step',16,MUTED,'middle')
    line(40,681,1240,681)
    text(40,711,'Above 1×, even the entire pulse cannot raise every incident pool to the emitter elevation.',17,INK,weight=700)
    a,b=[v[-1]['dry'] for v in values.values()]
    text(40,739,f'At 16 subdivisions, {a:.1%} and {b:.1%} of the inlet angle still have a local surface below the emitter at shutoff.',16,MUTED)
    add('</g></svg>')
    (work/'inlet.svg').write_text('\n'.join(elements)+'\n')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=Path('runs/g14-valley'))
    plot(p.parse_args().work)
