"""Local projected returns at the four pixels adjacent to the reticle center."""
import argparse
import json
from pathlib import Path

import numpy as np
from oblique import LAND, TEMP, SEEDS, table, rows
from sight import MESHES, payload
from edges import browser, transect


def ray(center,bearing,tilt,slant,pixel):
    a,t = np.radians([bearing,tilt])
    along = np.array([-np.sin(a),np.cos(a),0.])
    vertical = np.array([0.,0.,1.])
    right = np.array([np.cos(a),np.sin(a),0.])
    forward = along*np.cos(t)-vertical*np.sin(t)
    up = along*np.sin(t)+vertical*np.cos(t)
    return center-slant*forward, forward+pixel[0]*right+pixel[1]*up


def pick(mesh,eye,direction,slant):
    """A sparse exact bed crossing, with the marine plane included independently."""
    U = direction[:2]
    az = np.degrees(np.arctan2(U[0],-U[1]))
    speed = np.linalg.norm(U)
    near,far = max(.5,slant*.0007),slant*1.02
    d,h = transect(mesh,eye[0],eye[1],az,speed*far)
    depth = d/speed
    excess = h-eye[2]-depth*direction[2]
    cut = (excess[1:]>=0.) & (excess[:-1]<0.)
    k = np.flatnonzero(cut)
    hit = depth[k]+np.diff(depth)[k]*(-excess[k])/np.diff(excess)[k]
    value = hit[hit>=near].min(initial=np.inf)
    if direction[2]<0.:
        level = -eye[2]/direction[2]
        if near <= level <= min(far,value):
            x = eye[:2]+level*U
            ids,base,_,_,_ = mesh.intersect(x,np.zeros(2))
            if np.max((mesh.wet[ids]*base).sum(1))>=.001:
                value = level
    return None if np.isinf(value) else eye+value*direction


def records(mesh,seed,key,revision,poses,site,shots):
    for row in poses:
        if (row['seed'],row['version'],row['trial'])!=(seed,key,'default'):
            continue
        i = int(row['site'])
        _,x,y,d,a,t = site[i]
        center = np.array([x,y,float(row['height_m'])])
        if revision=='before':
            pitch = float(row['actual_deg'])
            distance = d*np.cos(np.radians(t))/np.cos(np.radians(pitch))
        else:
            pitch,distance = shots[(i,a,t,d)]
        for w,h in [(1280,850),(390,844)]:
            unit = .824/min(w,h)
            for u,v in [(-.5,.5),(.5,.5),(-.5,-.5),(.5,-.5)]:
                eye,direction = ray(center,a,pitch,distance,(u*unit,v*unit))
                xyz = pick(mesh,eye,direction,distance)
                xy,dz = '',''
                if xyz is not None:
                    xy = round(np.linalg.norm((xyz-center)[:2]),4)
                    dz = round(xyz[2]-center[2],4)
                yield dict(seed=seed,version=key,site=i,viewer=revision,width=w,
                           pixel_right=u,pixel_up=v,one_pixel_m=round(distance*unit,4),
                           offset_m=xy,delta_z_m=dz)


def run(folder,modern,out):
    out.mkdir(exist_ok=True,parents=True)
    points = []
    poses = rows(TEMP/'all-poses.csv')
    for seed in SEEDS:
        shots,_ = browser(modern,seed)
        sites = json.loads((folder/f'G13-{seed}.json').read_text())['sites']
        for key in MESHES:
            info,mesh = payload(folder,f'{key}-{seed}')
            updated = json.loads((modern/f'{key}-{seed}.json').read_text())
            if info['sha256']!=updated['sha256']:
                raise ValueError('different mesh versions')
            for name in ('before','after'):
                points.extend(records(mesh,seed,key,name,poses,sites,shots))
            del mesh
    if len(points)!=352:
        raise ValueError(len(points))
    table(out/'pixels.csv',points)
    print('local misses',sum(r['offset_m']=='' for r in points))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--folder',type=Path,default=LAND)
    cli.add_argument('--modern',type=Path,default=LAND.parent/'g14-candidate')
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
