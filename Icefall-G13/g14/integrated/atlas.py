"""Encode native island triangles and registered physical fields for local use."""
import argparse, base64, gzip, hashlib, json, os, sys
from pathlib import Path
import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates
from audit import HOME, SEEDS, YEAR, digest, write, rooted
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME/'validation'))
from measure import Field

class Archive:
    """Little-endian byte planes in individual gzip streams. No pickle or CDN."""
    def __init__(self):
        self.packet=[]
        self.index=[]
    def add(self,name,a,dt,delta=False):
        if not np.isfinite(a).all():raise ValueError(name)
        if dt[0] in 'iu' and (a.min()<np.iinfo(dt).min or a.max()>np.iinfo(dt).max):
            raise OverflowError(name+' '+str((a.min(),a.max())))
        a=np.ascontiguousarray(a,dtype='<'+dt).ravel()
        if delta:a=np.diff(a,prepend=np.zeros(1,dtype=a.dtype))
        buf=a.view('u1').reshape(len(a),a.dtype.itemsize).T.copy().tobytes()
        compressed=gzip.compress(buf,compresslevel=5,mtime=0)
        self.index.append([name,dt,len(a),int(delta),len(compressed)])
        self.packet.append(compressed)
    def emit(self,folder,meta):
        meta['index']=self.index
        raw=b''.join(self.packet)
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
        write(folder/'map.json',meta)
        with (folder/'map.bin').open('xb') as f:f.write(raw)
        print('compressed map bytes',len(raw),flush=True)

@njit(cache=True)
def light(xy,z,b,dx):
    # Eight horizon angles approximate visibility. Two actual horizons
    # attenuate direct illumination for the NW and NE lighting controls.
    n=len(xy)
    result=np.zeros((n,3),np.float32)
    h=len(b)
    for i in range(n):
        X,Y=xy[i,0]/dx-.5,h-.5-xy[i,1]/dx
        a=0.
        for k in range(8):
            cx,cy=np.cos(k*np.pi/4),np.sin(k*np.pi/4)
            r=1.7
            high=0.
            while r<520:
                u=X+r*cx
                v=Y-r*cy
                ix,iy=int(u),int(v)
                if ix<0 or iy<0 or ix+1>=h or iy+1>=h:break
                fu,fv=u-ix,v-iy
                sample=(1-fv)*((1-fu)*b[iy,ix]+fu*b[iy,ix+1])+fv*((1-fu)*b[iy+1,ix]+fu*b[iy+1,ix+1])
                high=max(high,(sample-z[i])/(r*dx))
                r+=max(1.,.11*r)
            a+=high**2/(1+high**2)
            if k==3 or k==1:result[i,1 if k==3 else 2]=np.arctan(high)
        result[i,0]=max(0.,1.-a/8.)
    return result

def formation(archive,folder):
    path=folder/'stage6-hist.npz'
    with np.load(path,allow_pickle=False) as h:
        t=h['t']
        targets=[-10500000,-9000000,-8000000,-7000000,-6000000,-5000000,-4000000,-3000000,
                 -2700000,-2200000,-1700000,-1200000,-900000,-600000,-400000,-200000,-140000,
                 -120000,-100000,-80000,-60000,-40000,-30000,-22000,-20000,-18000,-16000,
                 -14000,-12000,-10000,-8000,-6000,-4000,-2000,0]
        pick=np.unique([np.argmin(abs(t-d)) for d in targets])
        b=np.rint(h['bed'][pick]*5)
        ice=np.rint(h['ice'][pick]*5)
        if b.shape[1:]!=(320,320) or t[pick[-1]]!=0:raise ValueError('history dimensions')
        archive.add('paleo',b,'i2',True)
        archive.add('frozen',ice,'u2',True)
        return dict(year=t[pick].tolist(),sea=h['sea'][pick].tolist(),spacing_m=80,origin_m=6400,
                    height_step_m=.2,source_sha256=digest(path))

