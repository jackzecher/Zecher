"""Inspect selected holds of the encoded films and audit apparent area jumps."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes

from oblique import ROOT, TEMP, FILM, SEEDS, table, save_json, digest

SAMPLE = (0, 5, 31, 68, 102, 120)
KM2 = 80.**2/1.e6


def area(z,s):
    return np.count_nonzero(z>=s) * KM2


def coasts(land):
    """Outer border land. Trapped below-datum area with diagonal connectivity allowed."""
    border = np.count_nonzero(land)-np.count_nonzero(land[1:-1,1:-1])
    pockets = np.count_nonzero(binary_fill_holes(land,np.ones((3,3),bool)) & ~land)
    return border,pockets*KM2


def audit(name,src,data,expected):
    if digest(src)!=expected:
        raise ValueError('unexpected history')
    with np.load(src,allow_pickle=False) as f:
        bed,sea,t = f['bed'],f['sea'],f['t']
    stats = data['stats']
    if len(stats)!=121 or bed.shape!=(121,320,320):
        raise ValueError('unexpected dimensions')
    inside,edge,pockets = [],[],[]
    for z,s,k,r in zip(bed,sea,t,stats,strict=True):
        b = area(z,s)
        e,p = coasts(z>=s)
        if (k!=r['t'] or s!=r['sea'] or e!=r[name]['edge'] or
                abs(b-r[name]['area'])>1.e-8):
            raise ValueError('changed support')
        inside.append(b)
        edge.append(e)
        pockets.append(p)
    i = int(np.abs(np.diff(inside)).argmax())
    j = i+1
    summary = dict(seed=data['seed'],model=name,edge_dates=np.count_nonzero(edge),
              max_border_samples=max(edge),max_trapped_km2=round(max(pockets),5),
              trapped_index=int(np.argmax(pockets)),last_trapped_km2=round(pockets[-1],5),
              i=i,j=j,old_time=int(t[i]),new_time=int(t[j]),old_sea_m=round(sea[i],3),
              new_sea_m=round(sea[j],3),old_edge=edge[i],new_edge=edge[j],
              old_area=round(inside[i],4),old_bed_new_sea=round(area(bed[i],sea[j]),4),
              new_bed_old_sea=round(area(bed[j],sea[i]),4),new_area=round(inside[j],4),
              change_km2=round(inside[j]-inside[i],4))
    return summary


def extract(src,seed,dates,dest):
    """Sample the middle of each requested hold, not the source JPEG."""
    frames = [8*i+4 for i in dates]+[1076+72*j for j in range(6)]
    filt = 'select='+'+'.join(f'eq(n\\,{i})' for i in frames)
    cmd = ['ffmpeg','-nostdin','-loglevel','error','-xerror','-y','-threads','1','-i',str(src),
           '-filter_threads','1','-vf',filt,'-fps_mode','passthrough','-threads','1','-q:v','2',
           '-start_number','0',str(dest/f'{seed}-%02d.jpg')]
    subprocess.run(cmd,check=True)
    groups = (('history',range(len(dates))),('plates',range(len(dates),len(frames))))
    for name,ids in groups:
        if len(ids)%2:
            raise ValueError('need even rows')
        small = Image.new('RGB',(1120,360*(len(ids)//2)))
        if name=='plates':
            profiles = Image.new('RGB',(1680,444))
        for i,k in enumerate(ids):
            with Image.open(dest/f'{seed}-{k:02d}.jpg') as frame:
                if frame.size!=(1680,1080):
                    raise ValueError('bad frame')
                small.paste(frame.resize((560,360),Image.Resampling.LANCZOS), (560*(i%2),360*(i//2)))
                if name=='plates' and i%2==0:
                    profiles.paste(frame.crop((0,932,1680,1080)),(0,148*(i//2)))
        if name=='plates':
            profiles.save(dest/f'{seed}-profiles.png')
        small.save(dest/f'{seed}-{name}.jpg',quality=95)
    return frames


def run(old,variant,films,out):
    out.mkdir(exist_ok=True,parents=True)
    dest=TEMP/'holds'
    dest.mkdir(exist_ok=True)
    info,metrics = {},[]
    for seed in SEEDS:
        src = films/f'Icefall-Deep-Time-{seed}.mp4'
        data = json.loads((films/f'{seed}-dates.json').read_text())
        sha = digest(src)
        if (sha!=json.loads((films/f'{seed}-playback.json').read_text())['sha256']
                or data['seed']!=int(seed) or data['dx']!=80 or data['window_m']!=25600):
            raise ValueError('unregistered film')
        picks = set(SAMPLE)
        for key,folder,kind in (('G13',old,'reference'),('F1',variant,'variant')):
            mark = audit(key,folder/seed/'stage6-hist.npz',data,data[kind])
            metrics.append(mark)
            picks.update((mark['i'],mark['j']))
        dates = sorted(picks)
        frames = extract(src,seed,dates,dest)
        info[seed] = dict(sha256=sha,G13=data['reference'],F1=data['variant'],
                          dates=dates,frames=frames)
    save_json(out/'holds.json',info)
    table(out/'area.csv',metrics)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=ROOT/'release')
    cli.add_argument('--variant',type=Path,default=FILM.parent/'output')
    cli.add_argument('--films',type=Path,default=FILM)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
