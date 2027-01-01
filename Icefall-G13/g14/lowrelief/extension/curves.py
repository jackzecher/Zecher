"""Render grade differences for all fourteen matched settings, with one set of axes."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import math

from PIL import Image, ImageDraw
import contrast as q
from views import PAPER,INK,SOFT,RULE,LINE,label

WARM='#a44329'
SERIES=(('gentle','Below 8°',RULE),('d20_90','At least 20°',WARM))
ORDER=q.ARMS[:3]


def data(path):
    rows={}
    with path.open() as f:
        for r in csv.DictReader(f):
            if r['minimum']=='1':
                rows.setdefault((int(r['seed']),r['reference']),{})[r['field']]=r
    return rows


def deltas(row,ref,name):
    def get(arm):
        x=row.get(arm,{}).get(name)
        return float(x) if x else None
    base=get(ref)
    return [(v-base)*100 if v is not None and base is not None else None
            for v in map(get, ORDER)]


def draw(folder,target):
    groups=data(folder/'slopes.csv')
    eps=[]
    for (seed,name),row in groups.items():
        for key,_,_ in SERIES:
            eps.extend(abs(t) for t in deltas(row,name,key) if t is not None)
    limit=max(10.,math.ceil(max(eps,default=0.)/10.)*10.)
    img=Image.new('RGB',(1840,1150),PAPER)
    g=ImageDraw.Draw(img)
    t=lambda *a,**kw:label(g,*a,**kw)
    t(40,25,'What changes when soil production slows?',42,True)
    t(42,94,'Each point shows the simulated share minus the observed share of low terrain in a slope class, in percentage points.',22,False,SOFT)
    for x,(k,name,col) in zip((46,285),SERIES):
        g.line((x,160,x+45,160),col,4)
        if k=='gentle':
            g.ellipse((x+15,153,x+29,167),fill=col)
        else:
            g.polygon([(x+22,151),(x+31,160),(x+22,169),(x+13,160)],fill=col)
        t(x+58,143,name,23,True,col)
    t(592,145,'From left to right in each panel, the production multiplier falls from 1 to 0.5 to 0.2.',21,False,INK)
    for i,name in enumerate(q.islands.AREAS):
        x0=210+231*i
        t(x0+93,212,name,21,True,anchor='ma')
    for j,seed in enumerate(q.s.SEEDS):
        y=424+351*j
        t(38,y-42,str(seed),25,True)
        for value in (limit,0,-limit):
            yy=y-round(135*value/limit)
            t(179,yy-12,f'{value:+.0f}' if value else '0',19,False,SOFT,'ra')
            g.line((189,yy,1800,yy),SOFT if not value else LINE,2)
        for i,name in enumerate(q.islands.AREAS):
            x0=210+231*i
            group=groups[seed,name]
            overlap=float(group[name]['overlap'])
            t(x0+93,y-172,f'{100*overlap:.0f}% shared',17,False,SOFT,'ma')
            points=[x0+10,x0+93,x0+176]
            for x,tag in zip(points,('1','0.5','0.2')):
                t(x,y+146,tag,19,True,SOFT,'ma')
            if i:
                g.line((x0-23,y-125,x0-23,y+125),LINE,1)
            for k,_,col in SERIES:
                previous=None
                for x,v in zip(points,deltas(group,name,k)):
                    if v is None:
                        previous=None
                        t(x,y+65,'×',21,True,SOFT,'mm')
                        continue
                    yi=y-round(135*v/limit)
                    if previous:
                        g.line((*previous,x,yi),col,4)
                    if k=='gentle':
                        g.ellipse((x-7,yi-7,x+7,yi+7),fill=col)
                    else:
                        g.polygon([(x,yi-9),(x+9,yi),(x,yi+9),(x-9,yi)],fill=col)
                    previous=(x,yi)
    t(43,970,'Zero indicates agreement for that class. Lines indicate the order of the trials. One history per multiplier and seed. Missing observations use ×.',20,False,INK)
    t(43,1008,'All trials combine three repairs. Shared percentages refer to the full comparison group. The 60 m grids represent 2–200 m elevations, including mapped water.',19,False,SOFT)
    t(43,1066,'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.',14,False,SOFT)
    t(43,1092,'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',14,False,SOFT)
    with target.open('xb') as f:
        img.quantize(240,dither=Image.Dither.NONE).save(f,format='PNG',optimize=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    draw(args.folder,args.out)
