"""Orthographic true-scale control plates for the ten frozen terraincheck triads."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMP = ROOT/'runs/g14-oblique'
SITE = HERE.parent/'terraincheck/evidence'
LAND = ROOT/'runs/g14-landscape'
FILM = ROOT/'runs/g14-fabric/films'
SEEDS = ('281115', '321492')
INK, MUTED, PAPER = '#102938', '#425868', '#f7f7f4'
CASES = {'summit':'Summit', 'hollow':'Hollow', 'lowland':'Lowland',
         'G13 cluster':'G13 dense cuts', 'F1 cluster':'F1 dense cuts'}
STEP, WIDTH = 60, 300
ANGLE = np.radians(35.)
sys.path.insert(0, str(HERE.parent/'relief'))
from fields import load_fields, checksum, digest, font, caption, save_json, NOTICE


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def table(path, entries):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(entries[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(entries)


def controls():
    models = {}
    audit = json.loads((SITE/'inputs.json').read_text())['fields']
    for key, data in load_fields().items():
        if key not in SEEDS:
            if checksum(data) != audit[key]['clipped_sha256']:
                raise ValueError('changed control')
            models[key] = data, data
    for seed in SEEDS:
        for ver in ('G13', 'F1'):
            key = f'{ver}-{seed}'
            src = ROOT/'runs/g14-fabric'/key/'support.npz'
            with np.load(src, allow_pickle=False) as a:
                if checksum(a['z']) != audit[key]['support_sha256'] or a['dx'] != 60.:
                    raise ValueError('changed survey')
                models[key] = np.maximum(0., a['bed']), np.maximum(0., a['z'])
    return models


def take(field, r, c):
    z = field[r-25:r+26, c-25:c+26]
    if z.shape != (51, 51) or not np.isfinite(z).all():
        raise ValueError('bad window')
    return z


def rise(z):
    # Looking north. Positive return means a southern point hides the target.
    return np.max(z[26:,25] - z[25,25] - STEP * np.arange(1,26) * np.tan(ANGLE))


def project(z):
    r, c = np.indices(z.shape)
    return c * STEP, r * STEP * np.sin(ANGLE) - z * np.cos(ANGLE)


def raw(z, az, reverse, height, scale=3):
    # Row painter is exact away from shared edges for a northward orthographic camera.
    # Each cell projects to a separate x interval in its row. Cull reversed triangles.
    x, y = project(z)
    s = scale * WIDTH / 3000.
    y = s * (y - (y.max()+y.min())/2) + scale*height/2
    x = x * s
    a, b = np.radians([az, 40.])
    light = np.array([np.cos(b)*np.sin(a), np.cos(b)*np.cos(a), np.sin(b)])
    corners = ((0,0), (0,1), (1,1), (1,0))
    triangles = [(0,1,2),(2,3,0)] if reverse else [(3,0,1),(1,2,3)]
    for i,j,k in triangles:
        # Two axial derivatives at the right angle j. x east and y north.
        def sub(quad):
            r,c = corners[quad]
            return z[r:r+50,c:c+50]
        r,c = corners[j]
        v = k if corners[k][1]==c else i
        h = i if v==k else k
        dx = (sub(h)-sub(j))/(STEP*(corners[h][1]-c))
        dy = (sub(j)-sub(v))/(STEP*(corners[v][0]-r))
        dot = (light[2] - dx*light[0] - dy*light[1])/np.sqrt(1+dx*dx+dy*dy)
        shade = (45 + 202*np.maximum(dot,0.)).astype(int)
        yield [corners[q] for q in (i,j,k)], shade, dy > -np.tan(ANGLE), x, y


def render(z, az, reverse, height, scale=3):
    parts = list(raw(z, az, reverse, height, scale))
    out = Image.new('RGB', (scale*WIDTH, scale*height), PAPER)
    pen = ImageDraw.Draw(out)
    for r in range(50):
        for offsets, shade, visible, x, y in parts:
            for c in np.flatnonzero(visible[r]):
                points = [(x[r+i,c+j], y[r+i,c+j]) for i,j in offsets]
                pen.polygon(points, (int(shade[r,c]),)*3)
    return out.resize((WIDTH, height), Image.Resampling.BOX)


def plate(saved, groups, seed, az, reverse):
    width = WIDTH*3 + 64
    heights = {k:14+int(np.ceil(max(np.ptp(project(z)[1]) for _,z in g)*WIDTH/3000.))
               for k,g in groups.items()}
    last = 96 + sum(h+34 for h in heights.values())
    img = Image.new('RGB', (width,last+130), PAPER)
    pen = ImageDraw.Draw(img)
    pen.rectangle((0,0,width,84), fill=INK)
    axis = 'NW–SE' if reverse else 'NE–SW'
    pen.text((16,9), f'{seed}    /    3 km    /    northward view at 35°', fill=PAPER, font=font(24))
    pen.text((16,49), f'1× relief   ·   60 m grid   ·   light {az:03d}° at 40°   ·   split {axis}   ·   shaded triangles',
             fill=PAPER, font=font(16))
    y = 96
    for case, group in groups.items():
        for j,(tag,z) in enumerate(group):
            x = 16 + j*(WIDTH+16)
            title = f'{CASES[case]}  /  {tag}' if j==0 else tag
            pen.text((x,y), title, fill=INK,font=font(16))
            label = f'Δ {np.ptp(z):.0f} m'
            pen.text((x+WIDTH, y+1), label, fill=MUTED, anchor='ra',font=font(14))
            img.paste(render(z,az,reverse,heights[case]), (x,y+23))
        y += heights[case]+34
    line = ('Δ is the height range in each cutout. Panels independently centered vertically. '
            'Models show the bed. Controls include surface cover. All elevations floored at 0 m.')
    end = caption(pen,16,last,width-32,line,px=14,fill=INK)
    end = caption(pen,16,end+5,width-32,NOTICE,px=12,fill=MUTED)
    if end > img.height-6:
        raise ValueError('notice clipped')
    img.crop((0,0,width,end+7)).save(saved, quality=80, method=4)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    fields = controls()
    sites = rows(SITE/'sites.csv')
    if len(sites) != 30:
        raise ValueError('wrong site count')
    detail = []
    for seed in SEEDS:
        groups = {}
        for case in CASES:
            group = [i for i in sites if i['seed']==seed and i['case']==case]
            assert [i['column'] for i in group]==['G13','F1','DSM']
            groups[case] = []
            for info in group:
                r,c = int(info['row']),int(info['col'])
                key = info['field']
                z, surface = [take(a,r,c) for a in fields[key]]
                if not np.isclose(np.ptp(surface),float(info['span'])):
                    raise ValueError('changed selector')
                tag = info['column'] if info['column']!='DSM' else key
                groups[case].append((tag,z))
                detail.append(dict(seed=seed,case=case,field=key,row=r,col=c,
                                   min_m=round(z.min(),2),max_m=round(z.max(),2),
                                   range_m=round(np.ptp(z),2),height_m=round(z[25,25],2),
                                   obstruction_m=round(rise(z),3),datum_cells=int(np.sum(z==0)),
                                   max_surface_bed_m=round((surface-z).max(),3)))
        for az in (315,45):
            for diag in (False,True):
                plate(out/f'{seed}-{az:03d}-{int(diag)}.webp', groups,seed,az,diag)
    table(out/'windows.csv', detail)
    save_json(out/'fields.json', dict(fields={k:checksum(v[0]) for k,v in fields.items()},
              sites=digest(SITE/'sites.csv'),plan=digest(HERE/'PLAN.md')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(cli.parse_args().out)
