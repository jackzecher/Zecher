"""Review sheets assembled only from completed desktop and phone captures."""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image, ImageDraw

from oblique import LAND, TEMP, SEEDS, font, INK, PAPER, MUTED, digest, table, rows

STILLS = ('overview','F1-0','G13-2','G13-4','F1-4','F1-5','layers','near-3')
STATES = (('NW','smooth'),('NW','flat'),('NE','smooth'),('NE','flat'))


def thumbs(seed,folder,dest):
    marks = []
    for width,height in ((1280,850),(390,844)):
        prefix = f'{seed}-{width}-'
        info = json.loads((folder/(prefix+'checks.json')).read_text())
        if info['sha']!=digest(folder/f'Icefall-Relief-{seed}.html'):
            raise ValueError('archive mismatch')
        by = {a['trial']:a for a in info['tests']}
        keys = [tag for tag in STILLS if seed=='281115' or tag!='F1-5']
        n = 2 if width==1280 else 4
        w,h = (568,377) if width==1280 else (266,576)
        sheet = Image.new('RGB',(n*w,((len(keys)+n-1)//n)*(h+25)),INK)
        d = ImageDraw.Draw(sheet)
        for i,key in enumerate(keys):
            record = by[key]
            name = prefix+key+'.jpg'
            with Image.open(folder/name) as src:
                if src.size!=(width,height):
                    raise ValueError('frame size')
                shot = src.resize((w,h),Image.Resampling.LANCZOS)
            x,y = (i%n)*w,(i//n)*(h+25)
            sheet.paste(shot,(x,y+25))
            d.text((x+5,y+4),name,fill=PAPER,font=font(14))
            marks.append(dict(file=name,sha=digest(folder/name),id=record['id'],site=record['preset'],
                              mode=record['mode'],flat=record['face'],east=record['light'],
                              actual_deg=round(record['tilt'],6)))
        sheet.save(dest/f'{seed}-{width}-all.jpg',quality=92)
    return marks


def inspect(seed,site,folder,dest,out):
    probe = json.loads((folder/'angles'/f'{seed}-angles.json').read_text())
    measures = []
    medium = Image.new('RGB',(1280,704),INK)
    d = ImageDraw.Draw(medium)
    for j,version in enumerate(('G13','F1')):
        luminance = {}
        for k,(light,normal) in enumerate(STATES):
            key = f'{seed}-{version}-{site}-{light}-{normal}'
            rec = probe[key]
            path = folder/'angles'/(key+'.jpg')
            if rec['sha256']!=digest(path) or rec['pair']!=[site,version,light=='NE',normal=='flat']:
                raise ValueError('angle capture mismatch')
            if rec['err'] or rec['v']!=3 or rec['submitted']<1:
                raise ValueError('invalid angle output')
            if k==0 and j==0:
                lock = rec['view'],rec['tilt']
            assert lock == (rec['view'],rec['tilt'])
            with Image.open(path) as src:
                if src.size!=(1280,850):
                    raise ValueError('wrong screen')
                img = src.crop((320,180,960,670))
            x,y = (k%2)*640,(k//2)*518
            if not k:
                tile = Image.new('RGB',(1280,1036),INK)
                labels = ImageDraw.Draw(tile)
            tile.paste(img,(x,y+28))
            labels.text((x+9,y+4),key,fill=PAPER,font=font(16))
            a = np.array(img.convert('L'),dtype=float)
            yy,xx = np.ogrid[-245:245,-320:320]
            # Mask reticle and possible corner of the readout, with a small buffer.
            luminance[light,normal] = a[(xx*xx+yy*yy>20**2) & ((xx>=-280)|(yy<=210))]
            crop = img.crop((116,41,524,449)).resize((320,320),Image.Resampling.LANCZOS)
            medium.paste(crop,(k*320,j*352+32))
            d.text((k*320+10,j*352+7),f'{version}    ·    {light}   {normal}',fill=PAPER,font=font(17))
        tile.save(dest/f'{seed}-{version}-{site}.jpg',quality=94)
        def delta(a,b):
            return round(np.mean(np.abs(luminance[a]-luminance[b])),2)
        measures.append(dict(seed=seed,version=version,site=site,
            request_m=rec['view'][3],actual_deg=round(rec['tilt'],6),
            normal_NW=delta(STATES[0],STATES[1]),normal_NE=delta(STATES[2],STATES[3]),
            light_smooth=delta(STATES[0],STATES[2]),light_flat=delta(STATES[1],STATES[3])))
    medium.save(out/f'viewer-{seed}-{site}.webp',quality=77)
    return measures


def before_after(old,new,out):
    """Measured orbit distances and registered site 4 crops in the original elevation mode."""
    w = 260
    img = Image.new('RGB',(4*(w+13)+13,794),PAPER)
    pen = ImageDraw.Draw(img)
    pen.rectangle((0,0,img.width,81),fill=INK)
    pen.text((15,10),'Steep reach    /    original and revised cameras',font=font(24),fill=PAPER)
    pen.text((15,47),'Fixed horizontal target    ·    actual range and angle above horizontal    ·    elevation tint',
             font=font(17),fill=PAPER)
    for r,seed in enumerate(SEEDS):
        y = 96+r*332
        for c,(model,tag,folder) in enumerate((('G13','before',old),('G13','after',new),
                                               ('F1','before',old),('F1','after',new))):
            x = 13+c*(w+13)
            pose, = [p for p in rows(out/f'{tag}-defaults.csv')
                     if (p['seed'],p['version'],p['site'])==(seed,model,'4')]
            file = f'{seed}-1280-{model}-4.jpg'
            log = out/('captures.csv' if tag=='before' else 'revised-captures.csv')
            data, = [u for u in rows(log) if u['file']==file]
            if (data['mode']!='0' or data['flat']!='False' or data['east']!='False' or
                abs(float(data['actual_deg'])-float(pose['actual_deg']))>1.e-4
                or digest(folder/file)!=data['sha']):
                raise ValueError('incompatible camera registration')
            with Image.open(folder/file) as src:
                # 520 px central square, outside the original HUD except for its marker.
                img.paste(src.crop((380,165,900,685)).resize((w,w),Image.Resampling.LANCZOS),(x,y+29))
            pen.text((x,y),f'{seed}    ·    {model}    {tag}',font=font(17),fill=INK)
            label = f"{float(pose['range_m']):,.1f} m    /    {float(pose['actual_deg']):.1f}°"
            pen.text((x,y+295),label,font=font(16),fill=MUTED)
    pen.text((13,760),'Central 520 × 520 pixels from 1280 × 850 captures, shown at half size. The reticle marks the intended aim.',
             font=font(15),fill=MUTED)
    img.save(out/'steep.webp',quality=75)


def run(out,folder,modern):
    out.mkdir(parents=True,exist_ok=True)
    dest = TEMP/('revised' if modern else 'original')
    dest.mkdir(exist_ok=True)
    stills,angles = [],[]
    for seed in SEEDS:
        stills += thumbs(seed,folder,dest)
        if not modern:
            for site in (4,3):
                angles += inspect(seed,site,folder,dest,out)
    if not modern:
        table(out/'light.csv',angles)
    table(out/('revised-captures.csv' if modern else 'captures.csv'),stills)
    if modern:
        before_after(LAND,folder,out)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--folder',type=Path)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    cli.add_argument('--revised',action='store_true')
    c = cli.parse_args()
    run(c.out,c.folder or (LAND.parent/'g14-candidate' if c.revised else LAND),c.revised)
