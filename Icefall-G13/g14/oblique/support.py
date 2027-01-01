"""Count the native TIN faces visible in 100-pixel squares at fixed viewer magnifications."""
import argparse
import json
from pathlib import Path
import resource

import numpy as np
from PIL import Image, ImageDraw
from oblique import TEMP, LAND, SEEDS, rows, table, digest, PAPER, INK, MUTED, font
from sight import GROUP, MESHES, payload
from footprint import ray, pick

COORD = np.arange(100)-49.5
TARGET = np.stack((*np.meshgrid(COORD, COORD), np.ones((100,100))), axis=2)


def coarse(mesh, eye, proj, sea, near):
    """Cull only groups entirely outside a frustum plane, with a 1 mm margin."""
    if not hasattr(mesh,'z_bounds'):
        lo,hi = np.empty((2,len(mesh.mid)))
        for b in range(0,len(lo),512):
            block = mesh.faces[b*GROUP:(b+512)*GROUP]
            values = mesh.xyz[block,2].ravel()
            at = np.arange(0,len(values),3*GROUP)
            lo[b:b+512] = np.minimum.reduceat(values,at)
            hi[b:b+512] = np.maximum.reduceat(values,at)
        mesh.z_bounds = lo,hi
    lo,hi = mesh.z_bounds
    if sea:
        lo=hi=np.zeros(len(mesh.mid))
    ok = np.ones(len(mesh.mid),bool)
    forward = proj[:,2]
    planes = [(forward,near)]+[(50.*forward+s*proj[:,a],0.) for s in (-1.,1.) for a in (0,1)]
    for v,c in planes:
        hi_xy = (mesh.mid-eye[:2])@v[:2]+mesh.size@abs(v[:2])
        top = (hi if v[2]>=0 else lo)-eye[2]
        ok &= hi_xy + top*v[2] + .001*np.linalg.norm(v) >= c
    indices=(np.flatnonzero(ok)[:,None]*GROUP+np.arange(GROUP)).ravel()
    return indices[indices<len(mesh.faces)]


def candidates(mesh, eye, proj, sea, near):
    # A conservative homogeneous clip before solving each face. No far clipping here.
    indices = coarse(mesh,eye,proj,sea,near)
    for k in range(0,len(indices),16384):
        j = indices[k:k+16384]
        f = mesh.faces[j]
        if sea:
            j = j[mesh.wet[f].any(axis=1)]
        if not len(j):
            continue
        xyz = mesh.xyz[mesh.faces[j]]
        if sea:
            xyz[:,:,2] = 0.
        H = (xyz-eye)@proj
        Z = H[:,:,2]
        keep = (Z>=near).any(axis=1)
        for axis in [0,1]:
            for sign in [-1,1]:
                keep &= (H[:,:,axis]*sign<=50.*Z).any(axis=1)
        for ident,P in zip(j[keep],H[keep]):
            yield int(ident),P


def render(mesh,center,angle,pitch,slant,unit):
    """Solve [u,v,1] = barycentric @ homogeneous vertices / depth at each pixel center."""
    eye,forward = ray(center,angle,pitch,slant,(0.,0.))
    right,up = (ray(center,angle,pitch,slant,e)[1]-forward for e in ((1.,0.),(0.,1.)))
    projection = np.stack((right/unit,up/unit,forward),axis=1)
    near = max(.5,.0007*slant)
    depth = np.full((100,100),np.inf)
    owner = np.zeros((100,100),int)
    for sea in (False,True):
        for idx,P in candidates(mesh,eye,projection,sea,near):
            if abs(np.linalg.det(P))<1.e-12:
                continue
            dest = np.s_[:,:]
            if P[:,2].min()>0.:
                xy = P[:,:2]/P[:,2:]+49.5
                i,j = np.maximum(np.ceil(xy.min(axis=0)-1.e-8).astype(int),0)
                k,l = np.minimum(np.floor(xy.max(axis=0)+1.e-8).astype(int),99)
                if k<i or l<j:
                    continue
                dest = np.s_[j:l+1,i:k+1]
            w = TARGET[dest]@np.linalg.inv(P)
            inv = w.sum(axis=2)
            d = np.divide(1.,inv,out=np.zeros_like(inv),where=inv>0.)
            hit = ((w>=-1.e-13).all(axis=2) & (d>=near) & (d<=160000.) & (d<depth[dest]))
            if sea:
                ids = mesh.faces[idx]
                hit &= ((w@mesh.wet[ids]>=.001*inv)&(w@mesh.xyz[ids,2]<=0.))
            owner[dest][hit] = -(idx+1) if sea else idx+1
            depth[dest][hit] = d[hit]
    return owner,depth


def audit(mesh,center,angle,pitch,slant,unit,depth):
    errors = []
    for i in (0,49,99):
        for j in (0,50,99):
            eye,d = ray(center,angle,pitch,slant,unit*TARGET[i,j,:2])
            xyz = pick(mesh,eye,d,slant)
            if xyz is None:
                if depth[i,j]<=1.02*slant:
                    raise ValueError('unexpected hit')
                continue
            errors.append(np.linalg.norm(eye+d*depth[i,j]-xyz))
    if max(errors,default=0.)>.0001:
        raise ValueError('unmatched hits')
    return len(errors), round(max(errors,default=0.),10)


