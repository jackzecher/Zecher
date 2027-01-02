"""Water-stage sensitivity on the same 80 m sample points."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw

from verify import HERE, ARMS, SEEDS, records
sys.path.insert(0,str(HERE.parent))
from views import label, PAPER, INK, SOFT, LINE, RULE

RUST='#b34e2e'


def draw_panel(folder):
    rows=records(folder/'ponds.csv')
    image=Image.new('RGB',(1410,820),PAPER)
    g=ImageDraw.Draw(image)
    label(g,46,24,'Refreshing water levels changes apparent pond area',35,True)
    label(g,48,83,'Fraction above 5 cm outside thick ice and ocean, on today’s gentle footprints',23,False,SOFT)
    label(g,48,129,'□  Archived residual',21,True,RUST)
    label(g,361,129,'●  Same lattice after refreshing water levels',21,True,RULE)
    g.line((44,184,1366,184),INK,2)
    for j,(yr,title) in enumerate((('-22000','22,000 years ago'),('0','Today'))):
        x=244+574*j
        label(g,x,209,title,24,True)
        for p in range(0,41,10):
            q=x+p*12
            label(g,q,260,str(p)+'%',16,False,SOFT,'ma')
            g.line((q,288,q,693),LINE,1)
        for i,(seed,arm) in enumerate((s,a) for s in SEEDS for a in ARMS):
            for k,(lev,desc) in enumerate((('0','2–<20 m'),('3','120–200 m'))):
                y=311+102*i+38*k
                if j==0:
                    if k==0:
                        label(g,48,y,str(seed),18,True,INK,'lm')
                    else:
                        label(g,48,y,arm,18,True,SOFT,'lm')
                    label(g,216,y,desc,16,False,SOFT,'rm')
                r,=[a for a in rows if (a['arm'],a['seed'],a['year'],a['level'],a['grade'])==
                                      (arm,str(seed),yr,lev,'gentle')]
                a,b=(round(x+float(r[key])*1200) for key in ('archived','refreshed'))
                g.line((a,y,b,y),'#8ba6a5',3)
                g.rectangle((a-6,y-6,a+6,y+6),outline=RUST,width=3)
                g.ellipse((b-5,y-5,b+5,y+5),fill=RULE)
            if i<3:
                g.line((48,381+102*i,1366,381+102*i),LINE,1)
    g.line((44,722,1366,722),LINE,2)
    label(g,48,740,'The residual combines levels routed before erosion and deposition with bed elevations after those changes.',19)
    label(g,48,773,'The refreshed levels also omit ice of 5 m or less when routing. Neither signal measures pond residence time.',19)
    with (folder/'pond.png').open('xb') as f:
        image.quantize(colors=128).save(f,format='PNG',optimize=True)


if __name__=='__main__':
    draw_panel(Path(sys.argv[1]))
