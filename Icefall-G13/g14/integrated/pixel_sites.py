"""Averaging sensitivity and the rock/loose contribution on original development patches."""
from pathlib import Path
import argparse
import numpy as np
from scipy.ndimage import gaussian_filter
from audit import write,digest,SEEDS
from gauge import read
from fine_native import sample,fine,measure
from course import data
from pixel_area import integrate,proximity
from pixel_oracle import audit

E=fine.E
D=Path(__file__).resolve().parent

def residuals(z,stock,d):
    rock=z-stock
    valid=np.zeros(z.shape,bool)
    valid[40:-40,40:-40]=True
    slope=E.angles(gaussian_filter(z,5),1)
    masks=[d<2.,(d>=2.)&(d<4.),d>=4.]
    out={}
    for scale in E.SCALES:
        fields=[q-gaussian_filter(q,scale) for q in [z,rock,stock]]
        err=np.max(abs(fields[0]-fields[1]-fields[2])[valid])
        if err>1.e-8:raise ArithmeticError('residuals')
        report={'closure_m':err,'groups':{}}
        for lo,hi in E.BANDS:
            key=f'{lo}-{hi}'
            mask=valid&(slope>=lo)&(slope<hi)
            size=int(mask.sum())
            row=dict(n=size)
            report['groups'][key]=row
            if size>=500:
                values=[abs(q[mask]) for q in fields]
                row['p75_m']=[np.quantile(v,.75) for v in values]
                denom=values[1].sum()+values[2].sum()
                row['cancel']=1-values[0].sum()/denom if denom>0 else None
            if scale==2:
                m=[abs(fields[0][mask&group]) for group in masks]
                row['count']=[len(v) for v in m]
                assert sum(row['count'])==size
                a=[np.quantile(v,.75) if len(v)>=500 else None for v in m]
                row['distance_p75_m']=a
                row['near_deep_ratio']=a[0]/a[2] if a[0] is not None and a[2] else None
        out[str(scale)]=report
    return out

def run(w,s,version,out):
    raw=D/version/f'{s}-fine.json'
    ref=read(raw)
    b,h,label=data(w,s)
    assert h==ref['source'] and label.lower()==version and ref['reference']==measure.check_reference()
    assert set(ref['trace'])=={x['n'] for x in ref['sites'] if x['node'] is not None}
    centers={}
    patches={}
    rows={}
    for site in ref['sites']:
        name=site['n']
        if site['node'] is None:continue
        xy=ref['trace'][name]['center']
        np.testing.assert_allclose(xy,np.array([site['x'],site['y']])+ref['offset_m'],atol=1.e-9,rtol=0)
        assert site['N']==600 and site['dx']==1 and int(site['seed'])==s
        v,ids=sample(b.xy,b.tri,b.f_bed,*xy,600,1.)
        centers[name]=v.astype('<f4')
        x,y=np.array(xy)-300.
        z,stock,err=integrate(b.xy,b.tri,b.f_bed,b.f_sed,x,y,600)
        patches[name]=z.astype('<f4')
        comparison=audit(b.xy,b.tri,b.f_bed,b.f_sed,x,y,z,stock)
        d=proximity(b.xy,b.tri,ids,x,y)
        assert d.min()>=0. and np.isfinite(d).all()
        rows[name]=dict(error_area_m2=err,oracle=comparison,
             pixel_difference_m=np.quantile(abs(z-v),[.5,.75,.95,1]),fields=residuals(z,stock,d))
        print(s,name,comparison['multiple'],comparison['errors'].max(),flush=True)
    baseline=fine.measure(ref['sites'],centers)
    assert baseline['result']==ref['result'] and baseline['detail']==ref['detail']
    exact=fine.measure(ref['sites'],patches)
    write(out,dict(version=version,seed=s,mesh=h,original=digest(raw),
          methods={k:digest(D/k) for k in ['pixel_sites.py','pixel_area.py','pixel_oracle.py']},
          center=baseline['result'],area=exact['result'],detail=exact['detail'],checks=rows))
    print('completed',s,out.stat().st_size)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('version',choices=['i5','i7'])
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
