"""One approximate, open-label camera alignment to a geotagged field photograph."""
from pathlib import Path
import argparse
import numpy as np
from oblique import load_fields, TEMP, font, caption, INK, MUTED, PAPER, NOTICE, save_json, table
from PIL import Image, ImageDraw

# NZTM2000 E,N from geographic lon,lat treated as EPSG:4167. See README.
CAMERA = np.array([1197809.853, 5041443.929, 10.])
PEAK = np.array([1192005.069, 5044946.322, 1683.])
FOCUS = 960 * 31.5/23.6
# Approximate manual skyline in the 960x640 preview by Pseudopanax.
POINTS = [(440,261),(460,242),(480,216),(500,194),(520,166),(540,150),(560,145),
          (580,116),(596,96),(620,108),(640,130),(660,168),(680,211),(700,236),
          (720,260),(740,277),(760,293),(780,310),(800,322)]


def pose(camera, f):
    e,n,z = PEAK - camera
    u,v = (596-480)/f, (320-96)/f
    pitch = np.arcsin(z / np.linalg.norm(PEAK-camera)*np.sqrt((1+u*u+v*v)/(1+v*v))) - np.arctan(v)
    yaw = np.arctan2(e,n) - np.arctan2(u,np.cos(pitch)-v*np.sin(pitch))
    return yaw,pitch


def project(xyz,camera,f):
    east,north,up = xyz-camera[:,None,None]
    a,b = pose(camera,f)
    right = east*np.cos(a)-north*np.sin(a)
    along = east*np.sin(a)+north*np.cos(a)
    height = up*np.cos(b)-along*np.sin(b)
    depth = along*np.cos(b)+up*np.sin(b)
    denominator = np.maximum(1.,depth)
    return 480+f*right/denominator, 320-f*height/denominator, depth


def skyline(grid,camera,f):
    """Upper envelope of projected triangle edges, excluding foreground and far field."""
    x,y,d = project(grid,camera,f)
    profile = np.full(960,np.inf)
    for i,j in ((0,1),(1,0),(1,1)):
        r,c = x.shape[0]-i,x.shape[1]-j
        a,b = np.s_[:r,:c],np.s_[i:,j:]
        use = ((d[a]>=1000)&(d[b]>=1000)&(d[a]<=11000)&(d[b]<=11000)&
               (np.minimum(x[a],x[b])<=959)&(np.maximum(x[a],x[b])>=0)&(x[a]!=x[b]))
        x0,x1,y0,y1 = x[a][use],x[b][use],y[a][use],y[b][use]
        lo = np.maximum(0,np.ceil(np.minimum(x0,x1)).astype(int))
        hi = np.minimum(959,np.floor(np.maximum(x0,x1)).astype(int))
        length = hi-lo+1
        good = length>0
        starts = np.cumsum(length)-length
        k = np.repeat(np.flatnonzero(good),length[good])
        at = lo[k]+np.arange(len(k))-starts[k]
        ht = y0[k] + (at-x0[k])/(x1[k]-x0[k])*(y1[k]-y0[k])
        np.minimum.at(profile,at,ht)
    assert np.isfinite(profile[410:821]).all()
    return profile


def draw(path,center,profiles):
    img = Image.new('RGB',(900,772),PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0,0,899,76),fill=INK)
    d.text((17,8),'Mitre Peak    /    a field check on the 60 m reference',font=font(24),fill=PAPER)
    d.text((17,45),'Freshwater Basin    ·    range 6.78 km    ·    B1 surface    ·    approximate camera fit',
           font=font(16),fill=PAPER)
    x = lambda i: 75+2*(i-440)
    y = lambda j: 100+2.0*(j-80)
    for i in (440,500,560,620,680,740,800):
        d.line((x(i),90,x(i),616),fill='#e1e2dd')
        d.text((x(i),620),str(i),font=font(13),anchor='ma',fill=MUTED)
    for j in (100,200,300):
        d.line((58,y(j),825,y(j)),fill='#e1e2dd')
        d.text((45,y(j)),str(j),font=font(13),anchor='rm',fill=MUTED)
    ran = range(435,806)
    for curve in profiles:
        d.line([(x(i),y(curve[i])) for i in ran],fill='#9daeb8',width=1)
    d.line([(x(i),y(center[i])) for i in ran],fill=INK,width=3)
    for i,j in POINTS:
        r = 4 if i!=596 else 6
        d.ellipse((x(i)-r,y(j)-r,x(i)+r,y(j)+r),fill='#bd4c29',outline=PAPER,width=1)
    d.text((17,646),'Photo pixels, 2× each axis   /   red marks by eye   /   navy DSM   /   gray camera variants',
           font=font(16),fill=INK)
    d.text((17,672),'Aim from one apex match. Photo by Pseudopanax, 2016. See the field notes for limits.',
           font=font(14),fill=MUTED)
    end = caption(d,17,703,865,NOTICE,px=12,fill=MUTED)
    if end>768:
        raise ValueError('caption')
    img.save(path,quality=90)


def run(out):
    out.mkdir(exist_ok=True,parents=True)
    z = load_fields()['Milford']
    r,c = np.indices(z.shape)
    grid = np.array([1195308+(c-191.5)*60,5044261+(191.5-r)*60,z])
    center = skyline(grid,CAMERA,FOCUS)
    varied = [skyline(grid,CAMERA+np.array([e,n,0]),FOCUS*m)
              for e,n,m in ((60,0,1),(-60,0,1),(0,60,1),(0,-60,1),(0,0,.95),(0,0,1.05))]
    yaw,pitch = pose(CAMERA,FOCUS)
    near = np.hypot(grid[0]-PEAK[0],grid[1]-PEAK[1])<100.
    info = dict(range_m=float(np.linalg.norm(PEAK[:2]-CAMERA[:2])),
                yaw_grid_deg=np.degrees(yaw)%360, pitch_deg=np.degrees(pitch),
                dsm_max_near_summit_m=z[near].max(),manual_apex=[596,96])
    rows = [dict(x=i,photo_y=j,dsm_y=round(center[i],2),
                 min_y=round(min(t[i] for t in varied),2),
                 max_y=round(max(t[i] for t in varied),2)) for i,j in POINTS]
    save_json(out/'anchor.json',info)
    table(out/'anchor.csv',rows)
    draw(out/'anchor.webp',center,varied)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, default=TEMP/'evidence')
    run(cli.parse_args().out)
