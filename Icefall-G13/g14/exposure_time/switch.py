"""Frozen end-stage mesh. One third of each plotted triangle belongs to each node."""
from argparse import ArgumentParser

from charts import new, label,save,data,INK,SOFT
from pathlib import Path
import numpy as np

import batch
from frozen import load
from early import SEEDS,ROOT,check
from PIL import Image,ImageDraw

# Disconnected throughout, variable, connected throughout then lost, and endpoint ocean.
PALETTE=('#b0c8a8','#ffcf61','#e3653b','#123f58')
WINDOW=(-2725000,-2700000)


def map_image(xy,tri,code,width=744):
    n=width*2
    raster=Image.new('RGB',(n,n),PALETTE[3])
    p=ImageDraw.Draw(raster)
    xy=xy*[n/38400.,-n/38400.]+[0.,n]
    include=(code[tri]!=3).any(1)
    v=xy[tri[include]]
    poly=np.stack([v,(v+np.roll(v,1,1))*.5,
                   np.repeat(v.mean(1)[:,None,:],3,axis=1),
                   (v+np.roll(v,-1,1))*.5],axis=2).reshape(-1,8)
    for shape,k in zip(np.rint(poly).astype(int).tolist(),code[tri[include]].ravel(),strict=True):
        p.polygon(shape,PALETTE[k])
    return raster.resize((width,width),Image.Resampling.BOX)


def draw(out,g13):
    img,p=new('The 59 m jump at the end of stage 1',
        'G13   /   Final bed and ice held fixed over the preceding 25,000 years   /   Model sea falls from −19.01 to −78.11 m at the endpoint',
        'Areas use native node weights. Colors show paths to the model rim on a frozen mesh. The historical shoreline remains unknown.',1170)
    legend=('Never connected','Part of the interval','Full interval until jump','Still connected')
    for x,i in zip((55,417,825,1310),range(4)):
        p.rectangle((x,167,x+28,194),PALETTE[i])
        label(p,x+42,168,legend[i],21,INK,True)
    with batch.compiled() as lib:
        for seed,x in zip(SEEDS,(55,870)):
            area,_,gate,nonmarine=load(seed,g13)
            dur=batch.totals(lib,*WINDOW,gate).years
            check(np.all(dur[~nonmarine]==25000.),'endpoint subset')
            code=np.select((~nonmarine,dur==25000.,dur>0),(3,2,1),0)
            with np.load(g13/str(seed)/'stage1.npz',allow_pickle=False) as mesh:
                panel=map_image(mesh['xy'],mesh['tri'],code)
            img.paste(panel,(x,225))
            p.line((x+35,915,x+132,915),'white',3)
            label(p,x+35,927,'5 km',17,'white',True)
            label(p,x+702,247,'N ↑',17,'white',True,'ra')
            label(p,x,985,f'{seed}   /   {area[nonmarine].sum():.1f} km² outside the sea after the jump',22,INK,True)
            full=area[code==2].sum()
            variable=area[code==1].sum()
            r,=data(out,'frozen',seed=seed,kind='rim',subset='nonmarine',split=1,t0=WINDOW[0])
            check(abs(float(r['full_km2'])-full)<1e-6
                  and abs(float(r['any_km2'])-full-variable)<1e-6,'plot classes')
            label(p,x,1031,f'{full:.1f} km² connected throughout and {variable:.1f} km² intermittently.',20,SOFT)
    save(img,out,'switch')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--g13',type=Path,default=ROOT/'release')
    draw(**vars(p.parse_args()))
