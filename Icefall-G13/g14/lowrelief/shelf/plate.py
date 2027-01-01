"""A time sample is a point. Stock increments use the fixed footprint and omit the remap."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

from verify import HERE, ARMS, SEEDS, records
sys.path.insert(0,str(HERE.parent))
from views import label, PAPER, INK, SOFT, LINE, RULE

WARM='#b24a2b'
PALE='#e5edde'


def plot(base):
    img = Image.new('RGB',(1670,1040),PAPER)
    p = ImageDraw.Draw(img)
    label(p,60,34,'One highstand dominates the apparent reach of the sea',39,True)
    label(p,62,96,'Gentle lowlands   /   Fixed 60 m cells at 2 to <20 m and below 8° today   /   Two seeds, two histories each',25,False,SOFT)
    p.line((60,148,1610,148),INK,2)
    label(p,60,175,'Share of today’s gentle area connected to the ocean',25,True)
    label(p,1040,175,'Present footprint, last 22,000 years',25,True)
    label(p,60,218,'●  Simulated sea level',20,True,RULE)
    label(p,350,218,'□  Same terrain with sea held at 0 m',20,True,WARM)
    label(p,1040,218,'Net change in loose cover',20,True,RULE)
    label(p,1422,218,'Uplift',20,True,SOFT)
    label(p,1040,252,'Mean',19,False,RULE)
    label(p,1204,252,'Median',19,False,RULE)
    label(p,1422,252,'Mean',19,False,SOFT)
    xx=lambda year: round(230+(year+140000)/140000*740)
    history=records(base/'timeline.csv')
    stock=records(base/'inventory.csv')
    for i,(seed,arm) in enumerate((s,r) for s in SEEDS for r in ARMS):
        y=280+i*149
        yy=lambda frac:round(y+117-frac*135)
        def match(v):
            return v['seed']==str(seed) and v['arm']==arm
        rows=[x for x in history if match(x)]
        data,=[x for x in stock if match(x) and x['grade']=='gentle' and x['level']=='0']
        label(p,60,y+29,str(seed),22,True)
        label(p,60,y+64,arm,20,True,SOFT)
        p.rectangle((xx(-22000),y+5,xx(0),y+117),PALE)
        for r in (0,.3,.6):
            p.line((xx(-140000),yy(r),xx(0),yy(r)),LINE,1)
            label(p,209,yy(r),f'{r:.0%}',16,False,SOFT,'rm')
        xp=xx(-124750)
        p.line((xp,y+4,xp,y+117),WARM,1)
        for row in rows:
            x=xx(int(row['year']))
            j=yy(float(row['near_fixed']))
            p.rectangle((x-3,j-3,x+3,j+3),outline=WARM,width=1)
        for row in rows:
            x=xx(int(row['year']))
            j=yy(float(row['near_sea']))
            p.ellipse((x-3,j-3,x+3,j+3),fill=RULE)
        obs,=[f for f in rows if f['year']=='-124750']
        label(p,xp+18,y+5,f"{float(obs['near_sea']):.1%}",19,True,RULE)
        for x,f,color in ((1040,'dS',RULE),(1204,'dS_med',RULE),(1422,'dU',SOFT)):
            label(p,x,y+42,f"{float(data[f]):+.3f} m",24,True,color)
        if i==1:
            p.line((60,y+139,1610,y+139),LINE,2)
    label(p,xx(-124750),261,'124,750 years ago, sea at +4.08 m',17,True,WARM,'lm')
    label(p,xx(0),261,'Last 22,000 yr',17,True,SOFT,'rm')
    for yr in (-140000,-100000,-60000,-22000,0):
        label(p,xx(yr),868,format(-yr,',') if yr else 'Now',17,False,SOFT,'mt')
    label(p,600,897,'Years before present',19,True,SOFT,'mt')
    p.line((60,945,1610,945),LINE,2)
    label(p,60,965,'Each mark measures area on the 80 m archive. Sampling intervals vary. A sole observation cannot date emergence.',20)
    label(p,60,997,'Right-hand values come from native triangles on the same footprints, excluding remapping. Net stock can hide local losses.',20)
    dest=base/'shelf.png'
    with dest.open('xb') as f:
        img.quantize(colors=128).save(f,format='PNG',optimize=True)


if __name__=='__main__':
    plot(Path(sys.argv[1]))
