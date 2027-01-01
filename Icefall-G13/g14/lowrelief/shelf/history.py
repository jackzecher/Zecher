"""Ocean, ice and pond on the dated 80 m snapshots. No assumption of continuous coverage."""
import numpy as np
from scipy import ndimage as ndi
from tins import check


def overlap(x):
    """Intersect the inner 288×288 80 m cells with the common 384×384 60 m grid."""
    check(x.shape==(320,320),'archive width')
    y=x[16:-16,16:-16]
    a=np.repeat(np.repeat(y,4,axis=0),4,axis=1).reshape(384,3,384,3)
    out=a.mean((1,3),dtype=np.float64)
    check(abs(out.sum()*3600.-y.sum(dtype=np.float64)*6400.)<.001,'raster area')
    return out


def ocean(b,h,level,diagonal=True):
    """Flood from the archived frame's submerged edge. Mimic engine/land.cpp, function route."""
    submerged=(b<level)&(h<1.12*(level-b))
    seed=submerged.copy()
    seed[1:-1,1:-1]=False
    return ndi.binary_propagation(seed,mask=submerged,
                                  structure=ndi.generate_binary_structure(2,2 if diagonal else 1))


def ever(values):
    return np.logical_or.reduce(values)


def consecutive(values):
    return ever(values[1:]&values[:-1])


def read(path):
    rows={}
    with np.load(path,allow_pickle=False) as f:
        known=f['t']
        check(known.shape==(121,) and np.all(np.diff(known)>0),'timeline')
        i=known>=-140000
        t=known[i]
        sea=f['sea'][i]
        check((t[0],t[-1])==(-138750,0) and -22000 in t and -6800 in t,'date sampling')
        for k in ('bed','pond','ice'):
            v=rows[k]=f[k][i,::-1,:]
            check(v.shape==(len(t),320,320) and np.isfinite(v).all(),'history values')
    return t,sea,rows['bed'],rows['pond'],rows['ice']


def weights(mask):
    """Fraction of each 80 m cell covered by a 60 m selection."""
    check(mask.shape==(384,384),'wrong grid')
    w=np.zeros((320,320))
    v=np.repeat(np.repeat(mask,3,axis=0),3,axis=1)
    w[16:-16,16:-16]=v.reshape(288,4,288,4).mean((1,3))
    check(abs(w.sum()*6400.-mask.sum()*3600.)<.001,'reverse area')
    return w


def main(path,focus=None):
    t,level,bed,pond,ice=read(path)
    edge=np.ones((320,320),bool)
    edge[1:-1,1:-1]=False
    masks=[]
    fixed=[]
    four=[]
    warm=[]
    for b,i,sea in zip(bed,ice,level,strict=True):
        b=b.astype(float)
        masks.append(ocean(b,i,sea))
        fixed.append(ocean(b,i,0.))
        four.append(ocean(b,i,sea,False))
        warm.append(ocean(b,0.,sea))
    sea,zeros,corners,noice=map(np.stack,(masks,fixed,four,warm))
    check(not np.any(corners&~sea) and not np.any(sea&~noice),'connectivity nesting')
    icy=ice>5
    standing=(pond>.05)&~icy&~sea
    above=(bed>level[:,None,None])&~sea
    dry=above&~icy&~standing
    q22=int(np.where(t==-22000)[0].item())
    q6=int(np.where(t==-6800)[0].item())
    check(level[q6]==level[-1]==0.,'modern datum')
    out={}
    for cut,period in ((0,'cycle'),(q22,'late'),(q6,'stable')):
        stop=slice(cut,-1)
        prior=sea[stop]
        raw=dict(any=ever(prior),adjacent=consecutive(prior),
                 emerged=ever(prior)&dry[-1],at_start=sea[cut],four=ever(corners[stop]),
                 noice=ever(noice[stop]),fixed_zero=ever(zeros[stop]),
                 pond=ever(standing[stop]),ice=ever(icy[stop]),all_above=above[cut:].all(axis=0),
                 all_dry=dry[cut:].all(axis=0))
        for name,array in raw.items():
            out[period+'_'+name]=overlap(array)
    peak=int(level.argmax())
    check((level>0).sum()==1 and t[peak]==-124750,'highstand identity')
    without=ever(sea[(t<0)&(level<=0.)])
    out['cycle_omit_high']=overlap(without)
    out['cycle_only_high']=overlap(sea[peak]&~without)
    out['cycle_high']=overlap(sea[peak])
    out['cycle_high_fixed']=overlap(zeros[peak])
    check(np.max(abs(out['cycle_any']-out['cycle_omit_high']-out['cycle_only_high']))<1e-10,
          'highstand split')
    out['current_ocean']=overlap(sea[-1])
    out['current_pond']=overlap(standing[-1])
    out['current_ice']=overlap(icy[-1])
    out['late_zero_start']=overlap(zeros[q22])
    out['late_hdiff']=overlap(bed[-1].astype(float)-bed[q22])
    out['late_final']=overlap(bed[-1])
    out['stable_hdiff']=overlap(bed[-1].astype(float)-bed[q6])
    out['late_pond_start']=overlap(standing[q22])
    out['late_ice_start']=overlap(icy[q22])
    timeline=[dict(year=int(tm),sea_m=float(z),edge_away_from_sea=int((~mask&edge).sum()))
              for tm,z,mask in zip(t,level,sea,strict=True)]

    for name,mask in (focus or {}).items():
        w=weights(mask)
        if w.sum()==0:
            continue
        w/=w.sum()
        for j,entry in enumerate(timeline):
            for k,v in (('bed_m',bed),('sea',sea),('fixed',zeros),('pond',standing),('ice',icy)):
                entry[name+'_'+k]=float((w*v[j]).sum())
        check(abs(timeline[-1][name+'_bed_m']-out['late_final'][mask].mean())<1e-8,
              'sampling adjoint')
        check(abs(timeline[q22][name+'_sea']-out['late_at_start'][mask].mean())<1e-8,
              'shoreline adjoint')
    return out,timeline
