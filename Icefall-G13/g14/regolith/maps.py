"""Barycentric area maps of observed terminal stocks. No image enters a solver."""
from pathlib import Path

from terminal import args, inputs, surface, used
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SITE = {281115:718607,321492:598362}
STOCK = ('#303740','#a46648','#dbb589','#f6e3b1','#88c5b3','#2d897d','#0a5055')
GRADE = ('#eff5f7','#c6dce5','#87aebb','#56748d','#192e48')
PITCH = 248
PERIOD = 800.


def text(d,xy,value,size=14,dark='#1d3039',bold=False,anchor=None):
    font = ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    d.text(xy,value,fill=dark,font=font,anchor=anchor)


def panel(corners,idx,color):
    img = Image.new('RGB',(PITCH,PITCH),'#e7e8e4')
    d = ImageDraw.Draw(img)
    for k,polygon in enumerate(corners):
        d.polygon(list(map(tuple,polygon)),fill=color[idx[k]])
    c = PITCH//2
    # Tick marks in the margins leave the centre unobscured.
    for i in (0,PITCH-1):
        edge = 6 if not i else PITCH-7
        for a,b in (((i,c),(edge,c)),((c,i),(c,edge))):
            d.line([a,b],fill='white',width=4)
            d.line([a,b],fill='black',width=2)
    return img


def pieces(m,tri,centre):
    xy = m.xy[tri]-m.xy[centre]
    corners = np.stack([xy,.5*(xy+np.roll(xy,-1,axis=1)),
                       np.repeat(xy.mean(1,keepdims=True),3,axis=1),
                       .5*(xy+np.roll(xy,1,axis=1))],axis=2).reshape(-1,4,2)
    pixels = np.rint(corners*np.array([1.,-1.])*PITCH/PERIOD+PITCH/2.).astype(int)
    return pixels,tri.ravel()


def main(release,succession,work,seed):
    m = surface(release,succession,work,seed)
    assert m.identity and m.entire_ledger
    centres = (SITE[seed],m.samples['barer'],m.samples['vegetated'])
    with np.load(release/str(seed)/'stage6.npz') as z:
        tri = z['tri']
    depth = [inputs(m,key)['sed'] for key in ('creep','repose','spread')]+[m.s]
    img = Image.new('RGB',(5*(PITCH+8)+40,3*(PITCH+38)+160),'#fbfaf6')
    d = ImageDraw.Draw(img)
    text(d,(24,13),f'{seed}    Loose material on the native mesh',24,bold=True)
    text(d,(24,49),'Final 400 years. The same 800 m square runs across each row. North at top. Edge ticks mark the centre.',16)
    for col,name in enumerate(('Final local grade','Before production','Before repose','Before spreading','After spreading')):
        text(d,(24+(PITCH+8)*col,84),name,bold=True,size=16)
    for index,key in enumerate(('V1 area draw','First bare-centre ID','First covered-centre ID')):
        centre = centres[index]
        y = 110+index*(PITCH+38)
        close = (np.max(abs(m.xy-m.xy[centre]),axis=1)<.7*PERIOD)
        t = tri[np.any(close[tri],axis=1)]
        polygons,nodes = pieces(m,t,centre)
        xy = m.xy[t]
        # Triangle-plane grades are geometric context. The solver uses edges.
        delta = xy[:,1:]-xy[:,:1]
        dh = m.h[t[:,1:]]-m.h[t[:,:1]]
        g = np.linalg.solve(delta,dh[...,None])[...,0]
        slope = np.rad2deg(np.arctan(np.linalg.norm(g,axis=1)))
        ids = np.repeat(np.searchsorted([15.,25.,35.,45.],slope),3)
        img.paste(panel(polygons,ids,GRADE),(24,y))
        for col,h in enumerate(depth,1):
            ids = np.searchsorted([0.,.03,.15,.5,1.,3.],h[nodes])
            img.paste(panel(polygons,ids,STOCK),(24+(PITCH+8)*col,y))
        text(d,(24,y+PITCH+4),f'{key}   {centre}     Height {m.h[centre]:.1f} m    Final centre stock {m.s[centre]:.3f} m',15)
    y = img.height-34
    for j,b in enumerate(('≤15°','≤25°','≤35°','≤45°','>45°')):
        x = 24+j*65
        d.rectangle((x,y,x+14,y+14),fill=GRADE[j])
        text(d,(x+18,y-1),b,13)
    text(d,(378,y-1),'Stock, m',14,bold=True)
    for j,b in enumerate(('0','≤0.03','≤0.15','≤0.5','≤1','≤3','>3')):
        x = 465+j*118
        d.rectangle((x,y,x+18,y+14),fill=STOCK[j])
        text(d,(x+24,y-1),b,14)
    path = m.folder/'terminal.png'
    img.quantize(colors=64,dither=Image.Dither.NONE).save(path,optimize=True)
    assert path.stat().st_size<185000
    print(seed,centres,path,path.stat().st_size,used())


if __name__=='__main__':
    main(**vars(args().parse_args()))

