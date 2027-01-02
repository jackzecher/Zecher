"""Independent reduction of all archived ordinary primary cases on both days."""
from pathlib import Path
import argparse
import numpy as np
from model import C,S,F,REAL,layout
from patches import HERE,DEFAULT,mesh
from field import inputs
from report import records,table
from connectivity import near_edges
from pond_capacity import network,controls


def reduce(work,evidence):
    controls()
    data=inputs(work)
    descriptions=[]
    witnesses=[]
    for t in records(work):
        if t['variant']!='primary' or t['day'] is None:
            continue
        key=t['key']
        if t['status']!='integrated':
            descriptions.append(dict(key=key,status=t['status']))
            continue
        seed=t['seed']
        item=data[seed,t['label'],t['radius']]
        original=mesh(work,seed,item,1,True)
        m=layout(mesh(work,seed,item,2,True))
        near=np.zeros(len(m.bc),bool)
        near[m.boundary]=near_edges(original,m)
        with np.load(work/(key+'.npz')) as f:
            state=f['state_3'].astype(REAL)
            z=m.x[m.t,2].astype(REAL)+3.*state[:,S.B0:].reshape(-1,2,3).sum(1)/m.area[:,None]
            depth=f['column_3'][:,C.Depth].astype(REAL)
            out=f['face_3'][:,F.SendV]
        current=t['observations'][3]['total_in']
        prior=t['observations'][2]['total_in']
        for wet in (False,True):
            for remote in (False,True):
                mask=(m.bc==1)&(~near if remote else True)
                at=dict(key=key,wet=int(wet),remote=int(remote))
                stats,cut=network(m,z,depth,t['cap'],wet,remote,near)
                descriptions.append(dict(**at,status=t['status'],**stats,offered=t['rate'],
                               at_source=current/120.,at_source_late=(current-prior)/90.,
                               exited=out[mask].sum()/90.))
                for k,i,l,q,width in cut:
                    witnesses.append(dict(**at,edge=k,tail=i,head=l,width=width,capacity=q))
    table(evidence/'pond-ordinary.csv',descriptions,False)
    table(evidence/'pond-ordinary-cuts.csv.gz',witnesses,False)
    print(len(descriptions),'observations and',len(witnesses),'cut edges')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    reduce(arg.work,arg.evidence)
