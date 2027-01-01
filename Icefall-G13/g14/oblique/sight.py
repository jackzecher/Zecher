"""Test the 40-sample landscape camera against the actual packed triangle surfaces."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import resource
import time
import numpy as np
from oblique import HERE, SITE, TEMP, LAND, SEEDS, table, digest, save_json

GROUP = 192
VIEWER = '05210fb9c736c943038271c0050972a23d5966a04395716084e16b902b33f7d9'
MESHES = ('G13','F1')
STEPS = (np.arange(1,41)/40)**1.65


def payload(folder, name):
    """Read and hash column by column. Keep only positions, faces and marine flags."""
    info = json.loads((folder/(name+'.json')).read_text())
    expected = json.loads((SITE/'inputs.json').read_text())['fields'][name]['stage_sha256']
    if info['source'] != expected:
        raise ValueError('unregistered source')
    n,m = info['nodes'],info['faces']
    raw_hash = hashlib.sha256()
    with gzip.open(folder/(name+'.gz'),'rb') as f:
        def chunk(count):
            data = f.read(count)
            if len(data) != count:
                raise ValueError('short read')
            raw_hash.update(data)
            return data
        def column(count, delta=True):
            u = np.frombuffer(chunk(count*4),'u1').reshape(4,-1).T.copy().view('<i4').ravel()
            return np.cumsum(u, dtype=np.int32, out=u) if delta else u
        xyz = np.empty((n,3), dtype=float)
        for i in range(3):
            xyz[:,i] = column(n)*.001
        for i in range(3):
            chunk(n*4)
        chunk(n*6)
        wet = np.frombuffer(chunk(n),'u1') == 3
        faces = np.empty((m,3), dtype='i4')
        faces[:,0] = column(m)
        for i in (1,2):
            faces[:,i] = column(m,False) + faces[:,0]
        if f.read(1) or f.tell()!=info['payload'] or raw_hash.hexdigest()!=info['sha256']:
            raise ValueError('bad hash or payload length')
    if faces.min()<0 or faces.max()>=n:
        raise ValueError('invalid vertex')
    return info, Surface(xyz, wet, faces)


def clip(faces, xyz, origin, delta):
    """Intervals where each weight of O + t d is nonnegative, intersected with [0,1]."""
    x, y = xyz[faces,0], xyz[faces,1]
    ex, ey = x[:,1]-x[:,0], y[:,1]-y[:,0]
    fx, fy = x[:,2]-x[:,0], y[:,2]-y[:,0]
    den = ex*fy - ey*fx
    if np.any(den==0):
        raise ValueError('collapsed triangle')
    dx, dy = delta
    u,v = origin[0]-x[:,0], origin[1]-y[:,0]
    b,c = (u*fy-v*fx)/den, (ex*v-ey*u)/den
    db,dc = (dx*fy-dy*fx)/den, (ex*dy-ey*dx)/den
    start, stop = np.zeros_like(b), np.ones_like(b)
    for val,rate in [(1.-b-c,-db-dc),(b,db),(c,dc)]:
        crossing = np.divide(-val,rate,out=np.zeros_like(rate),where=rate!=0)
        np.maximum(start,crossing,out=start,where=rate>0)
        np.minimum(stop,crossing,out=stop,where=rate<0)
        stop[(rate==0)&(val < -1.e-10)] = -1.
    ok = stop>=start-1.e-11
    start,stop = start[ok],stop[ok]
    if len(start)==0:
        raise ValueError('empty line')
    order = np.argsort(start)
    if (start[order[0]]>1.e-10 or stop.max()<1.-1.e-10 or
            np.any(start[order][1:] > np.maximum.accumulate(stop[order])[:-1]+1.e-9)):
        raise ValueError('gap in coverage')
    base = np.column_stack((1.-b[ok]-c[ok],b[ok],c[ok]))
    step = np.column_stack((-db[ok]-dc[ok],db[ok],dc[ok]))
    return faces[ok], base, step, start, stop


def exact(points, weights, base, step, start, stop):
    """Extrema of affine segments are at the ends, or the .001 sea-mask crossing."""
    z = points[:,:,2]
    intercept = np.sum(z*base,axis=1)
    rate = np.sum(z*step,axis=1)
    # Terrain never rises above the ocean on a water-rendered segment.
    h0 = intercept + rate*start
    h1 = intercept + rate*stop
    f = np.r_[start,stop]
    h = np.r_[h0,h1]
    if weights.any():
        m = weights.astype(float)
        init = np.sum(m*base,axis=1)
        diff = np.sum(m*step,axis=1)
        left, right = init+start*diff, init+stop*diff
        has = (left>=.001)|(right>=.001)
        # The line to a nonnegative target cannot intersect a sea surface.
        # Retain sea endpoints for synthetic fixtures and checks below sea level.
        if np.any(has):
            cross = np.divide(.001-init,diff,out=np.zeros_like(init),where=diff!=0.)
            f = np.r_[f,np.where(left<.001,cross,start)[has],np.where(right<.001,cross,stop)[has]]
            h = np.r_[h,np.zeros(2*has.sum())]
    return f,h


class Surface:
    def __init__(self, xyz, wet, faces):
        self.xyz,self.wet,self.faces = xyz,wet,faces
        # Grouped AABBs drastically narrow ray candidates without evaluating a proxy surface.
        blocks = (len(faces)+GROUP-1)//GROUP
        low,high = np.empty((2,blocks,2))
        for first in range(0,blocks,512):
            chunk = faces[first*GROUP:(first+512)*GROUP].ravel()
            for axis in (0,1):
                v = xyz[chunk,axis]
                idx = np.arange(0,len(v),3*GROUP)
                low[first:first+512,axis] = np.minimum.reduceat(v,idx)
                high[first:first+512,axis] = np.maximum.reduceat(v,idx)
        self.mid,self.size = (high+low)*.5,(high-low)*.5+1.e-9

    def intersect(self,o,d):
        cx = self.mid[:,0] - o[0]
        cy = self.mid[:,1] - o[1]
        u,v = self.size.T
        ok = ((abs(cx-.5*d[0])<=u+.5*abs(d[0])) &
              (abs(cy-.5*d[1])<=v+.5*abs(d[1])) &
              (abs(cx*d[1]-cy*d[0])<=u*abs(d[1])+v*abs(d[0])))
        at = (np.flatnonzero(ok)[:,None]*GROUP + np.arange(GROUP)).ravel()
        return clip(self.faces[at[at<len(self.faces)]], self.xyz, o, d)

    def sight(self, x, y, length, angle, tilt):
        bearing = np.radians(angle)
        origin = np.array([x,y])
        dr = np.cos(np.radians(tilt))*length
        d = np.array([np.sin(bearing),-np.cos(bearing)])*dr
        assert (abs(origin+d)<19199.).all()
        ids,base,step,start,stop = self.intersect(origin,d)
        pts = self.xyz[ids]
        sea = self.wet[ids]
        steps = np.r_[0.,STEPS]
        intervals = ((steps[:,None]>=start-1.e-11)&(steps[:,None]<=stop+1.e-11))
        assert intervals.any(axis=1).all()
        selected = intervals.argmax(axis=1)
        sampled = pts[selected]
        bary = base[selected] + step[selected]*steps[:,None]
        dsq = np.sum((origin+steps[:,None,None]*d - sampled[:,:,:2])**2,axis=2)
        water = sea[selected,dsq.argmin(axis=1)]
        heights = np.sum(bary*sampled[:,:,2],axis=1)
        h = max(0.,heights[0]) if water[0] else heights[0]
        if h < 0.:
            raise ValueError('target underwater')
        vals = np.where(water,0.,heights)
        rise = max(length*np.sin(np.radians(tilt)), np.max((vals[1:]-h)/STEPS)+.015*length)
        f,z = exact(pts,sea,base,step,start,stop)
        valid = f>1.e-10
        return heights[0],rise,f[valid],z[valid]-h


def poses(sites):
    for i,(_,x,y,d,a,t) in enumerate(sites):
        yield ('default',i,x,y,d,a,t)
        if i==4:
            for j in (1,3):
                for kind,scale in [('near',.23),('far',1.)]:
                    yield (f'{kind}-{j}',i,x,y,d*scale,a+167*((j+1)//2),t)
        # Island and Interior share one center. Evaluate both, deduplicate in aggregate.
        for a in range(0,360,30):
            for t in (9,15):
                for d in (175,350,1550):
                    yield ('stress',i,x,y,d,a,t)


def report(seed,sites,both):
    rows,summary = [],[]
    for pose in poses(sites):
        kind,i,x,y,d,a,t = pose
        rise = max(both[k][pose][1] for k in MESHES)
        run = d*np.cos(np.radians(t))
        tilt = np.degrees(np.arctan2(rise,run))
        D = np.hypot(rise,run)
        for key in MESHES:
            h,_,frac,rel = both[key][pose]
            j = (rel - frac*rise).argmax()
            excess = rel[j] - frac[j]*rise
            rows.append(dict(seed=seed,version=key,site=i,trial=kind,angle=a,tilt=t,
                             request_m=d,range_m=round(D,3),actual_deg=round(tilt,6),
                             height_m=round(h,6),excess_m=round(excess,6),
                             offset_m=round(frac[j]*run,3),
                             min_deg=round(np.degrees(np.arctan2(max(rel/frac),run)),6)))
    for key in MESHES:
        for i,site in enumerate(sites):
            entries = [r for r in rows if r['version']==key and r['site']==i and r['trial']=='stress']
            worst = max(entries,key=lambda r:r['excess_m'])
            summary.append(dict(seed=seed,version=key,site=i,site_name=site[0],n=len(entries),
                                blocked_1cm=sum(r['excess_m']>.01 for r in entries),
                                blocked_1m=sum(r['excess_m']>1 for r in entries),
                                max_excess_m=worst['excess_m'],offset_m=worst['offset_m'],
                                angle=worst['angle'],tilt=worst['tilt'],request_m=worst['request_m'],
                                actual_deg=worst['actual_deg'],min_deg=worst['min_deg']))
    return rows,summary


def test_log(land,seed,rows):
    selected = [r for r in rows if r['trial']!='stress']
    logs = {}
    for width in ('1280','390'):
        path = land/f'{seed}-{width}-checks.json'
        if not path.exists():
            continue
        checks = json.loads(path.read_text())['tests']
        diff = [0.,0.]
        for a in checks:
            if a['preset']==-1:
                continue
            kind = a['trial'] if a['trial'].startswith(('near-','far-')) else 'default'
            found = [r for r in selected if (r['trial'],r['version'],r['site'])==(kind,a['id'],a['preset'])]
            assert len(found)==1
            b = found[0]
            diff = [max(diff[0],abs(a['elev']-b['height_m'])),max(diff[1],abs(a['tilt']-b['actual_deg']))]
        if max(diff)>1.e-5:
            raise ValueError(f'camera mismatch {seed} {width} {diff}')
        logs[width] = dict(max_height_m=diff[0],max_angle_deg=diff[1],sha256=digest(path))
    return logs


def run(out,land):
    out.mkdir(exist_ok=True,parents=True)
    now = time.perf_counter()
    for src in (land/'original-range.js',HERE.parent/'landscape/replay/original-range.js'):
        if src.is_file() and digest(src)!=VIEWER:
            raise ValueError('unexpected original viewer')
    evidence = dict(viewer=VIEWER)
    rows,summary = [],[]
    for seed in SEEDS:
        sites = json.loads((land/f'G13-{seed}.json').read_text())['sites']
        both = {}
        for key in MESHES:
            name = f'{key}-{seed}'
            meta,surface = payload(land,name)
            evidence[name] = meta['sha256']
            both[key] = {p:surface.sight(*p[2:]) for p in poses(sites)}
            del surface
            print(name, round(time.perf_counter()-now,1), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  flush=True)
        test,grouped = report(seed,sites,both)
        evidence[seed] = test_log(land,seed,test)
        rows.extend(test)
        summary.extend(grouped)
    table(out/'camera.csv',[r for r in rows if r['trial']!='stress'])
    table(out/'sweep.csv',summary)
    table(TEMP/'all-poses.csv',rows)
    save_json(out/'geometry.json',evidence)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    cli.add_argument('--land',type=Path,default=LAND)
    config = cli.parse_args()
    run(config.out,config.land)
