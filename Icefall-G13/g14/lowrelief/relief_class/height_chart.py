"""Plot measured differences in the two elevation bands. Sources are the published stress table."""
import argparse
import csv
from pathlib import Path
from PIL import Image, ImageDraw

import high
from views import PAPER, INK, SOFT, LINE, RULE, label

WARM='#b74c2c'
GROUPS=(
    ('High islands',('Kagen','Secretary','Uloya','Yakushima','Rum','Moskenesoya','Resolution')),
    ('Below 70 m/km',('Arnoya',)),
    ('Initial islands',tuple(high.islands.AREAS)),
    ('Mainland',('Haast','Milford','Doubtful','Clinton')))
ALIAS={'Kagen':'Kågen','Uloya':'Uløya','Moskenesoya':'Moskenesøya','Arnoya':'Arnøya'}


def chart(folder,target):
    with (folder/'stress.csv').open() as f:
        data={(r['group'],int(r['seed']),r['reference'],r['level']):r for r in csv.DictReader(f)
              if r['minimum']=='1'}
    im=Image.new('RGB',(1760,1420),PAPER)
    draw=ImageDraw.Draw(im)
    text=lambda *a,**kw:label(draw,*a,**kw)

    def mark(x,y,low):
        if low:
            draw.ellipse((x-6,y-6,x+6,y+6),WARM)
        else:
            draw.rectangle((x-6,y-6,x+5,y+5),RULE)

    text(42,25,'How the gentle-slope gap changes with elevation',40,True)
    text(44,87,'Percentage of matched centres below 8° in the model minus the reference, in percentage points. Farther right means more gentle terrain.',22,False,SOFT)
    mark(52,153,True)
    text(71,136,'2 to under 20 m',22,True)
    mark(346,153,False)
    text(365,136,'120 to 200 m',22,True)
    text(645,137,'Bars show sensitivity to a 4 m change in opposite-neighbour height differences on the reference.',20,False,SOFT)
    for i,title in enumerate(('F1   /   fracture change','Three repairs   /   original soil rate')):
        left=249+740*i
        draw.line((left,225,left+710,225),INK,2)
        text(left+355,181,title,25,True,INK,'ma')
    rows={}
    cursor=291
    for title,names in GROUPS:
        text(44,cursor,title,21,True,RULE)
        draw.line((237,cursor+16,1708,cursor+16),LINE,1)
        cursor+=49
        for name in names:
            rows[name]=cursor
            text(43,cursor-15,ALIAS.get(name,name),21,name=='Yakushima')
            cursor+=39
        cursor-=7
    for i,group in enumerate(('local','triple')):
        for j,seed in enumerate(high.s.SEEDS):
            left=263+740*i+368*j
            text(left+156,231,'Seed '+str(seed),21,True,INK,'ma')
            def coord(f):
                high.s.verify(-.601<=f<=.901,'unexpected axis extent')
                return round(left+(f+.6)*207)
            for v in (-60,-30,0,30,60,90):
                x=coord(v/100.)
                text(x,267,'0' if not v else f'{v:+}'.replace('-','−'),17,True,SOFT,'ma')
                draw.line((x,307,x,rows['Clinton']-18),'#88979a' if v==0 else '#e2e6e0',2 if v==0 else 1)
            for name,y in rows.items():
                for level in ('0','3'):
                    r=data.pop((group,seed,name,level))
                    if float(r['weight'])==0:
                        if level=='0':
                            text(left+156,y-14,'No shared terrain',18,False,SOFT,'ma')
                        continue
                    py=y+(-7 if level=='0' else 7)
                    a,b,t=(coord(float(r['model'])-float(r[key]))
                           for key in ('ref_max','ref_min','measured'))
                    draw.line((a,py,b,py),WARM if level=='0' else RULE,3)
                    mark(t,py,level=='0')
    high.s.verify(not data,'unplotted data')
    y=rows['Clinton']+36
    text(42,y,'The two model families use separate matches on a 60 m grid. Each shared setting has at least one centre in every field. Only two development seeds are shown.',19,False,SOFT)
    text(42,y+29,'The bars hold terrain classification fixed and cannot account for canopy or shoreline error. They are sensitivity bounds. The high group uses summit height / √area > 70 m per km.',18,False,SOFT)
    note=(high.HERE/'PLAN.md').read_text().strip().splitlines()[-2:]
    for k,line in enumerate(note):
        text(42,y+76+22*k,line,14,False,SOFT)
    high.s.verify(y+120<im.height,'clipped credits')
    with target.open('xb') as f:
        im.crop((0,0,im.width,y+130)).quantize(128,dither=Image.Dither.NONE).save(
            f,format='PNG',optimize=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('tables',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    chart(args.tables,args.output)
