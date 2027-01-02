"""Paired former shores with fixed scales. The raster is an 80 m archive."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy.ndimage import zoom
BG='#f3f3ed'
INK='#14343b'
LITE='#486267'
FONTS='/usr/share/fonts/truetype/dejavu/DejaVu'

def scale(x,bins,colors):
    rgb=np.array([list(bytes.fromhex(t)) for t in colors])
    return np.stack([np.interp(x,bins,a) for a in rgb.T],axis=-1)

def main(src,out):
    page=Image.new('RGB',(1310,970),BG)
    draw=ImageDraw.Draw(page)
    def write(x,y,t,size=18,style='Sans',color=INK):
        draw.text((x,y),str(t),font=ImageFont.truetype(FONTS+style+'.ttf',size),fill=color)
    colors=['174c6a','459b9d','d7dcad','e1a84f','aa4438']
    bins=[0,.10,.20,.30,.40]
    write(38,24,'ICEFALL     /     PRESCRIBED MOTION      +      FORMER SHORELINES',15,'Sans-Bold',LITE)
    write(36,52,'Where the sea met the island 124,750 years ago',36,'Serif')
    write(38,110,'Colour gives mean rock uplift since that date. White traces the old shore. Relief and the sea show the present.',19)
    for k,s in enumerate([281115,321492]):
        l=38+635*k;top=198
        info=json.loads((src/f'{s}.json').read_text())['snapshots'][1]
        with np.load(src/f'{s}-map.npz') as f:z,r,sites=f['now'],f['rate'],f['sites']
        assert z.shape==(320,320) and info['t_yr']==-124750
        dy,dx=np.gradient(z,80.)
        shade=(1+.75*dx-.6*dy)/np.sqrt(1+dx*dx+dy*dy)
        light=np.clip(.43+.54*shade,.32,1.19)
        surf=scale(r,bins,colors)*light[:,:,None]
        rgb=np.where((z<0.)[:,:,None],[14,37,51],surf)
        image=Image.fromarray(np.uint8(np.clip(rgb,0,255))[::-1]).resize((600,600),Image.Resampling.BICUBIC)
        page.paste(image,(l,top))
        for i,j in sites.T:
            x=l+(j+.5)*600/320
            y=top+600-(i+.5)*600/320
            draw.ellipse((x-1.35,y-1.35,x+1.35,y+1.35),fill='#fffcf2')
        draw.line((l+22,top+569,l+22+4*600/25.6,top+569),fill='white',width=4)
        write(l+22,top+539,'4 km',17,'Sans','white')
        write(l+558,top+18,'N',18,'Sans-Bold','white')
        write(l,156,'Island '+str(s),22,'Sans-Bold')
        write(l+246,160,'Median along shore   %.3f mm / yr'%info['coast_mm_yr']['median'],18,'Sans',LITE)
        write(l,816,'Low terrain   %.3f     /     High terrain   %.3f mm per year'%(info['low_mm_yr']['median'],info['high_mm_yr']['median']),18,'Sans')
    write(38,877,'Mean uplift in mm per year',18,'Sans-Bold')
    bar=Image.fromarray(np.uint8(scale(np.linspace(0,.4,465)[None,:],bins,colors))).resize((465,18))
    page.paste(bar,(360,882))
    for j,b in enumerate(['≤ 0','0.10','0.20','0.30','≥ 0.40']):write(345+j*116,908,b,16)
    write(895,876,'Low and high are present elevations',17,'Sans',LITE)
    write(895,903,'of 2–60 m and 200–600 m.',17,'Sans',LITE)
    page.save(out,quality=88,subsampling=2,optimize=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

