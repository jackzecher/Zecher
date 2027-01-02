"""Pack paired 20 m shore grids, visible impacts and all qualifying mouths."""
from pathlib import Path
import json,base64,io,argparse,hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_propagation
HERE=Path(__file__).resolve().parent
SEEDS=(281115,321492)
def sea(z):
    b=z<=0
    e=b.copy()
    e[1:-1,1:-1]=False
    return binary_propagation(e,structure=np.ones((3,3)),mask=b)
def shade(z,wet,dim=False):
    # Height positive toward viewer, +x east and -row north.
    y,x=np.gradient(z,20.)
    intensity=np.clip((.52*x+.52*y+.68)/np.sqrt(1.+x*x+y*y),-.15,1.)
    light=.59+.61*intensity
    scale=[-250,-80,-25,-6,0,15,60,200,600,900,1500,2000]
    rgb=np.array([[7,26,44],[12,49,70],[15,80,101],[22,109,126],[50,138,142],[209,205,153],
             [169,185,134],[107,144,112],[94,116,103],[148,148,123],[225,221,207],[245,245,239]])
    if dim:
        rgb[5:]=[[128,141,128],[112,133,116],[86,111,102],[83,99,94],[109,119,111],[176,182,174],[198,204,199]]
    result=np.empty(z.shape+(3,),np.uint8)
    for i in range(3):
        c=np.where(wet,np.interp(z,scale[:5],rgb[:5,i])*(.84+.16*light),
                  np.interp(z,scale[5:],rgb[5:,i])*light)
        result[:,:,i]=np.clip(np.rint(c),0,255).astype('u1')
    return result
def rgb(data):
    z=data['z']
    a,b,c=sea(data['z0']),sea(z),sea(data['off'])
    if not np.array_equal(a,data['old']) or not np.array_equal(b,data['sea']):raise ValueError('sea changed')
    if np.any(data['sensitive']&~data['emergent']):raise ValueError('support')
    gain=data['sensitive'];independent=data['emergent']&~gain
    me=shade(z,b,True)
    me[~a&b]=[121,170,235]
    me[independent]=[251,234,192]
    me[gain]=[255,142,72]
    return {'then':shade(data['z0'],a),'now':shade(z,b),'divert':shade(data['off'],c),'trace':me}
def encoded(image):
    b=io.BytesIO();Image.fromarray(image).save(b,format='PNG')
    return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def prepare(folder,seed,root):
    cfg=folder/f'{seed}-mouths.json'
    report=json.loads(cfg.read_text())
    if report['seed']!=seed:raise ValueError('identity')
    rec=next(r for r in report['measurements'] if r['dx_m']==20)
    pix=folder/f'{seed}-maps.npz'
    with np.load(pix) as d:grid={k:d[k] for k in d.files}
    if int(grid['dx'])!=20 or grid['z'].shape!=(1280,1280):raise ValueError('width')
    if round(rec['sensitive']['km2']*1e6)!=int(grid['sensitive'].sum()*400):raise ValueError('area')
    sites=rec.pop('outlets')
    if len(sites)!=report['qualifying']:raise ValueError('missing mouth')
    raw=root/str(seed)/'stage6.npz'
    with raw.open('rb') as f:
        if report['input_sha256']!=hashlib.file_digest(f,'sha256').hexdigest():raise ValueError('source')
    with np.load(raw) as f:
        xy=f['xy']-19200.;r=f['l_rec'];q=f['l_Q']/31560000.;oc=f['l_ocean'].astype(bool)
        for site in sites:
            i=site['node']
            if site['first_sea']!=r[i] or not oc[r[i]] or oc[i] or site['q_m3s']!=q[i]:raise ValueError('outlet')
            np.testing.assert_allclose(xy[i],[site['east_m'],site['north_m']],atol=1e-8,rtol=0)
        # Centerline of current annual routing only. Suppressed on all other layers.
        ix=np.flatnonzero((q>=.03)&~oc&(f['l_mode']==0))
        paths=np.column_stack([xy[ix],xy[r[ix]],q[ix]]).round(3).tolist()
    layers=rgb(grid)
    # Recording exact 20 m samples for the measured transects, no fitted beach.
    for s in sites:
        x=int(np.floor(640+s['east_m']/20));y=int(np.floor(640-s['north_m']/20))
        if not (50<=x<1230 and 50<=y<1230):raise ValueError('insufficient context')
        s['profiles']={k:grid[k][y,x-45:x+46].astype(float).round(3).tolist() for k in ('z','z0','off')}
    return dict(seed=seed,sites=sites,paths=paths,meters=rec,images={k:encoded(v) for k,v in layers.items()}),layers

