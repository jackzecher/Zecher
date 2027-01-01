"""Account for every visible first crossing at the registered gauge in years 3 to 5."""
from pathlib import Path
import argparse
import json
import numpy as np


def witness(release, root, s, mode='overburden'):
    d=root/str(s)
    plan=json.loads((d/'matched.json').read_text())
    target=plan['first']
    with np.load(d/'domain.npz') as a:
        idx,inc,ix=a['idx'],a['inc'],a['ix']
    with np.load(release/str(s)/'stage6.npz') as a:
        incoming=np.flatnonzero(a['l_rec'][inc]==target)
    k=int(np.searchsorted(idx,target))
    assert idx[k]==target
    with np.load(d/f'{mode}-tags.npz') as a:
        np.testing.assert_array_equal(idx,a['idx'])
        starts,flow,water,cross=a['starts'],a['flow'],a['water'],a['cross']
    out=[]
    for yr in range(2,5):
        days=np.flatnonzero(starts[yr*365:(yr+1)*365,k])
        if not len(days):continue
        with np.load(d/f'geo-{mode}-{yr}.npz') as a, np.load(d/f'inputs-{yr}.npz') as b:
            rec,ice,edges,local=a['rec'],b['wet'],b['edges'],b['local']
        for day in days:
            t=yr*365+day
            donors=np.flatnonzero(rec[day+1]==k)
            assert k not in donors
            hidden=set(ix[ice[day]>0].tolist())
            upstream=[dict(node=int(idx[i]),hidden=int(idx[i]) in hidden,
                           litres_s=float(flow[t,i])*1000) for i in donors]
            upstream+=[dict(node=int(inc[i]),hidden=False,litres_s=float(edges[day,i])/86.4) for i in incoming]
            assert all(v['hidden'] or v['litres_s']<8 for v in upstream)
            assert target not in hidden and cross[t].sum()>=691.2
            delta=float(water[t-1,k])-float(water[t,k])
            supplied=sum(v['litres_s'] for v in upstream)+(float(local[day,k])+delta)/86.4
            output=float(cross[t].sum())/86.4
            np.testing.assert_allclose(supplied,output,rtol=2e-6,atol=1e-5)
            out.append(dict(year=yr+1,day=int(day+1),donors=upstream,
                        local_litres_s=float(local[day,k])/86.4,drawdown_litres_s=delta/86.4,
                        output_litres_s=output,residual_litres_s=supplied-output))
    return dict(seed=s,site=target,mode=mode,first_days=out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('release',type=Path)
    p.add_argument('root',type=Path)
    args=p.parse_args()
    print(json.dumps([witness(args.release,args.root,s) for s in (281115,321492)],
                     indent=1,allow_nan=False))
