"""Independent horizontal edge cuts through the packed TIN at actual camera angles."""
import argparse
import json
from pathlib import Path
import resource

import numpy as np
from sight import LAND, MESHES, SEEDS, GROUP, TEMP, VIEWER, digest, payload, save_json, table
from oblique import rows


def transect(surface, x, y, angle, length):
    """Rotate each edge into the ray frame. Find signed cross-track zeros on edges."""
    a = np.radians(angle)
    # Cardinal bearings must stay on any collinear boundary edge.
    si, co = (0. if abs(v)<1.e-15 else v for v in (np.sin(a),np.cos(a)))
    east = surface.mid[:,0]-x
    north = surface.mid[:,1]-y
    ew,ns = surface.size.T
    across = east*co+north*si
    along = east*si-north*co
    keep = ((abs(across)<=ew*abs(co)+ns*abs(si))&
            (abs(along-length/2)<=length/2+ew*abs(si)+ns*abs(co)))
    take = (np.flatnonzero(keep)[:,None]*GROUP+np.arange(GROUP)).ravel()
    ids = surface.faces[take[take<len(surface.faces)]]
    u = surface.xyz[ids,0]-x
    v = surface.xyz[ids,1]-y
    s,t = u*si-v*co,u*co+v*si
    hits,heights = [],[]
    for i,j in ((0,1),(1,2),(2,0)):
        cut = (t[:,i]*t[:,j] <= 0.)&(t[:,i]!=t[:,j])
        frac = t[cut,i] / (t[cut,i]-t[cut,j])
        hits.append(s[cut,i]*(1.-frac) + s[cut,j]*frac)
        heights.append(surface.xyz[ids[cut,i],2]*(1.-frac)+surface.xyz[ids[cut,j],2]*frac)
    hits,heights = np.concatenate(hits),np.concatenate(heights)
    ix = np.argsort(hits)
    hit,z = hits[ix],heights[ix]
    if hit[0]>1e-6 or hit[-1]<length-1e-6:
        raise ValueError('missing interval')
    # Omit coincident points and use exact segment endpoints.
    if np.max(np.abs(np.diff(z))[np.diff(hit)<1.e-7],initial=0.)>1.e-4:
        raise ValueError('multiple heights')
    valid = (hit>1.e-7)&(hit<length-1.e-7)&(np.diff(hit,prepend=-1.e9)>1.e-7)
    breaks = np.r_[0.,hit[valid],length]
    return breaks,np.interp(breaks,hit,z)


def difference(dist,z,angle,slant):
    """Physical obstruction above sightline and height at first visible ground."""
    pitch = np.radians(angle)
    h = z[0]
    if h<=0.:
        raise ValueError('inland ground required')
    relieved = z[1:]-h
    gap = relieved - dist[1:]*np.tan(pitch)
    depth = slant-(dist[1:]*np.cos(pitch)+relieved*np.sin(pitch))
    use = depth>=max(.5,slant*.0007)
    if np.any(gap[~use]>0.):
        raise ValueError('obstruction across near plane needs explicit clipping')
    if gap[-1]>=0.:
        raise ValueError('eye intersects terrain')
    px = np.max(850/.824*np.cos(pitch)*gap[use]/depth[use],initial=0.)
    offset = 0.
    if gap.max()>1.e-7:
        i = np.flatnonzero(gap>0.)[-1]
        f = gap[i]/(gap[i]-gap[i+1])
        offset = dist[i+1]+f*(dist[i+2]-dist[i+1])
    return dict(max_excess_m=round(float(gap.max()),8),peak_px=round(float(px),6),
                hit_offset_m=round(float(offset),5),hit_above_m=round(float(offset*np.tan(pitch)),5))


def browser(folder,seed):
    path = folder/f'{seed}-sweep.json'
    poses = json.loads(path.read_text())
    tests = {}
    for p in poses:
        key = p['site'],p['angle'],p['tilt'],p['request_m']
        if str(p['seed'])!=seed or key in tests or abs(p['range_m']-p['request_m'])>1.e-6:
            raise ValueError('invalid survey')
        tests[key] = p['actual_deg'],p['range_m']
    return tests,dict(sweep=digest(path),archive=digest(folder/f'Icefall-Relief-{seed}.html'))


