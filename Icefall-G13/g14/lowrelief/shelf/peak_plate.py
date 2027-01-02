"""Plot every selected extreme and its counterpart on the same geographic footprint."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

from verify import HERE,SEEDS,ARMS,records
sys.path.insert(0,str(HERE.parent))
from views import PAPER, INK, SOFT, LINE, RULE, label

RUST='#ac4325'
COLOR={'G13':RULE, 'F1':RUST}
ICE='#76a6bf'


def plot(root):
    img=Image.new('RGB',(1670,1230),PAPER)
    p=ImageDraw.Draw(img)
    label(p,55,33,'Extreme stock gains during deglaciation',39,True)
    label(p,55,93,'Each column selects the largest 22 kyr gain in loose cover by band. Both histories use that same footprint.',24)
    label(p,55,144,'●  G13 bed',20,True,RULE)
    label(p,254,144,'■  F1 bed',20,True,RUST)
    label(p,448,144,'│  Range of bed samples',20,True,SOFT)
    label(p,792,144,'▮  Ice over 5 m, share in selecting run',20,True,SOFT)
    label(p,1584,144,'Heights in m',20,False,SOFT,'ra')
    p.line((56,192,1610,192),INK,2)
    rows=records(root/'peaks.csv')
    for index,(seed,arm) in enumerate((str(s),a) for s in SEEDS for a in ARMS):
        left=116+382*index
        cx=left+166
        label(p,cx,215,seed+'  /  '+arm+' site',23,True,COLOR[arm],'ma')
        xx=lambda t:round(left+332*(int(t)+22000)/22000)
        for j,(lev,band,low,high,ticks) in enumerate((
            ('0','2 to <20 m   /   original selection',-130.,80.,(-100,-50,0,50)),
            ('3','120 to 200 m   /   integrated bed',-130.,510.,(-100,0,100,200,300,400,500)))):
            y=310+j*407
            yy=lambda z:round(y+243*(high-float(z))/(high-low))
            if index==0:
                label(p,55,y-44,band,21,True,SOFT)
            for m in ticks:
                p.line((left,yy(m),left+332,yy(m)),SOFT if m==0 else LINE,1)
                if index==0:
                    label(p,95,yy(m),str(m),17,False,SOFT,'rm')
            data=[r for r in rows if r['seed']==seed and r['selected']==arm and r['level']==lev]
            selected=[u for u in data if u['arm']==arm]
            p.rectangle((left,y+253,left+332,y+274),'#e6eeef')
            for row in selected:
                x=xx(row['year'])
                if float(row['ice'])>0:
                    h=round(21*float(row['ice']))
                    p.rectangle((x-4,y+274-h,x+4,y+274),ICE)
            for row in data:
                x=xx(row['year'])
                col=COLOR[row['arm']]
                p.line((x,yy(row['min_m']),x,yy(row['max_m'])),col,1)
                z=yy(row['bed_m'])
                if row['arm']=='G13':
                    p.ellipse((x-3,z-3,x+3,z+3),col)
                else:
                    p.rectangle((x-3,z-3,x+3,z+3),col)
            for date in (-22000,-14000,-6800,0):
                label(p,xx(date)+(11 if date==-22000 else -7 if date==0 else 0),y+286, f'{-date:,}' if date else 'Now',15,False,SOFT,'ma')
            peak=max(float(b['bed_m'])-float(a['bed_m']) for a,b in zip(selected,selected[1:]))
            label(p,cx,y+319,f'Peak rise   +{peak:.1f} m',20,True,COLOR[arm],'ma')
    p.line((56,1091,1610,1091),INK,2)
    label(p,55,1111,'Time in years before present. Peak rise is the largest change between saved dates for the selecting run.',20)
    label(p,55,1147,'Dots and squares show means over one to four 80 m samples. The blue strip shows the ice-covered share at each date.',20)
    label(p,55,1183,'Scales differ by row. These deliberately extreme sites cannot estimate the frequency or cause of rapid bed changes.',20)
    with (root/'peaks.png').open('xb') as f:
        img.quantize(colors=96).save(f,format='PNG',optimize=True)


if __name__=='__main__':
    plot(Path(sys.argv[1]))