def encode(work,seed,folder):
    series=work/'primary'/str(seed)
    results=work/'audits'/str(seed)
    directory=results/'verified' if (results/'verified/sites.json').exists() else results
    sites=json.loads((directory/'sites.json').read_text())
    if any(row['offset_m']>60 for row in sites['prior']):raise ValueError('unregistered prior sites')
    report=json.loads((results/'audit6.json').read_text())
    path=series/'stage6.npz'
    identity=digest(path)
    with np.load(path,allow_pickle=False) as f:
        if int(f['seed'])!=seed or f['t']!=0:raise ValueError('identity')
        x={k:f[k] for k in ('xy','tri','area','R','f_bed','f_cum','f_glac','f_wear','f_river','f_marine',
           'f_slid','f_peakice','f_sed','f_rot','l_rec','l_ord','l_Q','l_H','l_mode','l_w','l_ocean')}
    xy,z,tr=x['xy'],x['f_bed'],x['tri']
    n=len(z)
    assert sites['bed_sha256']==report['bed_sha256']==hashlib.sha256(z.tobytes()).hexdigest()
    folder.mkdir(exist_ok=False,parents=True)
    archive=Archive()
    add=archive.add
    # x/y in metres from the domain centre. Preserve incident edges and face order.
    add('x',xy[:,0]-19200,'f4')
    add('y',xy[:,1]-19200,'f4')
    add('z',z,'f4')
    # Rotate vertex lists to put the smallest identifier first. Winding is unchanged.
    ids=np.arange(len(tr))
    a0=tr.argmin(axis=1)
    rot=tr[ids[:,None],(a0[:,None]+np.arange(3))%3]
    rot=rot[np.argsort(rot[:,0],kind='stable')]
    add('a',rot[:,0],'i4',True)
    add('b',rot[:,1]-rot[:,0],'i4')
    add('c',rot[:,2]-rot[:,0],'i4')
    del rot,ids,a0
    sea=x['l_ocean']>0
    land=~sea
    rec=x['l_rec']
    add('rec',rec-np.arange(n),'i4')
    add('state',np.where(sea,3,x['l_mode']),'u1')
    ice=np.where(x['l_H']>5,x['l_H'],0.)
    add('ice',ice,'f4')
    add('pond',np.where((~sea)&(x['l_mode']==2),x['l_w']-z,0.),'f4')
    add('run',x['l_Q']/YEAR,'f4')
    add('area',x['area'],'f4')
    rain=map_coordinates(x['R'],xy[:,::-1].T/240-.5,order=1,mode='nearest')
    add('rain',np.rint(rain*1000),'u2')
    for name in ['glac','wear','slid','peakice','sed','rot']:
        v=x['f_'+name]
        add(name,np.rint(4500*np.log1p(np.maximum(0.,v))),'u2')
    for name in ['river','marine','cum']:
        v=x['f_'+name]
        add(name,np.rint(3100*np.arcsinh(v)),'i2')
    basin=rooted(rec,x['l_ord'],sea)
    marine=land&sea[rec]
    basins=np.bincount(basin,x['area']*land,minlength=n)
    centroid=np.average(xy[land],axis=0,weights=x['area'][land])
    crest=int(np.argmax(z))
    print('loading aquifer, cover, parent rock',flush=True)
    with np.load(work/'supply'/f'{seed}-new.npz',allow_pickle=False) as g:
        if str(g['input_sha256'])!=identity:raise ValueError('hydro input')
        q=g['Q']/YEAR
        add('flow',q,'f4')
        add('depth',np.rint(4500*np.log1p(g['depth'])),'u2')
        add('fast',g['fast']/YEAR,'f4')
        add('returnQ',g['returns']/YEAR,'f4')
    outlet=int(np.where(marine,q,-1).argmax())
    with np.load(results/'cover.npz',allow_pickle=False) as g:
        if str(g['input_sha256'])!=identity:raise ValueError('cover input')
        for k in ('forest','grass','shrub','wet'):
            add(k,np.rint(g[k]*255),'u1')
    # Use F1's geology and calculate the contact below loose material at closing.
    sys.path.insert(0,str(work/'build/engine'))
    import world
    if Path(world.__file__).resolve()!=work.resolve()/'build/engine/world.py':raise ValueError('wrong rock model')
    geo=world.Geology(seed)
    fields=geo.at(xy)
    bedrock=z-x['f_sed']
    K,coh,cap=geo.rock(fields,bedrock,x['f_cum'])
    e=bedrock-x['f_cum']-fields['zu']-fields['warp']
    rock=np.where(cap,np.select([e<70,e<165,e<330],[3,4,5],6),
                  np.where(fields['pluton']>.5,2,np.where(fields['units']>.5,1,0)))
    add('rock',rock,'u1')
    add('erode',np.rint(4500*np.log1p(K)),'u2')
    del geo,fields
    print('calculating visibility',flush=True)
    grid=Field(xy,tr,origin=0.,n=1920,dx=20.)
    surface=np.maximum(z+ice,0.)
    vis=light(xy,surface,grid(surface),20.)
    add('sky',np.rint(255*vis[:,0]),'u1')
    add('nw',np.rint(255*vis[:,1]*2/np.pi),'u1')
    add('ne',np.rint(255*vis[:,2]*2/np.pi),'u1')
    del grid,vis
    past=formation(archive,series)
    meta=dict(seed=seed,id=identity,bed=sites['bed_sha256'],n=n,faces=len(tr),
        origin=[19200,19200],center=(centroid-19200).tolist(),
        extent=(np.array([xy[land].min(0),xy[land].max(0)])-19200).tolist(),
        pitch=20,crest=crest,land_km2=report['nonmarine_km2'],outlet=outlet,
        area_main_km2=float(basins[outlet]*1.e-6),q_main=float(q[outlet]),
        annual_outlet=report['highest_outlet']['outlet'],history=past,
        sites=sites,rock_names=['Basement','Mixed basement','Plutonic rock','Basal sandstone',
            'Limestone','Mudstone','Upper sandstone'])
    archive.emit(folder,meta)