def check(folder,seed,observations,src):
    errors = []
    for width in (1280,390):
        path = folder/f'{seed}-{width}-checks.json'
        log = json.loads(path.read_text())
        if log['sha']!=src['archive']:
            raise ValueError('viewer changed')
        for a in log['tests']:
            if a['preset']<0 or a['trial'].startswith(('near-','far-')):
                continue
            key = a['id'],a['preset']
            angle,height = observations[key]
            errors.append(abs(angle-a['tilt']))
            if abs(height-a['elev'])>2.e-5:
                raise ValueError('mismatched reticle')
        src[str(width)] = digest(path)
    if max(errors)>2.e-5:
        raise ValueError('different preset angles')


def summarize(data,case,seed,key):
    sub = [r for r in data if r['trial']==case and r['seed']==seed and r['version']==key
           and (case=='default' or r['site']!=1)]
    worst = max(sub,key=lambda r:r['max_excess_m'])
    pixels = max(sub,key=lambda r:r['peak_px'])
    return dict(trial=case,seed=seed,version=key,n=len(sub),
                over_zero=sum(r['max_excess_m']>0. for r in sub),
                over_1mm=sum(r['max_excess_m']>.001 for r in sub),
                over_1cm=sum(r['max_excess_m']>.01 for r in sub),
                over_1m=sum(r['max_excess_m']>1. for r in sub),
                worst_m=worst['max_excess_m'],
                max_hit_offset_m=max(r['hit_offset_m'] for r in sub),
                over_1px=sum(r['peak_px']>1. for r in sub),
                max_px=pixels['peak_px'],px_site=pixels['site'],
                px_angle=pixels['angle'],px_tilt=pixels['tilt'],px_request_m=pixels['request_m'])


def run(folder,out,revised):
    out.mkdir(exist_ok=True,parents=True)
    old = [r for r in rows(TEMP/'all-poses.csv') if r['trial'] in ('default','stress')]
    name = 'after' if revised else 'before'
    src,data,stats = {},[],[]
    for seed in SEEDS:
        observed = {}
        if revised:
            shots,src[seed] = browser(folder,seed)
        else:
            src[seed] = dict(viewer=VIEWER, archive=digest(folder/f'Icefall-Relief-{seed}.html'))
        sites = json.loads((folder/f'G13-{seed}.json').read_text())['sites']
        for key in MESHES:
            used = set()
            meta,surface = payload(folder,f'{key}-{seed}')
            src[seed][key] = meta['sha256']
            for r in old:
                if (r['seed'],r['version'])!=(seed,key):
                    continue
                i,a,t = map(int,(r['site'],r['angle'],r['tilt']))
                d = float(r['request_m'])
                x,y = sites[i][1:3]
                if revised:
                    angle,slant = shots[(i,a,t,d)]
                    used.add((i,a,t,d))
                    length = slant*np.cos(np.radians(angle))
                else:
                    angle = float(r['actual_deg'])
                    length = d*np.cos(np.radians(t))
                    slant = length/np.cos(np.radians(angle))
                dist,z = transect(surface,x,y,a,length)
                if abs(z[0]-float(r['height_m']))>1.e-5:
                    raise ValueError('target height changed')
                if r['trial']=='default':
                    observed[key,i] = angle,z[0]
                result = difference(dist,z,angle,slant)
                if not revised and abs(result['max_excess_m']-float(r['excess_m']))>.001:
                    raise ValueError(f"check edge query {r} {result}")
                data.append(dict(seed=seed,version=key,trial=r['trial'],site=i,angle=a,
                                 tilt=t,request_m=d,actual_deg=round(angle,6),
                                 range_m=round(float(slant),3),**result))
            del surface
            if revised and used!=set(shots):
                raise ValueError('incomplete comparison')
            stats.extend(summarize(data,k,seed,key) for k in ('default','stress'))
            print(name,seed,key,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
        check(folder,seed,observed,src[seed])
    table(TEMP/f'{name}-all.csv',data)
    table(out/f'{name}-defaults.csv',[r for r in data if r['trial']=='default'])
    table(out/f'{name}-summary.csv',stats)
    save_json(out/f'{name}-sources.json',src)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revised',action='store_true')
    cli.add_argument('--folder',type=Path)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    c = cli.parse_args()
    run(c.folder or (LAND.parent/'g14-candidate' if c.revised else LAND),c.out,c.revised)
