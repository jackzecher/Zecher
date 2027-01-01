"""Compare the same observation footprint after changing stage or lateral span."""
import hashlib,json,argparse
from pathlib import Path
import numpy as np

def compare(root,group):
    out={}
    for bed in ('curve','ref'):
        for seed in ('281115','321492'):
            a=root/bed/seed
            b=root/group/bed/seed
            cfg=[json.loads((p/'manifest.json').read_text()) for p in (a,b)]
            if cfg[0]['sites']!=cfg[1]['sites'] or any(c['seed']!=int(seed) for c in cfg):
                raise ValueError('different survey')
            if (cfg[0]['viewer_sha256']==cfg[1]['viewer_sha256'])!=(group=='wide'):
                raise ValueError('different viewer')
            if [c['width_factor'] for c in cfg]!=[1,2 if group=='wide' else 1]:raise ValueError('span')
            record={}
            for dx in (10,5):
                n=0
                rows=[]
                for k in range(12):
                    name=f'{k:02d}-{dx}.npz'
                    with np.load(a/name) as x,np.load(b/name) as y:
                        for f in ('position','i','t','q','slope','half_width','along','down','dx'):
                            np.testing.assert_array_equal(x[f],y[f])
                        q=x['across']
                        margin=(len(y['across'])-len(q))//2
                        sub=slice(margin,margin+len(q))
                        np.testing.assert_allclose(q,y['across'][sub],rtol=0.,atol=1.e-10)
                        n+=x['z'].size
                        row={}
                        for f in ('z','lead_clast','display_depth'):
                            diff=abs(x[f].astype(float)-y[f][sub])
                            row[f]=(int(np.count_nonzero(diff)),float(diff.max()))
                        rows.append(row)
                record[dx]={'pixels':n,'differing':{f:sum(r[f][0] for r in rows) for f in rows[0]},
                            'max':{f:max(r[f][1] for r in rows) for f in rows[0]}}
            out[f'{bed}-{seed}']=dict(reference=cfg[0]['viewer_sha256'],other=cfg[1]['viewer_sha256'],panels=record)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('group',choices=['wide','same'])
    args=p.parse_args()
    print(json.dumps(compare(args.root,args.group),indent=1,allow_nan=False))
