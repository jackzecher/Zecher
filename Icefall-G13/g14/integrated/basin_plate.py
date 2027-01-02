"""Native contributing-area paths on the primary (unreflected) outlines."""
from pathlib import Path
import argparse,json,itertools
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
import numpy as np
from align_basins import observe,pair,ids,digest,read,D

def stripes(mask):
    # A single subpath per contiguous row interval, exactly the occupied cells.
    spans=[]
    for y,row in itertools.groupby(sorted((j,i) for i,j in mask),lambda p:p[0]):
        a=[i for _,i in row]
        for _,g in itertools.groupby(enumerate(a),lambda p:p[1]-p[0]):
            x=[i for k,i in g]
            spans.append(f'M{x[0]} {y}h{len(x)}v1h-{len(x)}Z')
    return ''.join(spans)

def draw(data,traces):
    W,H=1170,1100
    leaf='#164f46'
    ink='#143c39'
    quiet='#4c6c64'
    blue='#095e89'
    gold='#ffb854'
    items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
       '<title id="title">Largest catchments and main paths on the I5 islands</title>',
       '<desc id="desc">Outlets at the orange dots. Shapes are rotated and scaled by area. Profiles run from the mouth at left to the highest-area tributary head at right.</desc>',
       f'<rect width="{W}" height="{H}" fill="#f5f5ee"/>']
    def text(x,y,words,size=15,color=ink,weight=400,anchor='start'):
        items.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(words)}</text>')
    def line(x,y,u,v,color,width=1):
        items.append(f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width="{width}"/>')
    def path(points):
        return 'M'+' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    text(38,39,'ISLAND SKELETON    /    I5     ·     DRAINAGE',14,leaf,700)
    text(38,82,'The largest catchment on each island',35,ink,700)
    text(38,114,'The orange dot marks the outlet. Each blue path follows the tributary with the greatest upstream area.',17,quiet)
    text(38,138,'Shapes share an area scale and point toward the basin center. Profiles run from outlet to head, scaled to their own elevation range.',16,quiet)
    line(38,162,1130,162,'#a4bdb0')
    allxy=[p for a,b in data if 64 in b for p in b[64]]
    if not allxy:raise ValueError('no selected shapes')
    lo=np.min(allxy,axis=0)
    hi=np.max(allxy,axis=0)+1
    step=min(308/(2*max(abs(lo[0]),abs(hi[0]))),190/(hi[1]-lo[1]))
    for i,(r,masks) in enumerate(data):
        x=38+(i%3)*374
        y=199+(i//3)*430
        s=r['seed']
        text(x,y,f'{i+1:02d}   /   {s}',17,ink,700)
        if 64 not in masks:
            text(x,y+50,'No measured outline',16,quiet)
            continue
        text(x+342,y,f"{r['area_km2']:.2f} km²",16,quiet,400,'end')
        top=y+18
        items.append(f'<rect x="{x}" y="{top}" width="342" height="224" rx="8" fill="#e2ebe3"/>')
        u=x+171
        v=top+112+.5*(lo[1]+hi[1])*step
        line(u,top+9,u,top+215,'#b9cfc4')
        items.append(f'<path transform="translate({u},{v:.4f}) scale({step:.6f},{-step:.6f})" d="{stripes(masks[64])}" fill="#72b39d" shape-rendering="crispEdges"/>')
        pts=np.array([u,v])+traces[s]*[64*step,-64*step]
        assert pts[:,0].min()>=x and pts[:,0].max()<=x+342
        assert pts[:,1].min()>=top and pts[:,1].max()<=top+224
        items.append(f'<path d="{path(pts)}" fill="none" stroke="{blue}" stroke-width="2.2" stroke-linejoin="round"/>')
        items.append(f'<circle cx="{u}" cy="{v:.4f}" r="5" fill="{gold}" stroke="{ink}" stroke-width="1.6"/>')
        if r['profile'] is None:continue
        text(x,y+270,f"Path {r['length_m']/1000:.2f} km",15,ink,700)
        text(x+342,y+270,f"Relief {r['max_m']-r['min_m']:,.0f} m",15,quiet,400,'end')
        base=y+370
        q=path(zip(np.linspace(x,x+342,101),base-80*np.asarray(r['profile'])))
        line(x,base-80,x+342,base-80,'#d4e0d9')
        line(x,base-40,x+342,base-40,'#d4e0d9')
        items.append(f'<path d="{q}L{x+342},{base}H{x}Z" fill="#abd3c2"/>')
        items.append(f'<path d="{q}" stroke="{blue}" stroke-width="2.2" fill="none"/>')
        line(x,base,x+342,base,'#718d83')
        text(x,base+21,'Outlet',13,quiet)
        text(x+342,base+21,'Head',13,quiet,400,'end')
    line(38,1049,1130,1049,'#a4bdb0')
    text(38,1080,'Native bed including reaches under standing water. Profiles use 101 samples by distance. No reflection or vertical smoothing.',15,quiet)
    return '\n'.join(items+['</svg>'])+'\n'

def build(w,folder,summary,out):
    ref=read(summary)
    assert ref['method']==digest(D/'align_basins.py')
    traces={}
    data=[observe(w,s,folder,traces) for s in ids]
    def plain(x):
        return json.loads(json.dumps(x,default=lambda a:a.tolist()))
    assert plain([a for a,b in data])==ref['basins']
    assert plain([pair(p,q) for p,q in itertools.combinations(data,2)])==ref['pairs']
    content=draw(data,traces)
    ET.fromstring(content)
    with out.open('x') as f:f.write(content)
    print('verified',digest(out),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('w','folder','summary','out'):p.add_argument(k,type=Path)
    build(**vars(p.parse_args()))