def assemble(folder,out,season=None,ground=None,leak=None,twin=None,slope=None,section=None):
    meta=json.loads((folder/'map.json').read_text())
    raw=(folder/'map.bin').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta['compressed_sha256']
    if season:
        hydro=json.loads((season/'map.json').read_text())
        packet=(season/'map.bin').read_bytes()
        if (hydro['id']!=meta['id'] or hydro['seed']!=meta['seed'] or
            hydro['main']!=meta['outlet'] or hashlib.sha256(packet).hexdigest()!=hydro['compressed_sha256']):
            raise ValueError('wrong daily data')
        original={r[0] for r in meta['index']}
        if any(r[0] in original for r in hydro['index']):raise ValueError('duplicate field')
        raw+=packet
        meta['index']+=hydro.pop('index')
        meta['hydro']=hydro
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
    if leak:
        if not season:raise ValueError('leak test requires the matching pool register')
        test=json.loads(leak.read_text())
        budget=np.asarray(test['net_m3yr'])
        if (test['input']!=meta['id'] or test['seed']!=meta['seed'] or test['network']!=hydro['network']
            or test['pools']!=hydro['pools'] or budget.shape!=(test['pools'],)
            or not np.isfinite(budget).all() or (budget<0).sum()!=test['flow']['failed']):
            raise ValueError('wrong reservoir check')
        meta['leak']=dict(deficit=np.maximum(0.,-budget).tolist(),failed=test['flow']['failed'],
                          sha=digest(leak))
    if twin:
        if not season:raise ValueError('dry control requires a calendar')
        pair=json.loads((twin/'map.json').read_text())
        packet=(twin/'map.bin').read_bytes()
        if (any(pair[k]!=hydro[k] for k in ('id','seed','source','network','count','pools','stations'))
            or hashlib.sha256(packet).hexdigest()!=pair['compressed_sha256']):
            raise ValueError('wrong paired comparison')
        original={r[0] for r in meta['index']}
        if any(r[0] in original for r in pair['index']):raise ValueError('duplicate paired field')
        raw+=packet
        meta['index']+=pair.pop('index')
        meta['twin']=pair
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
    if ground:
        storm=json.loads((ground/'map.json').read_text())
        packet=(ground/'map.bin').read_bytes()
        if (storm['id']!=meta['id'] or storm['seed']!=meta['seed'] or storm['n']!=meta['n']
            or storm['faces']!=meta['faces'] or hashlib.sha256(packet).hexdigest()!=storm['compressed_sha256']
            or storm['sha']!=digest(folder/'map.bin')):
            raise ValueError('wrong storm data')
        original={r[0] for r in meta['index']}
        if any(r[0] in original for r in storm['index']):raise ValueError('duplicate storm field')
        raw+=packet
        meta['index']+=storm.pop('index')
        meta['storm']=storm
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
    if slope:
        if not ground:raise ValueError('the paired soil controls require the wind archive')
        extra=json.loads((slope/'map.json').read_text())
        packet=(slope/'map.bin').read_bytes()
        if (any(extra[k]!=meta[k] for k in ('seed','id','n','faces')) or extra['sha']!=digest(folder/'map.bin')
            or digest(slope/'map.bin')!=extra['compressed_sha256']):raise ValueError('slope identity')
        fields=extra.pop('index')
        names=[r[0] for r in fields]
        if len(set(names))!=len(names) or set(names)&{r[0] for r in meta['index']}:raise ValueError('slope collision')
        meta['index']+=fields
        meta['slope']=extra
        raw+=packet
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
    text=(HERE/'island.html').read_text()
    js='\n'.join((HERE/name).read_text() for name in ('field.js','season.js','storm.js','slope.js','island.js'))
    css=(HERE/'island.css').read_text()
    if section:
        values=json.loads((section/'map.json').read_text())
        packet=(section/'map.bin').read_bytes()
        if any(values[k]!=meta[k] for k in ('seed','id','n')) or digest(section/'map.bin')!=values['compressed_sha256']:
            raise ValueError('section identity')
        fields=values.pop('index')
        names=[r[0] for r in fields]
        if len(set(names))!=len(names) or set(names)&{r[0] for r in meta['index']}:
            raise ValueError('section data collision')
        meta['index']+=fields
        meta['section']=values
        raw+=packet
        meta['compressed_sha256']=hashlib.sha256(raw).hexdigest()
        text=text.replace('<div id="journey" hidden>',(HERE/'cut.html').read_text()+'<div id="journey" hidden>')
        text=text.replace('<button data-mode="past">','<button data-mode="section" id="cutMode">Section</button><button data-mode="past">')
        css+='\n'+(HERE/'cut.css').read_text()
        js=(HERE/'cut.js').read_text()+'\n'+js
    for tag,value in [('STYLE',css),('SCRIPT',js),
                      ('META',json.dumps(meta,separators=(',',':'),ensure_ascii=True).replace('<','\\u003c')),
                      ('DATA',base64.b64encode(raw).decode())]:
        assert text.count('@@'+tag+'@@')==1
        text=text.replace('@@'+tag+'@@',value)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as f:f.write(text)
    print(out,out.stat().st_size,digest(out))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('--out',type=Path)
    p.add_argument('--season',type=Path)
    p.add_argument('--ground',type=Path)
    p.add_argument('--leak',type=Path)
    p.add_argument('--twin',type=Path)
    p.add_argument('--slope',type=Path)
    p.add_argument('--section',type=Path)
    a=p.parse_args()
    if (a.ground or a.leak or a.twin or a.slope or a.section) and not a.out:p.error('extensions need an output file')
    if a.season and not a.out:p.error('--season needs an output file')
    folder=a.work/'maps'/str(a.seed)
    if a.out:assemble(folder,a.out,a.season,a.ground,a.leak,a.twin,a.slope,a.section)
    else:encode(a.work,a.seed,folder)
