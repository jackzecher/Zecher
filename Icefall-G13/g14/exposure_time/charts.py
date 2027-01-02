"""Data plates for the prescribed forcing, archived masks and conditional integrals."""
import csv
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

from forcing import sea
from early import parts,SEEDS,FACTORS

PAPER,INK,SOFT,LINE='#f9f8f1','#142b34','#41606b','#ccd7d7'
TEAL,RED,PLUM,BLUE='#08747c','#b54227','#784783','#3e6998'
TICKS=(RED,PLUM,BLUE)


def label(p,x,y,text,size=20,color=INK,bold=False,align='la'):
    face='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
    p.text((x,y),text,font=ImageFont.truetype(face,size),fill=color,anchor=align)


def new(title,desc,footer,h=1050):
    img=Image.new('RGB',(1670,h),PAPER)
    p=ImageDraw.Draw(img)
    label(p,55,31,title,39,INK,True)
    label(p,56,92,desc,23,SOFT)
    p.line((55,141,1615,141),INK,2)
    p.line((55,h-72,1615,h-72),INK,2)
    label(p,56,h-52,footer,20,SOFT)
    return img,p


def data(root,key,**match):
    with (root/(key+'.csv')).open() as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in match.items())]


def save(img,root,key):
    with (root/(key+'.png')).open('xb') as f:
        img.quantize(colors=64).save(f,format='PNG',optimize=True)


def ticks(p,x,y,values,l,r,formatter):
    for v in values:
        pos=y(v)
        p.line((l,pos,r,pos),LINE,1)
        label(p,x,pos,formatter(v),17,SOFT,False,'rm')


def timing(root,dest):
    a,b=-11000000,-10600000
    img,p=new('A close total can conceal a mistimed coast',
        'G13   /   Model sea above a fixed elevation   /   First 400 kyr shown in time order, then the full 8.30 Myr of stage 1',
        'Local sea threshold only. Misclassified time counts both missed and falsely assigned years, even if their totals cancel.',1100)
    label(p,55,161,'Sea level, m',22,INK,True)
    label(p,815,161,'Prescribed curve',21,TEAL,True)
    label(p,1145,161,'Held at 25 kyr right endpoints',21,RED,True)
    X=lambda t:round(290+1300*(t-a)/(b-a))
    Y=lambda z:round(206+204*(10-z)/32)
    ticks(p,263,Y,(-20,-10,0,10),290,1590,lambda z:f'{z:g}')
    for i in range(17):
        x=X(a+i*25000)
        p.line((x,205,x,571),LINE,1)
        if i%2==0:
            label(p,x,583,str(i*25),17,SOFT,False,'ma')
    p.line((290,Y(0),1590,Y(0)),SOFT,1)
    for u,v in parts(a,b,16):
        y=Y(sea(v))
        p.line((X(u),y,X(v),y),RED,3)
        p.rectangle((X(v)-3,y-3,X(v)+3,y+3),RED)
    p.line([(X(t),Y(sea(t))) for t in range(a,b+1,200)],TEAL,3)
    for j,(n,tag,col) in enumerate(zip((0,1,2,4),
             ('Integrated > 0 m','25 kyr steps','12.5 kyr steps','6.25 kyr steps'),(TEAL,*TICKS))):
        y=433+36*j
        label(p,56,y+12,tag,18,col,True,'lm')
        p.rectangle((290,y,1590,y+24),'#dae5e4')
        spans=[(float(r['start']),float(r['end'])) for r in data(root,'events',stage=1)] if not n else [
            (u,v) for u,v in parts(a,b,n*16) if sea(v)>0]
        for l,r in spans:
            if l<b and r>a:
                p.rectangle((X(max(a,l)),y,X(min(b,r)),y+24),col)
    label(p,940,609,'Thousand years from the start of stage 1',19,SOFT,False,'ma')
    p.line((55,654,1615,654),LINE,2)
    label(p,55,676,'Time classified incorrectly by elevation',23,INK,True)
    label(p,930,676,'At 0 m across all 332 windows',23,INK,True)
    X=lambda z:round(123+695*(z+24)/36)
    Y=lambda f:round(740+195*(1-f/.6))
    ticks(p,111,Y,(0,.2,.4,.6),123,818,lambda z:f'{z:.0%}')
    for z in range(-24,13,6):
        label(p,X(z),949,str(z),17,SOFT,False,'ma')
        p.line((X(z),740,X(z),935),SOFT if z==0 else LINE,1)
    label(p,470,978,'Bed elevation, m',18,SOFT,False,'ma')
    for x,head in zip((930,1183,1383,1580),('Step','Total wet','Missed','False')):
        label(p,x,743,head,20,SOFT,True,'la' if x==930 else 'ra')
    for j,(n,col) in enumerate(zip(FACTORS,TICKS)):
        rows=data(root,'summary',stage=1,split=n,mm_per_y=0)
        curve=[]
        for r in rows:
            f=(float(r['missed_y'])+float(r['false_y']))/float(r['dt'])
            curve.append((X(float(r['z_mid'])),Y(f)))
        p.line(curve,col,4)
        r,=[r for r in rows if r['z_mid']=='0']
        y=794+50*j
        label(p,930,y,f'{25/n:g} kyr',22,col,True)
        for x,k in zip((1183,1383,1580),('sample_y','missed_y','false_y')):
            label(p,x,y,f'{float(r[k])/1e6:.3f}',22,INK,False,'ra')
    label(p,930,958,'Million years. Integrated wet duration is 2.694 Myr.',19,SOFT)
    save(img,dest,'timing')


