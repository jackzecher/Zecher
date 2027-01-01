"""Apply the reported geography and block-selection rules to the two local development pairs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
import high as h
import compare as c


def variations(z,land):
    """All 256 block-grid starts using identical 960 m block averages and grade."""
    k=16
    orig={}
    for band,(lo,hi) in h.BANDS.items():
        orig[band]=[[],[],[]]
    listed=[]
    for i in range(k):
        for j in range(k):
            a=h.box(z,k,i,j)
            v=h.box(land,k,i,j)>=.9
            slope=h.s.angles(a,60*k)
            line=[]
            for tag,(lo,hi) in h.BANDS.items():
                values=slope[v&(a>=lo)&(a<hi)]
                orig[tag][0].append(values)
                if i==j and i%4==0:
                    orig[tag][1].append(values)
                if len(values)>=20:
                    orig[tag][2].append(float(np.median(values)))
                line.extend((int(len(values)),h.med(values)))
            listed.append(line)
    out={}
    for tag,(all_origins,diagonal,individual) in orig.items():
        out[tag]=dict(n_origins=len(individual),reported=h.med(np.concatenate(diagonal)),
                      pooled=h.med(np.concatenate(all_origins)),
                      first=h.med(all_origins[0]),
                      min_deg=round(min(individual),2) if individual else None,
                      max_deg=round(max(individual),2) if individual else None)
    return out,listed


def largest(z):
    labels,n=ndi.label(z>.5,structure=np.ones((3,3)))
    h.s.verify(n>0,'all below sea level')
    return labels==1+np.bincount(labels.ravel())[1:].argmax()


def describe(z):
    masks={'positive':z>0.,'largest':largest(z)}
    try:
        masks['centre']=h.islands.component(z)
    except ValueError:
        pass
    out={}
    a=h.s.angles(z,60)
    for name,land in masks.items():
        original,sizes=h.profile(z,land)
        out[name]=dict(original=original,sizes=sizes,local=h.local(z,land,a))
    if 'centre' not in masks:
        out['centre']={'error':'No component in the central 17 by 17 square'}
    else:
        out['same_main_component']=bool(np.array_equal(masks['centre'],masks['largest']))
    out['phases'],out['starts']=variations(z,masks['positive'])
    for band,r in out['phases'].items():
        h.s.verify(r['reported']==out['positive']['original']['960'][band],'phase mismatch')
    return out


def generate(fabric,out):
    data={}
    for seed in h.s.SEEDS:
        for role in ('G13','F1'):
            name=f'{role}-{seed}'
            score=json.loads((h.HERE.parents[1]/'fabric/evidence'/(name+'.json')).read_bytes())
            with np.load(fabric/name/'support.npz',allow_pickle=False) as archive:
                z=archive['z'].astype('<f8')
            digest=sha256(z.tobytes()).hexdigest()
            h.s.verify(digest==score['final']['elevation_sha256'],'local elevation identity')
            h.s.verify(z.shape==(384,384) and np.isfinite(z).all(),'local grid')
            d=data[name]=describe(np.maximum(z,0.))
            d['sha256']=digest
            d['reader_sha256']=h.s.digest(Path(h.__file__))
            d['gridtest_sha256']=h.s.digest(Path(__file__))
    h.s.save(out/'gridtest.json',data)


def inventory(path):
    fields=json.loads(path.read_bytes())
    roster={f'{name}-{seed}' for name in ('G13','F1') for seed in h.s.SEEDS}
    h.s.verify(roster==set(fields),'wrong local roster')
    for key,obs in fields.items():
        score=json.loads((h.HERE.parents[1]/'fabric/evidence'/(key+'.json')).read_bytes())
        h.s.verify(obs['sha256']==score['final']['elevation_sha256'],'wrong record')
        h.s.verify(obs['reader_sha256']==h.s.digest(Path(h.__file__)),'wrong reader version')
        h.s.verify(obs['gridtest_sha256']==h.s.digest(Path(__file__)),'grid observer changed')
        for j,tag in enumerate(h.BANDS):
            series=[row[2*j+1] for row in obs['starts'] if row[2*j]>=20]
            phase=obs['phases'][tag]
            h.s.verify(len(obs['starts'])==256 and len(series)==phase['n_origins'],'block lattice')
            if series:
                h.s.verify(phase['min_deg']==min(series) and phase['max_deg']==max(series),'phase range')
    return fields


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('fabric',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    generate(args.fabric,args.out)
    inventory(args.out/'gridtest.json')
