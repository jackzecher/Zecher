"""Re-observe the two original sets of six sites on both development terrains."""
import argparse,json
from pathlib import Path
import numpy as np
from audit import SEEDS,digest,write
from fine_native import fine,measure,plane_test,sample

def observe(s,w,ref):
    state=w/'primary'/str(s)/'stage6.npz'
    a=json.loads(ref.read_text())
    h=digest(state)
    if a['source']!=h or a['reference']!=measure.check_reference():raise ValueError('changed reference')
    with np.load(state) as f:
        if int(f['seed'])!=s or float(f['t'])!=0:raise ValueError('wrong date')
        return (f['xy'],f['tri'],f['f_bed']),a

def frame(ref,terrain,self_check):
    ctr={}
    grids={}
    for site in ref['sites']:
        k=site['n']
        if site['node'] is None:continue
        xy=ref['trace'][k]['center']
        ctr[k]=xy
        np.testing.assert_allclose(xy,np.array([site['x'],site['y']])+ref['offset_m'],rtol=0.,atol=1.e-9)
        z,idx=sample(*terrain,*xy,site['N'],site['dx'])
        grids[k]=z.astype('<f4')
    r=fine.measure(ref['sites'],grids)
    if self_check:
        if r['result']!=ref['result'] or r['detail']!=ref['detail']:raise ArithmeticError('self check')
    return dict(centres=ctr,result=r['result'],
        grid_sha256={k:v['grid_sha256_f32le'] if v else None for k,v in r['detail'].items()})

def run(s,first,second,out):
    plane_test()
    w=[first,second]
    data=[observe(s,x,x/'audits'/str(s)/'fine-native.json') for x in w]
    result={}
    for i,key in enumerate(['earlier','later']):
        for j,place in enumerate(['earlier','later']):
            r=frame(data[i][1],data[j][0],i==j)
            result[key+'_sites_on_'+place]=r
            print(s,key,place,[[d['ratio'] for d in r['result'][k].values()] for k in ['rank','random']],flush=True)
    write(out,dict(seed=s,terrains=[a['source'] for t,a in data],code=digest(Path(__file__)),cross=result))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('s',type=int,choices=SEEDS)
    for k in ('first','second','out'):p.add_argument(k,type=Path)
    run(**vars(p.parse_args()))
