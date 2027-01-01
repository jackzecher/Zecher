"""Modern observations paired on world coordinates with changing illumination."""
import numpy as np
from film import relief,sha,Image,ImageDraw,font,DARK,MUTED,PAPER,MINT,ORANGE,SIZE,D
from measure import Field
import json
def native(raw,score,sites,last):
    images={}; meta={}
    if sha(raw)!=score['stages'][-1]['sha256']:raise ValueError('snapshot mismatch')
    with np.load(raw) as a:xy=a['xy'];tri=a['tri'];z=a['f_bed'];h=a['l_H']
    original=Field(xy,tri,6400.,320,80.)(z)
    err=np.max(abs(original-last))
    if err>.001:raise ValueError(f'last bed registration error {err}')
    meta['history_vs_80m_m']=float(err)
    for title,cx,cy,extent,n in sites:
        # A display probe can sample between vertices but never moves them.
        f=Field(xy-np.array([cx,cy]),tri,19200.-extent*.5,n,extent/n)
        b=f(z).astype('f4');ice=f(h).astype('f4')
        meta[title]=dict(east=cx,north=cy,span=extent,n=n,max_m=float(b.max()),min_m=float(b.min()))
        y=b[n//2-1:n//2+1].mean(0)
        for az in (-1,1):images[title,az]=relief(b,ice,0.,D,az,extent),y
        del f
    return images,meta
def present(old,new,root,out,seed,b1,b2):
    s0,s1=[json.loads((root/f'{k}-{seed}/score.json').read_text()) for k in ('G13','F1')]
    g=s0['maturity']['gentle_60']
    sites=[('The full island',0.,0.,25600.,1280),('Interior',0.,0.,5120.,512),
           ('Lowlands',g['interior_point_E_m'],g['interior_point_N_m'],5120.,512)]
    (i1,m1),(i2,m2)=[native(r/str(seed)/'stage6.npz',s,sites,b) for r,s,b in [(old,s0,b1),(new,s1,b2)]]
    (out/f'{seed}-registration.json').write_text(json.dumps(dict(G13=m1,F1=m2),indent=2)+'\n')
    for title,cx,cy,extent,n in sites:
        for az in (-1,1):
            im=Image.new('RGB',SIZE,DARK);p=ImageDraw.Draw(im)
            def txt(x,y,t,f='body',d=20,c=PAPER,a='lm'):
                p.text((x,y),t,font=font(f,d),fill=c,anchor=a)
            txt(56,31,f'ICEFALL    /    PRESENT    /    {seed}','mono',19,MINT)
            txt(54,80,title+'   ·   '+f'{extent/1000:g} km','title',44)
            txt(1624,35,'Light from the '+('northwest' if az==-1 else 'northeast'),'title',31,PAPER,'rm')
            txt(1624,81,f'E {cx/1000:+.2f} km     N {cy/1000:+.2f} km    /    20 m mesh    /    Elevation tint','body',20,MUTED,'rm')
            sets=[(56,'G13',i1,ORANGE),(856,'F1',i2,MINT)]
            profiles=[pic[title,az][1] for x,k,pic,c in sets]
            lo=100*np.floor(min(v.min() for v in profiles)/100.)
            hi=100*np.ceil(max(v.max() for v in profiles)/100.)
            if hi-lo<100:hi=lo+100
            for (x,k,pic,c),v in zip(sets,profiles):
                txt(x,135,k,'mono',22,c)
                txt(x+65,135,'Original fracture lengths' if k=='G13' else 'Shorter fracture distribution','bold',22)
                txt(x+D,135,'W–E bed profile below','body',18,MUTED,'rm')
                im.paste(pic[title,az][0],(x,160))
                for y in (160+D//2,):
                    for u in range(x,x+D-6,17):
                        p.line((u,y+1,u+6,y+1),DARK,1);p.line((u,y,u+6,y),PAPER,1)
                k0=1000 if extent==5120 else 3000
                p.rounded_rectangle((x+18,864,x+101+k0*D/extent,912),7,DARK)
                p.line((x+30,888,x+30+k0*D/extent,888),PAPER,3)
                txt(x+42+k0*D/extent,888,f'{k0//1000} km','body',18)
                pixel=lambda z:1045.-(z-lo)/(hi-lo)*98.
                for h in [lo,hi]:
                    p.line((x,pixel(h),x+D,pixel(h)),'#254252',1)
                if lo<0 and hi>0:p.line((x,pixel(0),x+D,pixel(0)),'#407287',2)
                points=list(zip(x+D*(.5+np.arange(n))/n,pixel(v)))
                p.line(points,c,3)
                for h in (lo,hi):
                    y=pixel(h)+(12 if h==hi else -12)
                    t=f'{h:.0f} m'
                    w=font('mono',17).getlength(t)
                    p.rectangle((x,y-11,x+w+8,y+11),DARK)
                    txt(x+3,y,t,'mono',17,MUTED)
            im.save(out/f'{seed}-{title.split()[-1]}-{az}.jpg',quality=94)
            yield im