def font(size,bold=False):
    return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
def contact(info,layers,dest):
    sites=info['sites'];seed=info['seed']
    for start in range(0,len(sites),6):
        group=sites[start:start+6]
        canvas=Image.new('RGB',(1112,len(group)*208+158),'#101f29')
        pen=ImageDraw.Draw(canvas)
        def label(x,y,text,size=15,col='#ecf0ef',bold=False):
            pen.text((x,y),text,fill=col,font=font(size,bold))
        label(22,13,f"River mouths    /    {seed}     •     {start+1}–{start+len(group)} of {len(sites)}",22,bold=True)
        for j,k in enumerate(['6,800 yr ago','Present','Diverted','Land change','Outlet · annual flow']):label(22+211*j,56,k,15,'#a8c2c4',True)
        for row,s in enumerate(group):
            xx=int(np.floor(640+s['east_m']/20))
            yy=int(np.floor(640-s['north_m']/20))
            y=82+208*row
            for j,k in enumerate(['then','now','divert','trace']):
                img=Image.fromarray(layers[k][yy-50:yy+50,xx-50:xx+50]).resize((200,200),Image.Resampling.NEAREST)
                x=22+j*211;canvas.paste(img,(x,y))
                for dx,dy in [(1,0),(0,1),(-1,0),(0,-1)]:
                    line=(x+101+dx*7,y+101+dy*7,x+101+dx*16,y+101+dy*16)
                    pen.line(line,'#0e1d22',4);pen.line(line,'white',2)
                pen.rectangle((x+8,y+188,x+57,y+190),'#fffef3')
            x=866
            label(x,y+8,f"{row+start+1:02d}   /   {s['node']}",17,bold=True)
            label(x,y+37,f"{s['q_m3s']:.3f} m³/s   ·   {s['km2']:.2f} km²")
            label(x,y+68,'Nearest mouth allocation',13,'#aec0c2')
            label(x,y+85,f"{s['exclusive_m2']:,} m²",18,'#ffb173',True)
            label(x,y+119,'Touching old bank and outlet',13,'#aec0c2')
            label(x,y+138,f"{s['edge']['attached_m2']:,} m²",18,bold=True)
            label(x,y+170,'Includes shared patches',13,'#aec0c2')
        h=canvas.height
        label(22,h-61,'Orange  /  Emergence lost with diversion       Cream  /  Other emergence       Blue  /  Now connected to sea',14,'#ffcd9e')
        label(22,h-36,'White bar 500 m     ·     North up     ·     20 m cells     ·     Cross marks present outlet on all maps     ·     Equal sea level',14)
        canvas.save(dest/f'{seed}-{start//6+1}.jpg',quality=93,subsampling=0)
def build(folder,root,out,seeds):
    out.mkdir(parents=True,exist_ok=True)
    dataset=[]
    for seed in seeds:
        v,images=prepare(folder,seed,root)
        contact(v,images,out)
        print(seed,len(v['sites']),len(v['paths']))
        dataset.append(v)
        del images
    if (HERE/'shore.html').exists():
        template=(HERE/'shore.html').read_text()
        if template.count('@PAYLOAD@')!=1:raise ValueError('missing payload')
        j=json.dumps(dataset,separators=(',',':'),allow_nan=False)
        (out/'Icefall-River-Mouths.html').write_text(template.replace('@PAYLOAD@',j))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--seeds',type=int,nargs='+',default=SEEDS)
    a=p.parse_args()
    build(**vars(a))
