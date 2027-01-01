"""Measure changes on the unchanged stations of the original bank survey."""
from pathlib import Path
import argparse
import sys
import numpy as np
from model import S,C
from patches import DEFAULT,HERE,ROOT,SEEDS,mesh,digest
from field import inputs
from controls import emit
from report import read,records,table

T=(.25,.5,.75)


def radii(work,seed,controls,data):
    sys.path.insert(1,str(ROOT/'connected'))
    from convey import unpack
    file=controls/f'{seed}.bin'
    if read(work/f'{seed}-inputs.json')['binary']!=digest(file):
        raise ValueError('unpaired control file')
    header,body,x=unpack(file)
    del body
    knot=np.concatenate([np.arange(a,b-1,2) for a,b,_ in header['rivers']])
    coords=np.c_[x['rx'],x['ry']]
    result={}
    for (island,label,radius),item in data.items():
        if seed!=island or radius!=60:
            continue
        m=mesh(work,seed,item,1)
        start=item['site']['xyz'][:2]
        candidates=knot[np.linalg.norm(coords[knot]-start,axis=1)<.005]
        if len(candidates)!=1:
            raise ValueError('ambiguous control match')
        j=candidates[0]
        if np.linalg.norm(coords[j+2]-start-m.old[1])>.005:
            raise ValueError('control reach mismatch')
        bank=x['rw'][j:j+3]
        np.testing.assert_array_equal(m.bank[:2],bank[::2])
        result[label]=dict(radii=bank.tolist(),levels=x['rz'][j:j+3].tolist(),
                           knot=int(j),donor=item['site']['donor'])
    return result


def coordinates(p,tri):
    def cross(a,b):
        return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    u=tri[:,1]-tri[:,0]
    v=tri[:,2]-tri[:,0]
    w=p-tri[:,0]
    a=cross(w,v)/cross(u,v)
    b=cross(u,w)/cross(u,v)
    return np.c_[1.-a-b,a,b]


class Section:
    def __init__(self,m,start,end):
        x=m.x[m.t,:2]
        a=coordinates(start,x)
        b=coordinates(end,x)
        da=b-a
        self.i=np.flatnonzero(a.min(1)>=-1.e-10)
        self.j=np.flatnonzero(b.min(1)>=-1.e-10)
        self.axis=a[self.i]
        self.bank=b[self.j]
        if not len(self.i):
            raise ValueError('missing native axis')
        # Intersect each affine barycentric inequality with the unit segment.
        low=np.zeros(len(m.t))
        high=np.ones(len(m.t))
        for x0,d in zip(a.T,da.T):
            l=d>1.e-13
            h=d< -1.e-13
            low[l]=np.maximum(low[l],-x0[l]/d[l])
            high[h]=np.minimum(high[h],-x0[h]/d[h])
            high[~(h|l)&(x0< -1.e-10)]=-1.
        at=np.flatnonzero(high-low>1.e-10)
        self.k=at
        self.u=a[at]+low[at,None]*da[at]
        self.v=a[at]+high[at,None]*da[at]
        reached=0.
        for j in at[np.argsort(low[at])]:
            if low[j]>reached+1.e-9:
                break
            reached=max(reached,high[j])
        self.complete=len(self.j)>0 and reached>=1.-1.e-9

    def heights(self,z):
        axis=(z[self.i]*self.axis).sum(1)
        if not self.complete:
            return axis,None,None
        bank=(z[self.j]*self.bank).sum(1)
        high=max((z[self.k]*self.u).sum(1).max(),(z[self.k]*self.v).sum(1).max())
        return axis,bank,high


