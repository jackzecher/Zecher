"""Measured cross sections through the development islands' actual river routes."""
from pathlib import Path
import argparse,hashlib,tempfile
import numpy as np
from scipy.spatial import cKDTree
from audit import SEEDS,digest,write,YEAR
from gauge import read,load
from banks import path

SPAN=720.
TARGET=(20.,40.,80.)

class Faces:
    def __init__(self,b):
        self.b=b
        # The enclosing circle plus the half-span bounds every intersected triangle.
        p=b.xy[b.tri]
        xy=p.mean(axis=1)
        self.radius=float(np.linalg.norm(p-xy[:,None],axis=2).max())
        self.tree=cKDTree(xy)

    def survey(self,at,direction,span=SPAN):
        b=self.b
        assert abs(direction@direction-1.)<1.e-10
        faces=b.tri[self.tree.query_ball_point(at,span+self.radius+1.)]
        rel=b.xy[faces]-at
        side=rel@np.array([-direction[1],direction[0]])
        faces=faces[(side.min(axis=1)<=1.e-9)&(side.max(axis=1)>=-1.e-9)]
        start=faces.ravel();end=faces[:,[1,2,0]].ravel()
        u=b.xy[start]-at;v=b.xy[end]-at
        normal=np.array([-direction[1],direction[0]])
        p=u@normal;r=v@normal
        p[np.abs(p)<1.e-9]=0;r[np.abs(r)<1.e-9]=0
        cross=(p*r<0)|(p==0)
        t=np.divide(p,p-r,out=np.zeros_like(p),where=p!=r)[cross]
        i=start[cross];j=end[cross]
        def interp(array):return array[i]*(1.-t)+array[j]*t
        along=(u[cross]@direction)*(1.-t)+(v[cross]@direction)*t
        pts=np.c_[along,interp(b.f_bed),interp(b.l_ocean)]
        pts=pts[np.argsort(along,kind='stable')]
        if not len(pts):raise ValueError('outside survey')
        delta=np.diff(pts,axis=0)
        same=delta[:,0]<1.e-8
        if np.max(np.abs(delta[same,1:]),initial=0.)>1.e-5:raise ArithmeticError('inconsistent edge')
        pts=pts[np.r_[True,~same]]
        if pts[0,0]>-span+1.e-8 or pts[-1,0]<span-1.e-8:raise ValueError('short line')
        x=np.r_[-span,pts[(pts[:,0]>-span+1.e-8)&(pts[:,0]<span-1.e-8),0],span]
        return np.c_[x,np.interp(x,pts[:,0],pts[:,1]),np.interp(x,pts[:,0],pts[:,2])]

def hit(d,z,goal):
    m=np.flatnonzero(z>=goal)
    if not len(m):return None
    k=m[0]
    if k==0:return d[0]
    return d[k-1]+(d[k]-d[k-1])*(goal-z[k-1])/(z[k]-z[k-1])

def side(pts,center):
    d,z,sea=pts.T
    assert abs(d[0])<1.e-8 and abs(z[0]-center)<1.e-6 and sea[0]<.5
    z=z-center
    coast=hit(d,sea,.5)
    if coast is not None:
        q=d<coast
        z=np.r_[z[q],np.interp(coast,d,z)]
        d=np.r_[d[q],coast]
    intercept=[hit(d,z,h) for h in TARGET]
    end=intercept[-1] if intercept[-1] is not None else d[-1]
    return dict(coast_m=coast,reach_m=d[-1],intercepts_m=intercept,
                low_m=z[d<=end].min(),rise_m=z.max())

def section(pts,center):
    k=int(np.argmin(abs(pts[:,0])))
    assert abs(pts[k,0])<1.e-8
    opposite=pts[k::-1].copy()
    opposite[:,0]*=-1.
    left,right=side(pts[k:],center),side(opposite,center)
    totals=[a+b if a is not None and b is not None else None
            for a,b in zip(left['intercepts_m'],right['intercepts_m'],strict=True)]
    ratio=totals[0]/totals[2] if totals[2] is not None else None
    flags=[]
    if ratio is None:flags.append('incomplete')
    if any(x['low_m']< -1. for x in [left,right]):flags.append('lower ground')
    if any(x['intercepts_m'][0] is not None and x['intercepts_m'][0]<40. for x in [left,right]):
        flags.append('narrow support')
    return dict(left=left,right=right,widths_m=totals,ratio=ratio,flags=flags,full=not flags)

