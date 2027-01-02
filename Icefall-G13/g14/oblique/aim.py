"""All three original default misses over 1 cm, on the same physical transects."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from oblique import TEMP, LAND, PAPER, INK, MUTED, font, rows, table
from edges import browser, transect
from sight import payload

AMBER = '#b63b16'
TEAL = '#0b7566'


def panel(d,top,row,line):
    seed,key,site = row['seed'],row['version'],int(row['site'])
    dist,before,after = line
    names = {2:'Summit',4:'Steep reach'}
    title = f'{seed}     /     {key}    ·    {names[site]}'
    d.text((20,top),title,font=font(19),fill=INK)
    d.text((899,top),f"Original first return {float(row['hit_offset_m']):.2f} m from target",
           font=font(17),anchor='ra',fill=INK)
    floor,ceiling = min(after.min(),before.min()),max(before.max(),after.max())
    width = dist[-1]
    x = lambda u: 99+777*u/width
    y = lambda h: top+40+143*(ceiling-h)/(ceiling-floor)
    for v in (0,.25,.5,.75,1.):
        u = v*width
        d.line((x(u),top+38,x(u),top+184),fill='#d3dcdf')
        d.text((x(u),top+190),f'{u:g} m',font=font(13),fill=MUTED,anchor='ma')
    for h in [floor,0.,ceiling]:
        d.line((x(0),y(h),x(width),y(h)), fill=MUTED if h==0 else '#d3dcdf',width=2 if h==0 else 1)
        d.text((86 if h!=0 else 899,y(h)),f'{h:+.2f} m' if h!=0 else '0',anchor='rm',fill=INK,font=font(14))
    for z,c in [(before,AMBER),(after,TEAL)]:
        d.line([(x(i),y(j)) for i,j in zip(dist,z)],fill=c,width=3)
        for i,j in zip(dist,z):
            d.ellipse((x(i)-3,y(j)-3,x(i)+3,y(j)+3),fill=c)


def run(old,modern,out):
    misses = [r for r in rows(out/'before-defaults.csv') if float(r['max_excess_m'])>.01]
    chart = Image.new('RGB',(924,184+222*len(misses)),PAPER)
    d = ImageDraw.Draw(chart)
    d.rectangle((0,0,924,83),fill=INK)
    d.text((20,9),'When the reticle points through a ridge',font=font(26),fill=PAPER)
    d.text((20,49),'Bed above the center ray   ·   positive values obstruct the target   ·   scales vary by panel',
           font=font(17),fill=PAPER)
    d.text((20,97),'●   Original',font=font(16),fill=AMBER)
    d.text((163,97),'●   Revised',font=font(16),fill=TEAL)
    d.text((305,97),'Horizontal distance from the aimed point toward the eye',font=font(16),fill=INK)
    marks = []
    for j,r in enumerate(misses):
        seed,key = r['seed'],r['version']
        i,a,t = map(int,(r['site'],r['angle'],r['tilt']))
        length = float(r['request_m'])
        old_angle = float(r['actual_deg'])
        angle,slant = browser(modern,seed)[0][i,a,t,length]
        _,s = payload(old,f'{key}-{seed}')
        x,y = json.loads((old/f'G13-{seed}.json').read_text())['sites'][i][1:3]
        reach = float(r['hit_offset_m'])
        # Show the nearest return and one short segment behind it.
        width = float(np.ceil(reach*1.05/(20. if reach>10. else 1.))*(20. if reach>10. else 1.))
        if width>min(slant*np.cos(np.radians(angle)),length*np.cos(np.radians(t))):
            raise ValueError('window exceeds eye')
        u,z = transect(s,x,y,a,width)
        del s
        a1 = z-z[0]-u*np.tan(np.radians(old_angle))
        a2 = z-z[0]-u*np.tan(np.radians(angle))
        if abs(a1.max()-float(r['max_excess_m']))>.001 or a2.max()>1.e-7:
            raise ValueError('unmatched lines')
        panel(d,130+j*222,r,(u,a1,a2))
        for x,y,h in zip(u,a1,a2):
            marks.append(dict(seed=seed,version=key,site=i,offset_m=round(x,6),
                              original_excess_m=round(y,6),revised_excess_m=round(h,6)))
    d.text((20,chart.height-41),'Dots show triangle crossings and plot endpoints. Heights are measured vertically in metres.',
           font=font(16),fill=MUTED)
    chart.save(out/'aim.webp',lossless=True)
    table(out/'aim.csv',marks)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=LAND)
    cli.add_argument('--modern',type=Path,default=LAND.parent/'g14-candidate')
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
