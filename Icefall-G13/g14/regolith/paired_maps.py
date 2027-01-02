"""Incoming matched surfaces and the independent restored-rule control."""
from terminal import args, surface, inputs
from follow_check import paired
from maps import pieces, text, panel, SITE, STOCK, PITCH, PERIOD
from PIL import Image, ImageDraw
import numpy as np


def main(release,succession,work,seed):
    m = surface(release,succession,work,seed)
    z,h,zz,hh,x,soil,_,_,_ = paired(release,work,m)
    prior = inputs(m,'spread')['sed']
    centres = (SITE[seed],m.samples['barer'],m.samples['vegetated'])
    with np.load(release/str(seed)/'stage6.npz') as f:
        tri = f['tri']
    stocks = prior,m.s,x['sed'],h,hh
    img = Image.new('RGB',(5*(PITCH+8)+52,3*(PITCH+38)+158),'#fbfaf6')
    d = ImageDraw.Draw(img)
    text(d,(24,10),f'{seed}   A closing call on two different histories',24,bold=True)
    text(d,(24,45),'Left two columns use released terrain. Right three use the new run. Each row spans the same 800 m square with north at top.',15)
    labels = ('G13 before spread','G13 after spread','New run before spread','New run after spread','Old rule restored once')
    for col,name in enumerate(labels):
        pos = 24+(PITCH+8)*col+(12 if col>=2 else 0)
        text(d,(pos,81),name,16,bold=True)
    for index,centre in enumerate(centres):
        y = 108+index*(PITCH+38)
        close = np.max(abs(m.xy-m.xy[centre]),axis=1)<.7*PERIOD
        t = tri[np.any(close[tri],axis=1)]
        polygons,nodes = pieces(m,t,centre)
        for col,stock in enumerate(stocks):
            ids = np.searchsorted([0.,.03,.15,.5,1.,3.],stock[nodes])
            pos = 24+(PITCH+8)*col+(12 if col>=2 else 0)
            img.paste(panel(polygons,ids,STOCK),(pos,y))
        label = ('V1 area draw','Original bare centre','Original covered centre')[index]
        text(d,(24,y+PITCH+4),f'{label}    {centre}      G13 {m.h[centre]:.1f} m     New run {z[centre]:.1f} m',15)
    y = img.height-34
    text(d,(24,y-1),'Mobile depth, m',14,bold=True)
    for j,b in enumerate(('0','≤0.03','≤0.15','≤0.5','≤1','≤3','>3')):
        x = 195+j*150
        d.rectangle((x,y,x+18,y+14),fill=STOCK[j])
        text(d,(x+24,y-1),b,14)
    path = work/'paired'/str(seed)/'comparison.png'
    img.quantize(colors=64,dither=Image.Dither.NONE).save(path,optimize=True)
    assert path.stat().st_size<185000
    print(seed,path,path.stat().st_size)


if __name__=='__main__':
    main(**vars(args().parse_args()))

