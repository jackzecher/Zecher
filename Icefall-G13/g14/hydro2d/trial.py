"""Transient routing on measured terrain, without prescribed downstream water."""
import argparse,json,time,hashlib
from pathlib import Path
import numpy as np
from flume import evolve,G,HERE

def inlet_at(a):
    # Use the closest wetted band intersecting the nominal inlet at the
    # upstream end of this frame. Impose no transverse momentum. Other sides
    # can transmit water outwards only. Every missing inlet remains reported.
    dy=float(a['dx']); half=float(a['half_width'])
    depth=a['display_depth'][:,0].astype(float)
    pos=a['across']
    wet=depth>.004
    changes=np.flatnonzero(np.diff(np.r_[0,wet,0]))
    bands=[]
    for i,j in changes.reshape(-1,2):
        bands.append((abs(pos[i:j]).min(),int(i),int(j)))
    if not bands or min(bands)[0]>half:return None,dict(wet_bands=len(bands),inlet='absent')
    dist,i,j=min(bands)
    h=depth[i:j]
    area=dy*h.sum()
    vel=float(a['q'])/area
    src=np.zeros((len(depth),3))
    src[i:j,0]=h;src[i:j,1]=h*vel
    return src,dict(wet_bands=len(bands),inlet='measured',inlet_offset_m=float(dist),
        entry_area_m2=float(area),entry_mean_depth_m=float(h.mean()),entry_v_mps=vel,
        entry_Fr=float(vel/np.sqrt(G*h.mean())),entry_velocity_head_m=vel**2/(2*G))

def run(path,out,seconds,rough):
    with np.load(path) as f:
        a={k:f[k] for k in f.files}
    z=a['z'].astype(float)
    d=float(a['dx']);q=float(a['q'])
    w=float(a['half_width'])
    src,info=inlet_at(a)
    row=dict(i=int(a['i']),t=float(a['t']),q=q,dx=d,seconds=seconds,manning=rough,
             slope=float(a['slope']),half_width=w,segment_m=float(a['segment_m']),
             position=a['position'].tolist(),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
             bed_sha256=hashlib.sha256(a['z'].tobytes()).hexdigest(),**info)
    if src is None:return row
    state=np.zeros(z.shape+(3,))
    row['windows']=[]
    row['inlet_crosses_knot']=bool(row['segment_m']*row['t']<3)
    row['outlet_crosses_knot']=bool(row['segment_m']*(1.-row['t'])<3)
    row['bed_range_m']=float(np.ptp(z))
    start=time.perf_counter()
    total=np.zeros(z.shape[0])
    for j in range(4):
        previous=state
        state,r,dist=evolve(z,state,d,seconds/4.,(3,1,1,1),src,rough,band=w)
        if abs(r['inflow']-seconds*.25*q)>1.e-9*seconds*q:raise ArithmeticError('inlet flux')
        total+=dist
        entry=src[:,0]>0.
        head=z[:,0]+state[:,0,0]
        r.update(downstream_fraction=r['east']/r['inflow'],
                 along_fraction=r['inner_exit']/r['inflow'],
                 lateral_fraction=(r['south']+r['north'])/r['inflow'],
                 upstream_fraction=r['west']/r['inflow'],
                 storage_change=(r['after']-r['before'])/r['inflow'],
                 depth_change_m3=float(np.abs(state[:,:,0]-previous[:,:,0]).sum()*d*d),
                 entry_backwater_m=float(np.average((head-z[:,0]-src[:,0])[entry],weights=src[entry,0])))
        row['windows'].append(r)
    h=state[:,:,0]
    wet=h>.004
    ux=np.diff(z,axis=1)
    left=wet[:,:-1]&(state[:,:-1,1]>0.)
    right=wet[:,1:]&(state[:,1:,1]<0.)
    stopped=((ux>=h[:,:-1])&left)|((-ux>=h[:,1:])&right)
    row.update(peak_depth_m=float(h.max()),stop_face_share=float(stopped.sum()/max(1,left.sum()+right.sum())),
        volume=float(h.sum()*d*d),total_downstream_fraction=float(total.sum()/(seconds*q)),
        active_area_m2=float(wet.sum()*d*d),bed_minimum_m=float(z.min()),
        wall_s=time.perf_counter()-start)
    tmp=out/(path.stem+'.tmp.npz')
    np.savez_compressed(tmp,state=state,inlet=src,outflow=total)
    tmp.replace(out/(path.stem+'.npz'))
    return row

def batch(source,out,dx,seconds,rough):
    out.mkdir(exist_ok=True,parents=True)
    manifest=json.loads((source/'manifest.json').read_text())
    config={**manifest,'seconds':seconds,'dx_cm':dx,'rough':rough,
        'code':{k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in ['swe.cpp','flume.py','trial.py','extract.py']}}
    path=out/'configuration.json'
    if path.is_file() and json.loads(path.read_text())!=config:raise ValueError('changed trial')
    path.write_text(json.dumps(config,indent=2,allow_nan=False)+'\n')
    for j in range(len(manifest['sites'])):
        p=source/f'{j:02d}-{dx}.npz'
        dest=out/(p.stem+'.json')
        if dest.exists():
            if json.loads(dest.read_text())['source_sha256']!=hashlib.sha256(p.read_bytes()).hexdigest():raise ValueError('source changed')
            continue
        try:
            row=run(p,out,seconds,rough)
        except ArithmeticError as err:
            row=dict(error=str(err),source_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        tmp=dest.with_suffix('.part')
        tmp.write_text(json.dumps(row,indent=2,allow_nan=False)+'\n')
        tmp.replace(dest)
        print(p.stem,row.get('inlet',row.get('error')),round(row.get('wall_s',0.),1),
              ','.join(str(round(w['downstream_fraction'],3)) for w in row.get('windows',[])),flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--dx',type=int,choices=(5,10),required=True)
    cli.add_argument('--seconds',type=float,default=24.)
    cli.add_argument('--rough',type=float,default=.043)
    a=cli.parse_args()
    batch(a.source,a.out,a.dx,a.seconds,a.rough)