def observe(m,knots,case,f):
    old=m.x[m.t,2]
    line=m.old[1]
    normal=np.array([-line[1],line[0]])/np.linalg.norm(line)
    out=[]
    sections=[]
    for t in T:
        w=np.interp(t,[0.,.5,1.],knots['radii'])
        datum=np.interp(t,[0.,.5,1.],knots['levels'])-m.origin[2]
        for side in (-1,1):
            p=Section(m,t*line,t*line+side*w*normal)
            axis,bank,high=p.heights(old)
            if np.ptp(axis)>1.e-8 or (p.complete and np.ptp(bank)>1.e-8):
                raise ValueError('initially discontinuous section')
            sections.append((t,side,p,w,datum,float(axis.mean()),
                             None if bank is None else float(bank.mean()),high))
    for ix in [3,4]:
        level=f[f'column_{ix}']
        state=f[f'state_{ix}']
        z=old+3.*state[:,S.B0:].reshape(-1,2,3).sum(1)/m.area[:,None]
        for t,side,p,w,datum,c0,b0,high0 in sections:
            axis,bank,high=p.heights(z)
            depth=level[p.i,C.Depth]+(z[p.i].min(1)-axis)
            active=depth>0.
            row=dict(key=case['key'],at=case['observations'][ix]['at'],station=t,
                     side=side,radius=w,complete=int(p.complete),datum=datum,
                     old_axis=c0,axis_min=axis.min(),axis_max=axis.max(),
                     cells=len(axis),wet=int(active.sum()),deepest=max(0.,depth.max()))
            if p.complete:
                row.update(old_bank=b0,old_crest=high0,old_gap=datum-b0,
                           old_open=int(high0<=datum+1.e-9 and datum-b0>.05),
                           bank_min=bank.min(),bank_max=bank.max(),crest=high,
                           nominal_low=datum-bank.max(),nominal_high=datum-bank.min(),
                           relative_low=datum+axis.min()-c0-bank.max(),
                           relative_high=datum+axis.max()-c0-bank.min())
                for name,lo,hi in [('nominal',datum,datum),
                                   ('relative',datum+axis.min()-c0,datum+axis.max()-c0)]:
                    row[name+'_crest_low']=lo-high
                    row[name+'_crest_high']=hi-high
                if active.any():
                    heads=level[p.i[active],C.Height]
                    row.update(actual_low=heads.min()-bank.max(),actual_high=heads.max()-bank.min(),
                               actual_crest_low=heads.min()-high,actual_crest_high=heads.max()-high,
                               H_low=heads.min(),H_high=heads.max())
            out.append(row)
    return out


def stations(rows):
    result=[]
    for j in range(0,len(rows),2):
        pair=rows[j:j+2]
        a,b=pair
        if (a['key']!=b['key'] or a['at']!=b['at'] or a['station']!=b['station'] or
            a['side']!=-1 or b['side']!=1 or a['wet']!=b['wet']):
            raise ValueError('unpaired profiles')
        out={k:a[k] for k in ('key','at','station','cells','wet','deepest')}
        out['complete']=min(a['complete'],b['complete'])
        if out['complete']:
            out['old_gap']=max(q['old_gap'] for q in pair)
            out['old_open']=max(q['old_open'] for q in pair)
            for name in ('nominal','relative','actual'):
                if name=='actual' and not out['wet']:
                    continue
                for key in ('low','high'):
                    out[name+'_'+key]=max(q[name+'_'+key] for q in pair)
                    out[name+'_open_'+key]=int(any(q[name+'_'+key]>.05 and
                                    q[name+'_crest_'+key]>=-1.e-9 for q in pair))
        result.append(out)
    return result


def report(work,controls,evidence):
    data=inputs(work)
    knots={seed:radii(work,seed,controls,data) for seed in SEEDS}
    emit(evidence/'bank-knots.json',knots)
    cases=records(work)
    reference={}
    combined=[]
    for seed in SEEDS:
        rows=[]
        for case in cases:
            if case['seed']!=seed or case['status']!='integrated':
                continue
            item=data[seed,case['label'],case['radius']]
            m=mesh(work,seed,item,case['division'])
            if m.ids[m.center]!=item['site']['donor']:
                raise ValueError('changed emitter')
            with np.load(work/(case['key']+'.npz'),allow_pickle=False) as f:
                group=observe(m,knots[seed][case['label']],case,f)
            for row in group:
                if row['complete']:
                    tag=(seed,case['label'],row['station'],row['side'])
                    state=[row[k] for k in ('old_gap','radius')]
                    expected=reference.setdefault(tag,state)
                    np.testing.assert_allclose(state,expected,rtol=0.,atol=1.e-8)
                rows.append(row)
        table(evidence/f'{seed}-sections.csv.gz',rows,False)
        combined.extend(stations(rows))
    table(evidence/'stations.csv.gz',combined,False)
    print(len(combined),'station records at two times,',
          sum(1-r['complete'] for r in combined),'incomplete')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('controls',type=Path)
    parser.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=parser.parse_args()
    report(args.work,args.controls,args.evidence)
