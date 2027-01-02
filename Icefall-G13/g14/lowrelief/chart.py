"""Draw the two water-at-routing contrasts on a fixed scale. Inputs are the L1 and L1c CSVs."""
from argparse import ArgumentParser
import csv
from pathlib import Path

from PIL import Image, ImageDraw
from survey import SEEDS, verify
from views import PAPER, INK, SOFT, LINE, RULE, label

WARM='#a54325'
CASES=('Haast','Milford','Doubtful','Clinton','Stewart','Auckland','Great Barrier',
       'Arran','Mull','Skye','Flinders')


def read(folder):
    table={}
    for filename in ('water-slopes.csv','island-water-slopes.csv'):
        with (folder/filename).open() as f:
            for r in csv.DictReader(f):
                if (r['case'],r['mode'],r['minimum'])!=('native','parent','1'):
                    continue
                slot=table.setdefault((int(r['seed']),r['reference']),{})
                verify(r['field'] not in slot,'duplicate observation')
                slot[r['field']]=r
    for seed in SEEDS:
        for ref in CASES:
            items=table[seed,ref]
            verify(set(items)=={ref,'standard','rounding','water'},'missing observation')
            verify(len({r['overlap'] for r in items.values()})==1,'inconsistent support')
    return table


def chart(folder,output):
    table=read(folder)
    img=Image.new('RGB',(1740,1110),PAPER)
    g=ImageDraw.Draw(img)
    t=lambda *a,**kw:label(g,*a,**kw)

    def mark(x,y,water):
        if water:
            g.polygon(((x-9,y+6),(x+9,y+6),(x,y-10)),RULE)
        else:
            g.ellipse((x-7,y-7,x+7,y+7),PAPER,WARM,4)

    t(42,24,'The lowland comparison changes with the coast',41,True)
    t(44,90,'Differences between model and reference slope distributions, in percentage points. Smaller gaps indicate more similar slopes.',22,False,SOFT)
    for x,k,water in ((55,'Standard',False),(275,'Lake spreading requires water at routing',True)):
        mark(x,159,water)
        t(x+19,144,k,22,True)
    t(940,144,'Shared = overlap of terrain settings before reweighting',22,False,SOFT)
    for pos,key in ((281,'Mainland windows'),(533,'Island components')):
        t(43,pos,key,21,True,RULE)
    rows=[330,379,428,477,582,631,680,729,778,827,876]
    for y,ref in zip(rows,CASES):
        t(45,y-16,ref,22,ref in ('Mull','Stewart'))
        g.line((242,y+23,1695,y+23),LINE,1)
    for i,seed in enumerate(SEEDS):
        x=286+720*i
        t(x,200,str(seed),28,True)
        g.line((x+133,216,x+689,216),INK,2)
        t(x+38,247,'Shared',20,True,SOFT,'ma')
        for m,title in enumerate(('Pooled gap','Within settings')):
            x0=x+125+307*m
            t(x0+120,247,title,20,True,SOFT,'ma')
            for tick in (0,25,50):
                xp=x0+5*tick
                g.line((xp,308,xp,897),LINE,2 if tick==0 else 1)
                t(xp,279,str(tick),17,False,SOFT,'ma')
        for y,ref in zip(rows,CASES):
            r=table[seed,ref]
            n=float(r[ref]['overlap'])
            t(x+71,y-15,f'{100*n:.0f}%',20,False,SOFT,'ra')
            if not n:
                t(x+382,y-15,'No eligible lowland',20,False,SOFT,'ma')
                continue
            for m,name in enumerate(('tv','mean_tv')):
                a,b=(float(r[arm][name]) for arm in ('standard','water'))
                verify(0<=min(a,b)<=max(a,b)<=.5,'chart range')
                x0=x+125+307*m
                p,q=round(x0+500*a),round(x0+500*b)
                dy=8 if abs(q-p)<20 else 0
                g.line((p,y-dy,q,y+dy),'#72848a',3)
                mark(p,y-dy,False)
                mark(q,y+dy,True)
    t(42,920,'Each row compares 2–200 m terrain on a 60 m grid with common weights by height and surrounding relief. Both axes show total variation.',19,False,SOFT)
    t(42,953,'The pooled gap allows errors in different settings to cancel. The second measure averages their separate gaps. Full tables include the rounding control.',19,False,SOFT)
    t(42,986,'G13 runs on the review host. One lake treatment per seed. The reference is a surface model including vegetation and edited water.',19,False,SOFT)
    t(42,1038,'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.',14,False,SOFT)
    t(42,1063,'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',14,False,SOFT)
    with output.open('xb') as dst:
        img.quantize(200,dither=Image.Dither.NONE).save(dst,format='PNG',optimize=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    chart(args.folder,args.output)
