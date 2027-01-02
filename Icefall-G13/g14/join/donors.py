"""Read historical stations and water on the original axis. No dynamics."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from field import terrain,recover,SOURCE,TIMES
from model import N,REAL,WORK,EVIDENCE,HERE,INPUT,rows,table,emit,read,signature


def banks():
    sources={}
    lookup={}
    for name in ['281115-sections.csv.gz','321492-sections.csv.gz','pond-sections.csv.gz']:
        sources[name]=signature(SOURCE/name)
        for r in rows(SOURCE/name):
            if float(r['at'])!=120.:
                continue
            tag=(r['key'],float(r['station']))
            lookup.setdefault(tag,[]).append(r)
    return sources,lookup


def axis(m,d):
    line=m.parent.old[1]
    along=line/np.linalg.norm(line)
    coords=np.asarray([i*line/d for i in range(d+1)])
    ids=[]
    for x in coords:
        matches=np.flatnonzero(np.linalg.norm(m.x[:,:2]-x,axis=1)<1.e-8)
        ids.append(matches.item())
    assert ids[0]==int(m.parent.center)
    for i,j in zip(ids[:-1],ids[1:]):
        assert np.sum((np.sort(m.conn[:,:2],axis=1)==sorted((i,j))).all(1))==1
    return np.asarray(ids),along


def trace(m,node,ids,t):
    q=t*(len(ids)-1)
    p=min(int(q),len(ids)-2)
    f=REAL(q-p)
    i,j=ids[p:p+2]
    a,b=node[[i,j],N.Depth]
    u,v=node[[i,j],N.Ux:N.Uy+1]
    x,y=m.x[[i,j],2].astype(REAL)
    bed=x*(1.-f)+y*f
    if a>0. and b>0.:
        h=a*(1.-f)+b*f
        velocity=u*(1.-f)+v*f
    elif a>0.:
        h=max(0.,a-max(a,y-x)*f)
        velocity=u
    elif b>0.:
        h=max(0.,b-max(b,x-y)*(1.-f))
        velocity=v
    else:
        h=0.
        velocity=np.zeros(2)
    return bed,h,velocity


def survey(c,m,r,old):
    d=c['division']
    ids,along=axis(m,d)
    across=np.array([-along[1],along[0]])
    ref=c['old'].replace('-d'+str(d)+'-','-d2-').replace('-25-','-50-')
    out=[]
    for j,time in enumerate(TIMES):
        for t in [0.,.25,.5,.75]:
            z,h,v=trace(m,r.node[j],ids,t)
            if t==0.:
                assert h==r.node[j,ids[0],N.Depth]
            a=dict(key=c['key'],at=time,station=t,donor=m.parent.ids[ids[0]],
                   z=z,depth=h,wet=int(h>0.),mm=int(h>.001))
            out.append(a)
            if h:
                a.update(stage=z+h,along=v@along,lateral=v@across,unit_q=h*(v@along),
                         log_depth=np.log10(h))
            if t==0.:
                continue
            samples=old[ref,t]
            assert len(samples)==2 and {s['side'] for s in samples}=={'1','-1'}
            np.testing.assert_allclose(z,[float(s['old_axis']) for s in samples],atol=1.e-8,rtol=1.e-9)
            complete=all(int(s['complete']) for s in samples)
            a.update(source=ref,complete=int(complete))
            if not complete:
                continue
            edge=min(float(s['old_bank']) for s in samples)
            crest=min(float(s['old_crest']) for s in samples)
            datum=float(samples[0]['datum'])
            a.update(datum=datum,bank=edge,crest=crest,original_gap=datum-edge,
                     historical_open=int(datum-edge>.05))
            if h:
                a.update(gap=z+h-edge,passage=z+h-crest,exposed=int(z+h-edge>.05),
                         over_crest=int(z+h-crest>.05))
    return out


def run(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    signatures,lookup=banks()
    records=[]
    for c,r in zip(ref['cases'],manifest['records'],strict=True):
        assert c['key']==r['key']
        if 'snapshot' in r:
            records.extend(survey(c,terrain(c,inputs),recover(r,work),lookup))
    table(evidence/'donors.csv.gz',records)
    emit(evidence/'donors.json',dict(sources={k:signature(HERE/k) for k in ('donors.py','OBSERVE.md')},
                    history=signatures,manifest=signature(evidence/'manifest.json')))
    print(len(records),'donor and station observations')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.evidence,opts.work,opts.inputs)