def summarize(mesh,owner):
    ids,num = np.unique(owner[owner!=0],return_counts=True)
    order = np.argsort(-num)
    ids,num = ids[order],num[order]
    if num.sum()<5000:
        raise ValueError('insufficient coverage')
    v = mesh.xyz[mesh.faces[abs(ids)-1],:2]
    u,w = v[:,1]-v[:,0],v[:,2]-v[:,0]
    areas = .5*abs(u[:,0]*w[:,1]-u[:,1]*w[:,0])
    return dict(faces=len(ids),sea_px=int((owner<0).sum()),missing_px=int((owner==0).sum()),
                largest_px=int(num[0]),to_half=int(np.searchsorted(np.cumsum(num),5000)+1),
                largest_face_plan_m2=round(areas[0],2),
                pixel_median_plan_m2=round(np.median(np.repeat(areas,num)),2))


def plate(out,views):
    image = Image.new('RGB',(948,806),PAPER)
    d = ImageDraw.Draw(image)
    d.rectangle((0,0,948,86),fill=INK)
    d.text((18,10),'How much of the view does one triangle cover?',fill=PAPER,font=font(26))
    d.text((18,51),'F1 close approach    ·    central 100 × 100 pixels, enlarged 2×    ·    projection before shading',
           fill=PAPER,font=font(17))
    stops = np.asarray([[241,234,197],[177,217,192],[67,163,154],[8,89,107],[12,32,51]])
    d.text((18,101),'Visible pixels per face',fill=INK,font=font(17))
    for i,p in enumerate(stops):
        x = 267+132*i
        d.rectangle((x,101,x+24,120),fill=tuple(p))
        d.text((x+33,102),f'{10**i:,}',font=font(16),fill=INK)
    for r,seed in enumerate(SEEDS):
        y = 141+301*r
        d.text((18,y),f'{seed}    /    smallest number of faces covering half the square',
               fill=INK,font=font(19))
        for a,width in enumerate((1280,390)):
            for b,tag in enumerate(('before','after')):
                col = 2*a+b
                x = 21+235*col
                record,owner = views[seed,width,tag]
                d.text((x,y+32),f'{width} px    /    {tag}',font=font(16),fill=MUTED)
                ids,counts = np.unique(owner,return_counts=True)
                values = np.log10(counts[np.searchsorted(ids,owner[::-1])])
                rgb = np.stack([np.interp(values,np.arange(5),q) for q in stops.T], axis=2)
                rgb[owner[::-1]==0] = (255,255,255)
                tile = Image.fromarray(rgb.astype('uint8')).resize((200,200),Image.Resampling.NEAREST)
                image.paste(tile,(x,y+56))
                d.text((x,y+263),f"{record['to_half']} faces   ·   {record['slant_m']:.1f} m",
                       font=font(16),fill=INK)
    d.text((18,750),'Metres give eye-to-target distance. Different ranges and screens show different areas.',
           font=font(16),fill=INK)
    d.text((18,775),'Each pixel takes the value of its nearest visible face. The surrounding terrain is excluded.',
           font=font(15),fill=MUTED)
    image.save(out/'support.webp',lossless=True)


def run(old,modern,out):
    items = rows(out/'camera.csv')
    records,views = [],{}
    for seed in SEEDS:
        for key in MESHES:
            metadata,mesh = payload(old,f'{key}-{seed}')
            updated = json.loads((modern/f'{key}-{seed}.json').read_text())
            if metadata['sha256']!=updated['sha256']:
                raise ValueError('changed mesh')
            for tag,folder in [('before',old),('after',modern)]:
                sha = digest(folder/f'Icefall-Relief-{seed}.html')
                for width in (1280,390):
                    log = json.loads((folder/f'{seed}-{width}-checks.json').read_text())
                    if log['sha']!=sha or log['screen'][0]!=width:
                        raise ValueError('changed viewer')
                    unit = .824/min(log['screen'])
                    tests = {e['trial']:e for e in log['tests']}
                    for name,i in [('default',3),('default',4),('near-3',4)]:
                        pose = tests[f'{key}-{i}' if name=='default' else name]
                        model = tests[f'{key}-{i}']
                        r, = [a for a in items if (a['seed'],a['version'],a['trial'],int(a['site']))==
                              (seed,key,name,i)]
                        angle = float(r['angle'])
                        tilt = pose['tilt']
                        d = pose['dist']
                        assert abs(d-float(r['request_m']))<1.e-5
                        if tag=='before':
                            d *= np.cos(np.radians(float(r['tilt'])))/np.cos(np.radians(tilt))
                        center = np.array([model[j] for j in ('E','N','elev')])
                        assert np.allclose(center[:2],[pose['E'],pose['N']])
                        owner,depth = render(mesh,center,angle,tilt,d,unit)
                        tested,error = audit(mesh,center,angle,tilt,d,unit,depth)
                        records.append(dict(seed=seed,version=key,viewer=tag,width=width,site=i,
                            pose=name,slant_m=round(d,3),verified=tested,max_error_m=error,
                            **summarize(mesh,owner)))
                        if key=='F1' and name=='near-3':
                            views[seed,width,tag]=records[-1],owner
                print(seed,key,tag,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
            del mesh
    if len(records)!=48:
        raise ValueError('missing angles')
    table(out/'support.csv',records)
    plate(out,views)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=LAND)
    cli.add_argument('--modern',type=Path,default=LAND.parent/'g14-candidate')
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