def describe(rows,primary):
    selected=lambda x:x['open'] and x['q_ls']>=30. and x.get('widths_m',[None]*3)[1] is not None and (
                         not primary or x['full'])
    pairs=[]
    for a,b in zip(rows,rows[1:]):
        if selected(a) and selected(b):
            w=b['widths_m'][1]-a['widths_m'][1]
            pairs.append([a['node'],b['node'],w])
    change=[p[-1] for p in pairs]
    return dict(eligible=sum(bool(selected(x)) for x in rows),pairs=pairs,wider=sum(bool(z>1.) for z in change),
                narrower=sum(bool(z< -1.) for z in change),same=sum(bool(abs(z)<=1.) for z in change))

def summary(rows):
    good=[x for x in rows if x.get('full') and x['open'] and x['q_ls']>=30.]
    groups={}
    for flag in (False,True):
        a=[x for x in good if (x['peak_m']>5.)==flag]
        groups['over5' if flag else 'at_most5']=dict(n=len(a),nodes=[x['node'] for x in a],
            median_ratio=np.median([x['ratio'] for x in a]) if a else None,
            median_ice_cut_m=np.median([x['ice_cut_m'] for x in a]) if a else None)
    wet=[x['water_m'] for x in rows if x['water_m']>=.05 and not x['icy']]
    return dict(n=len(rows),water=len(wet),max_depth_m=max(wet,default=None),
        any_ratio=sum(x.get('ratio') is not None for x in rows),full=len(good),shape=groups,
        all_widths=describe(rows,False),primary=describe(rows,True))

def data(w,s):
    series=w/'primary'/str(s)
    f=series/'stage6.npz'
    expected=read(series/'stage6.json')['files'][f.name]
    header=read(series/'start.json')
    if s not in SEEDS or header['model'] not in ('I5','I7') or header['seed']!=s:raise ValueError('history')
    names='xy tri f_bed f_sed f_glac f_peakice l_rec l_len l_ocean l_mode l_w l_H'.split()
    if f.exists():
        assert digest(f)==expected
        b=load(f,keys=names)
    else:
        import zstandard
        with tempfile.TemporaryFile() as tmp,f.with_suffix('.npz.zst').open('rb') as source:
            zstandard.ZstdDecompressor().copy_stream(source,tmp)
            tmp.seek(0)
            assert hashlib.file_digest(tmp,'sha256').hexdigest()==expected
            tmp.seek(0)
            b=load(tmp,keys=names)
    return b,expected,header['model']

def run(w,s,out):
    b,sha,version=data(w,s)
    flow=w/'supply'/f'{s}-new.npz'
    a=load(flow,keys=['Q','input_sha256'])
    meta=read(w/'maps'/str(s)/'map.json')
    assert sha==str(a.input_sha256)==meta['id']
    q=a.Q/YEAR
    ids,d=path(b,q)
    assert ids[0]==meta['outlet'] and np.all(b.l_ocean[ids]==0)
    assert np.all(b.l_rec[ids[1:]]==ids[:-1])
    np.testing.assert_allclose(np.diff(d),np.linalg.norm(np.diff(b.xy[ids],axis=0),axis=1),atol=1.e-6)
    faces=Faces(b)
    rows=[]
    nearest=lambda x:ids[np.argmin(abs(d-x))]
    for target in np.arange(250.,d[-1]-100.+1.e-9,250.):
        k=int(np.argmin(abs(d-target)))
        i=ids[k]
        at=b.xy[i]
        icy=bool(b.l_mode[i]==1)
        water=max(0.,b.l_w[i]-(b.f_bed[i]+b.l_H[i]))
        row=dict(target_m=target,position_m=d[k],node=i,xy=at,bed_m=b.f_bed[i],sed_m=b.f_sed[i],
                 q_ls=q[i]*1000.,open=not icy and water==0.,water_m=water,icy=icy,
                 peak_m=b.f_peakice[i],ice_cut_m=b.f_glac[i])
        rows.append(row)
        v=b.xy[nearest(d[k]-100.)]-b.xy[nearest(d[k]+100.)]
        if np.linalg.norm(v)==0:
            row['skip']='no chord'
            continue
        normal=np.array([-v[1],v[0]])/np.linalg.norm(v)
        row['left_unit']=normal
        pts=faces.survey(at,normal)
        row.update(section(pts,b.f_bed[i]))
    report=summary(rows)
    write(out,dict(seed=s,model=version,terrain=sha,mobile=digest(flow),observer=digest(Path(__file__)),
        outlet=ids[0],head=ids[-1],length_m=d[-1],n=len(ids),summary=report,stations=rows))
    print(s,version,len(rows),report['full'],report['water'],report['any_ratio'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
