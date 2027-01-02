"""Locate every final nonadjacent wet cut and compare its preceding net transfer."""
from pathlib import Path
import argparse
import csv
import gzip
import numpy as np
from model import F,C,S,REAL,layout
from patches import HERE,DEFAULT,mesh
from report import read,table
from connectivity import near_edges
from pond_geometry import files
from pond_capacity import profile,network


def witnesses(m,base,case,f,at):
    state=f['state_3'].astype(REAL)
    z=m.x[m.t,2].astype(REAL)+3.*state[:,S.B0:].reshape(-1,2,3).sum(1)/m.area[:,None]
    low=z.min(1)
    depth=f['column_3'][:,C.Depth].astype(REAL)
    history=f['face_3'].astype(REAL)
    near=np.zeros(len(m.bc),bool)
    near[m.boundary]=near_edges(base,m)
    upstream=set()
    stats,cut=network(m,z,depth,case['cap'],True,True,near,upstream)
    rows=[]
    n=len(m.t)
    for k,src,dst,q,w in cut:
        i,j,bc,a,b,c,d=m.faces[k]
        if bc==0:
            forward=i==src
        elif bc==1:
            forward=True
        else:
            forward=False
        x=m.x[m.conn[k,2:],:2]
        record=dict(key=case['key'],edge=k,kind=int(bc),start_x=x[0,0],start_y=x[0,1],
                    end_x=x[1,0],end_y=x[1,1],length=m.length[k],width=w,capacity=q)
        first=(z[i,a],z[i,b],low[i],depth[i])
        second=(z[j,c],z[j,d],low[j],depth[j]) if j>=0 else None
        record['unrestricted']=profile(m.length[k],case['cap'],first,second,False)[1]
        for name,arr in [('up',first if forward else second),('down',second if forward else first)]:
            if arr is not None:
                a,b,u,h=arr
                record[name+'_start']=a
                record[name+'_end']=b
                record[name+'_head']=u+h
                record[name+'_margin']=(u-min(a,b))+h
        row=history[k,:6].reshape(2,3)
        signed=row if forward else row[::-1]
        for name,(plus,minus) in zip(('water','sand','granules'),signed.T):
            record[name+'_forward']=plus
            record[name+'_back']=minus
            record[name+'_net']=plus-minus
        rows.append(record)
    fixed=sum(r['water_net'] for r in rows)
    measured=sum(float(t['fixed_net']) for t in at[30:])
    np.testing.assert_allclose(fixed,measured,rtol=1.e-11,atol=1.e-12)
    np.testing.assert_allclose(sum(r['capacity'] for r in rows),float(at[-1]['bound']),
                               rtol=1.e-11,atol=1.e-14)
    return rows


def run(work,evidence):
    data,cases=files(work,evidence)
    traces=read(evidence/'pond-trace.json')['cases']
    all_rows=[]
    for case,trace in zip(cases,traces,strict=True):
        if trace['key']!=case['key'] or trace['original']!=trace['replay']:
            raise ArithmeticError('trajectory mismatch')
        seed=case['seed']
        item=data[seed,case['label'],case['radius']]
        base=mesh(work,seed,item,1,True)
        m=layout(mesh(work,seed,item,2,True))
        with gzip.open(evidence/trace['table'],'rt') as f:
            events=list(csv.DictReader(f))
        with np.load(work/(case['key']+'.npz')) as f:
            all_rows.extend(witnesses(m,base,case,f,events))
    table(evidence/'pond-witness.csv.gz',all_rows,False)
    print(len(all_rows),'cut edges at 120 s')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'pond')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    run(arg.work,arg.evidence)
