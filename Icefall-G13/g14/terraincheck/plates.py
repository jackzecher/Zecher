"""Paired hillshades. Same orientation, mapping and illumination throughout."""
import numpy as np
from PIL import Image, ImageDraw

from fields import NOTICE, caption, font
from sites import CASES, crop

INK = '#102938'
MUTED = '#425868'
PAPER = '#f7f7f4'


def build(rows, seed, images, az, path, fine=False):
    titles = ('Summit', 'Hollow', 'Lowland', 'G13 dense cuts', 'F1 dense cuts')
    cases = dict(zip(CASES, titles))
    if fine:
        cases = dict(list(cases.items())[2:])
    n = 2 if fine else 3
    stride, size = (3, 408) if fine else (1, 306)
    width, step = 28+n*(size+14)-14, size+61
    bmp = Image.new('RGB', (width, 102+len(cases)*step+110), PAPER)
    draw = ImageDraw.Draw(bmp)
    draw.rectangle((0, 0, width, 89), fill=INK)
    scale = '20 m  /  model only' if fine else '60 m  /  common scale'
    draw.text((15, 10), f'Island {seed}    ·    {scale}', font=font(26), fill=PAPER)
    draw.text((15, 52), f'3.06 km per square    /    north up    /    light {az:03d}° at 40°    /    1× relief',
              font=font(17), fill=PAPER)
    for i, (case, title) in enumerate(cases.items()):
        y = 102 + i*step
        group = [v for v in rows if v['seed'] == seed and v['case'] == case]
        for j, info in enumerate(group[:n]):
            x = 14+j*(size+14)
            name = info['field']
            what = info['column'] if j < 2 else (name or 'No match')
            line = f'{title}   /   {what}' if j == 0 else what
            draw.text((x, y), line, font=font(17), fill=INK)
            if 'row' not in info:
                continue
            r, c = info['row'], info['col']
            panel = Image.fromarray(crop(images[name], (r, c), stride))
            bmp.paste(panel.resize((size, size), Image.Resampling.BILINEAR), (x, y+23))
            foot = f'{r}, {c}   ·   z {info["height"]:.0f} m   ·   range {info["span"]:.0f} m'
            draw.text((x, y+size+27), foot, font=font(14), fill=MUTED)
    top = 102+len(cases)*step
    guide = 'Row, column, center and range refer to the 60 m selection grid. Models share coordinates.'
    end = caption(draw, 14, top, width-28, guide, px=14, fill=INK)
    if not fine:
        end = caption(draw, 14, end+4, width-28, NOTICE, px=12, fill=MUTED)
    if end > bmp.height-4:
        raise ValueError('clipped notice')
    bmp = bmp.crop((0, 0, width, end+9))
    bmp.save(path, quality=78, method=4)


def shade(z, step, az):
    dy, dx = np.gradient(z, step)
    b, a = np.deg2rad([az, 40.])
    dot = ((np.sin(a) + np.cos(a)*(np.cos(b)*dy - np.sin(b)*dx)) /
           np.sqrt(1+dx**2+dy**2))
    im = np.repeat(np.clip(45+202*dot, 14, 247).astype('u1')[:,:,None], 3, 2)
    im[z <= 0] = [21, 51, 69]
    return im


def render(rows, seeds, small, large, out):
    for az in (315, 65):
        images = {k: shade(g.z, 60, az) for k, g in small.items()}
        for seed in seeds:
            build(rows, seed, images, az, out / f'{seed}-60-{az}.webp')
            fine = {k: shade(large[k], 20, az) for k in (f'G13-{seed}', f'F1-{seed}')}
            build(rows, seed, fine, az, out / f'{seed}-20-{az}.webp', fine=True)
