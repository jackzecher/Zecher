"""Compare temporal and spatial sensitivity in common original triangles."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from field import terrain,recover,TIMES,tags,connections
from model import N,T,E,REAL,EVIDENCE,WORK,INPUT,read,table


def part(area,h,t):
    """Area with depth strictly greater than t, and all water in that area."""
    a,b,c=sorted(h)
    if c<=t:
        return 0.,0.
    if a>=t:
        return area,area*(a+b+c)/3.
    if b<=t:
        above=area*((c-t)/(c-a))*((c-t)/(c-b))
        return above,above*(c+2.*t)/3.
    dry=area*((t-a)/(b-a))*((t-a)/(c-a))
    return area-dry,(area*(a+b+c)-dry*(a+2.*t))/3.


def subareas(z,h,a):
    # Independent construction from submerged corner and dry shoreline points.
    wet=np.flatnonzero(h>0.)
    dry=np.flatnonzero(h==0.)
    if len(wet)==0:
        return []
    if len(wet)==3:
        return [(a,h)]
    def f(i,k):
        rise=z[k]-z[i]
        return h[i]/rise if rise>h[i] else REAL(1.)
    if len(wet)==1:
        i=wet.item()
        j,k=dry
        return [(a*f(i,j)*f(i,k),[h[i],0.,0.])]
    i,j=wet
    k=dry.item()
    u,v=f(i,k),f(j,k)
    # Average the two diagonals.
    return [(.5*a*(u+v),[h[i],h[j],0.]),(.5*a*(1.-u)*v,[h[j],0.,0.]),
            (.5*a*(1.-v)*u,[h[i],0.,0.])]


def true_area(m,r,j):
    z=m.x[m.t,2].astype(REAL)
    h=r.node[j,:,N.Depth][m.t]
    out=[]
    for ground,water,area in zip(z,h,m.area):
        pieces=subareas(ground,water,area)
        totals=np.zeros((2,2),REAL)
        for a,v in pieces:
            totals[0]+=part(a,v,0.)
            totals[1]+=part(a,v,.001)
        out.append(totals)
    out=np.asarray(out)
    np.testing.assert_allclose(out[:,0,:],r.tri[j,:,:2],rtol=2.e-12,atol=2.e-13)
    if np.any(out[:,1,:]>out[:,0,:]*(1.+1.e-12)+1.e-14):
        raise ArithmeticError('threshold geometry')
    return out[:,1,:]


def original_edges(m,division):
    c=connections(m.parent.t)
    legs=c[c[:,1]<0,2:]
    native=m.parent.x[legs,:2]
    sons=m.conn[m.boundary,:2]
    indices=np.array([tags(m.x,sons,[leg]) for leg in native])
    assert np.all(indices.sum(0)==1) and np.all(indices.sum(1)==division)
    return indices


def aggregate(m,r,j,c):
    l,h=m.conn[:,2:].T
    d=c['division']**2
    p=len(m.parent.t)
    keep=m.boundary|(l//d!=h//d)
    flux=r.edge[j,:,E.LeftToRight]
    back=r.edge[j,:,E.RightToLeft]
    got=np.zeros(p,REAL)
    sent=np.zeros(p,REAL)
    np.add.at(sent,l[keep]//d,flux[keep])
    np.add.at(got,l[keep]//d,back[keep])
    internal=keep&~m.boundary
    np.add.at(sent,h[internal]//d,back[internal])
    np.add.at(got,h[internal]//d,flux[internal])
    t=r.tri[j]
    volume=t[:,T.Stored].reshape(p,d).sum(1)
    old=r.tri[j-1,:,T.Stored].reshape(p,d).sum(1) if j else 0.
    error=got-sent-volume+old
    np.testing.assert_allclose(error,t[:,T.VolumeResidual].reshape(p,d).sum(1),atol=1.e-11,rtol=1.e-11)
    scale=np.maximum(np.maximum(got,sent),abs(volume-old))
    mm=true_area(m,r,j)
    report=dict(key=c['key'],at=TIMES[j],volume=volume.sum(),wet=t[:,T.AreaWet].sum(),
                area_mm=mm[:,0].sum(),vol_mm=mm[:,1].sum(),
                sum_abs=abs(error).sum(),sum_scale=scale.sum(),
                maximum=abs(error).max(),at_max=int(abs(error).argmax()),
                signed_at_max=error[abs(error).argmax()],signed=error.sum(),
                child_abs=abs(t[:,T.VolumeResidual]).sum(),child_scale=t[:,T.VolumeScale].sum())
    return report,volume


def deposit(m,r,c):
    exterior=original_edges(m,c['division'])
    outputs=np.cumsum(r.edge[:,m.boundary,E.LeftToRight],0)@exterior.T
    admission=np.cumsum([d['Admitted'] for d in r.budgets])
    records=[]
    for j,t in enumerate(TIMES):
        report,volume=aggregate(m,r,j,c)
        records.append(NS(entry=c,at=t,volume=volume,admitted=admission[j],
                          exits=outputs[j],report=report))
    return records


def difference(a,b,kind):
    q=a.volume.sum()
    u=b.volume.sum()
    w=a.exits.sum()
    v=b.exits.sum()
    D=dict(first=a.entry['key'],second=b.entry['key'],at=a.at,kind=kind,
           admitted=b.admitted-a.admitted,stored=u-q,exported=v-w,
           wet=b.report['wet']-a.report['wet'],area_mm=b.report['area_mm']-a.report['area_mm'],
           volume_l1=abs(a.volume-b.volume).sum(),boundary_l1=abs(a.exits-b.exits).sum(),
           water_scaled=abs(a.volume-b.volume).sum()/max(q,u) if max(q,u) else None,
           volume_tv=.5*abs(a.volume/q-b.volume/u).sum() if min(q,u)>0. else None,
           exit_tv=.5*abs(a.exits/w-b.exits/v).sum() if min(w,v)>0. else None)
    np.testing.assert_allclose(D['admitted']-D['stored']-D['exported'],0.,atol=1.e-8)
    return D


def run(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    records={}
    contributions=[]
    for c,row in zip(ref['cases'],manifest['records'],strict=True):
        assert c['key']==row['key']
        if 'snapshot' not in row:
            continue
        m=terrain(c,inputs)
        r=recover(row,work)
        data=deposit(m,r,c)
        contributions.extend(d.report for d in data)
        if c['role']=='pond' and c['radius']==60:
            tag=(c['mesh'],c['upstream'],c['day'])
            records.setdefault(tag,{})[(c['division'],c['dt'])]=data
    table(evidence/'aggregates.csv.gz',contributions)
    comparisons=[]
    for trials in records.values():
        for x,y in combinations(sorted(trials,key=lambda k:(k[0],-k[1])),2):
            if x[0]==y[0]:
                pair='time'
            elif x[1]==y[1] and x[0]*2==y[0]:
                pair='grid'
            elif (2,.05) in (x,y):
                pair='both'
                if x!=(2,.05):
                    x,y=y,x
            else:
                continue
            comparisons.extend(difference(a,b,pair) for a,b in zip(trials[x],trials[y],strict=True))
    table(evidence/'comparisons.csv.gz',comparisons)
    print(len(contributions),'registered aggregates',len(comparisons),'comparisons')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.evidence,opts.work,opts.inputs)