def pulse(root,dest):
    a,b=-130000,-119500
    dates=[a,-124750,b]
    img,p=new('A single high snapshot hides a longer pulse',
        'G13   /   10,500 years   /   Present gentle ground from 2 to below 20 m   /   Time runs from left to right',
        'Connectivity requires a simultaneous open path to an 80 m frame edge. Time between snapshots depends on assumed bed and ice paths.',1100)
    X=lambda t:round(145+815*(t-a)/(b-a))
    Y=lambda v:round(217+225*(5-v)/30.)
    label(p,55,165,'Sea level, m',23,INK,True)
    label(p,393,165,'Prescribed',19,TEAL,True)
    label(p,610,165,'Outer points joined',19,RED,True)
    ticks(p,122,Y,(-25,-15,-5,5),145,960,lambda z:str(z))
    for d in dates:
        x=X(d)
        p.line((x,215,x,450),SOFT,1)
        p.line((x,588,x,852),SOFT,1)
    p.line([(X(t),Y(sea(t))) for t in (a,-128000,-122000,b)],TEAL,4)
    p.line((X(a),Y(sea(a)),X(b),Y(sea(b))),RED,3)
    for t in dates:
        x,y=X(t),Y(sea(t))
        p.ellipse((x-6,y-6,x+6,y+6),TEAL)
    label(p,1025,168,'124,750 years ago',23,INK,True)
    label(p,1025,220,'The middle snapshot records +4.08 m.',22,TEAL,True)
    label(p,1025,262,'Connecting only the outer observations',21)
    label(p,1025,295,'would give −14.49 m at the same date.',21)
    label(p,1025,353,'The imposed peak is +5 m, 2,750 years',21)
    label(p,1025,386,'after the middle observation.',21)
    p.line((55,475,1615,475),LINE,2)
    label(p,55,499,'Share connected to the sea',23,INK,True)
    label(p,486,499,'281115',21,TEAL,True)
    label(p,656,499,'321492',21,PLUM,True)
    y2=lambda f:round(849-260*f/.8)
    ticks(p,122,y2,(0,.2,.4,.6,.8),145,960,lambda x:f'{x:.0%}')
    for s,col in zip(SEEDS,(TEAL,PLUM)):
        pts=data(root,'trace',seed=s)
        for r in pts:
            x,y=X(float(r['year'])),y2(float(r['open_area']))
            p.ellipse((x-3,y-3,x+3,y+3),col)
        for r in data(root,'dates',seed=s,band='near'):
            t=int(r['t'])
            if t in dates:
                x,y=X(t),y2(float(r['ocean']))
                size=8 if s==SEEDS[0] else 5
                p.rectangle((x-size,y-size,x+size,y+size),outline=col,width=2)
    for t in (a,-128000,-124750,-122000,b):
        label(p,X(t),871,f'{-t:,}',17,SOFT,False,'ma')
    label(p,547,907,'Years before present',18,SOFT,False,'ma')
    label(p,55,959,'Squares show the three saved dates. Dots sample the interpolated paths.',20,SOFT)
    label(p,1025,499,'Mean connected years over the full area',22,INK,True)
    for x,s,col in zip((1422,1590),SEEDS,(TEAL,PLUM)):
        label(p,x,557,str(s),20,col,True,'ra')
        base,=data(root,'connection',seed=s,variant='eight',band='near')
        bridge,=data(root,'connection',seed=s,variant='bridge',band='near')
        for i,(tag,v) in enumerate(zip(('Integrated path','Snapshot steps','Model steps','Middle bed omitted'),
                                      (base['y'],base['archive_y'],base['clock_y'],bridge['y']))):
            y=613+62*i
            if s==SEEDS[0]:
                label(p,1025,y,tag,20,INK,i==0)
            label(p,x,y,f'{float(v):,.0f}',21,INK,i==0,'ra')
    label(p,1025,870,'The last row retains the prescribed sea',20,SOFT)
    label(p,1025,906,'and interpolates bed and ice between',20,SOFT)
    label(p,1025,942,'the two outer dates.',20,SOFT)
    save(img,dest,'pulse')


if __name__=='__main__':
    root=Path(sys.argv[1])
    dest=Path(sys.argv[2]) if len(sys.argv)>2 else root
    timing(root,dest)
    pulse(root,dest)
