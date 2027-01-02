"""Plot the controlled step-237 interpolation without drawing across a branch jump."""
from pathlib import Path
import sys,csv,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
DARK='#102d33'
WARM='#af4529'
COOL='#007977'
MUTED='#49676d'
def main(src):
    rows=list(csv.DictReader((src/'swaps.csv').open()))
    data=json.loads((src/'replay.json').read_text())
    sep=[r for r in rows if r['variant']=='boundary']
    assert len(sep)==2 and all(r['code']=='C6' for r in sep)
    delta=(data['changes']['sed']['y']-data['changes']['sed']['x'])*1000.
    page=Image.new('RGB',(1240,790),'#f6f5ef')
    brush=ImageDraw.Draw(page)
    def txt(p,s,size=19,colour=DARK,style='Sans',anchor='lt'):
        fn=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVu'+style+'.ttf',size)
        brush.text(p,s,font=fn,fill=colour,anchor=anchor)
    txt((55,40),'ICEFALL     /     SEED 281115      +      ADVANCE 237      +      VERTEX 10120',16,MUTED,'Sans-Bold')
    txt((55,88),'A millimetre at the soil–rock contact',38,DARK,'Serif')
    txt((55,153),'Interpolate the two recorded inputs. Run the same river calculation at each point.',20,MUTED)
    for j,(tag,color,name,low,high,step) in enumerate([
            ('C6',WARM,'Original contact',45.60,46.,.10),('C7',COOL,'Integrated work',45.942,45.9435,.0005)]):
        left=156+j*590
        x=lambda f:round(left+435*float(f))
        y=lambda d:round(601-318*(float(d)-low)/(high-low))
        txt((left,208),name,23,color,'Sans-Bold')
        txt((left,244),'Final bed elevation, m',17,MUTED)
        for v in np.arange(low,high+step*.5,step):
            brush.line((left,y(v),x(1),y(v)),fill='#c3d1cc',width=2)
            txt((left-14,y(v)),format(v,'.2f' if j==0 else '.4f'),17,MUTED,anchor='rm')
        for v in np.linspace(0.,1.,5):
            txt((x(v),620),'%.0f%%'%(v*100),17,MUTED,anchor='mt')
        points=[r for r in rows if r['code']==tag and r['variant'] in ('all','boundary')]
        prev=None
        for r in sorted(points,key=lambda w:float(w['fraction'])):
            a,b=x(r['fraction']),y(r['bed'])
            if prev and prev[-1]==r['rock']:brush.line((*prev[:2],a,b),fill=color,width=3)
            brush.ellipse((a-3,b-3,a+3,b+3),fill=color)
            prev=a,b,r['rock']
        if j==0:
            a=x(sep[0]['fraction'])
            for b in range(y(sep[1]['bed'])+7,y(sep[0]['bed'])-2,12):brush.line((a,b,a,b+5),fill=color,width=2)
            txt((a-16,430),'255.56 mm',21,color,'Sans-Bold','rm')
            txt((a-16,460),'jump',17,color,'Sans','rm')
        else:txt((left+14,328),'0.992 mm span',20,color,'Sans-Bold')
    txt((54,681),'0% is the native input. 100% is the portable input. Vertical scales differ between panels.',19,DARK)
    txt((54,726),'Cover differs by %.3f mm. Exchanging that single value in isolation also changes the original branch.'%delta,18,MUTED)
    page.save(src/'jump.png',optimize=True)
if __name__=='__main__':main(Path(sys.argv[1]))

