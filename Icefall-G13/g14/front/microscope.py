"""Passive witness of the largest mechanical gain at matched clocks."""
from argparse import ArgumentParser
import hashlib
from pathlib import Path
import resource
from build import *
from energy import I
from field import INPUT,terrain,pack
from facets import reach,subdivision,integral

PROBE="""
static thread_local R* detail;
static thread_local int selected;
extern "C" void inspect(R* buffer,int id){
    detail=buffer;
    selected=id;
}
static void record(const Domain& d){
    if(!detail)return;
    const auto& t=d.tri.at(selected);
    auto* v=detail+std::size_t(d.total_steps)*16;
    v[0]=d.time;v[1]=t.potential;v[2]=t.cover;v[3]=t.volume;
    auto x=read(t,d.edge);
    for(int i=0;i<3;i++){
        int j=(i+1)%3,k=(i+2)%3;
        auto& a=d.node[t.v[i]];
        v[4+i]=a.h;v[7+i]=a.h*t.w[i];
        v[10+2*i]=x.f[i][j];v[11+2*i]=x.f[i][k];
    }
}
"""


def instrument(work):
    target=work/'probe'
    target.mkdir(parents=True,exist_ok=True)
    for name in model.FILES:
        data=changed(name)
        if name=='step.cpp':
            data=fresh(data,'namespace join {','namespace join {\n'+PROBE)
            data=fresh(data,'d.storage(true);','d.storage(true);record(d);')
            mark='if(records)inspector.finish(d,obs,dt,defect,final.wet);'
            data=fresh(data,mark,mark+'\n                record(d);')
        (target/name).write_text(data)
    try:
        model.HERE=target
        app=model.Model(work)
    finally:
        model.HERE=BASE
    app.lib.observe.argtypes=[ct.c_void_p,ct.c_void_p]
    app.lib.inspect.argtypes=[ct.c_void_p,ct.c_int]
    return app


def capture(c,item,probe,m,tri):
    states=np.zeros((100001,16),REAL)
    probe.lib.inspect(states.ctypes.data,tri)
    try:
        r,t,dist,digest,spent=energy.replay(m,c,item,probe)
    finally:
        probe.lib.inspect(None,0)
    work=hashlib.sha256(pack(t)).hexdigest()
    if work!=item['work']:
        raise ArithmeticError('step trace changed')
    k=int(t[:,I.Measured].argmax())
    assert k==np.argmax(t[:,I.Measured]) and t[k,I.TriangleIndex]==tri
    assert np.array_equal(t[:,I.At],states[1:len(t)+1,0])
    return states[:len(t)+1],t,k,digest,work,spent


def geometry(app,state,m,k):
    tri=m.t[k]
    z=m.x[tri,2]
    A=m.area[k]
    h=state[4:7]
    f=state[10:]
    first=app.geometry([np.r_[h,z,f]])[0]
    other=integral(subdivision(h,reach(f)),z)
    geom=np.array([first[0],first[1]*A,first[2:].sum()*A])
    field=np.array([state[2],state[1],state[3]])
    np.testing.assert_allclose(geom,field,rtol=1.e-11,atol=1.e-11)
    np.testing.assert_allclose(first[2:]*A,state[7:10],rtol=1.e-11,atol=1.e-11)
    return dict(wet=state[2]*A,potential=state[1],storage=state[3],
                check_area=(other[0]-field[0])*A,check_work=other[1]*A-field[1],
                check_volume=other[2]*A-field[2],**{name+str(i):v for name,items in
                [('h',h),('v',state[7:10]),('f',f)] for i,v in enumerate(items)})


def limits(app,m,k,old,new,key):
    z=m.x[m.t[k],2]
    A=m.area[k]
    truth=new[7:10]
    f=new[10:]
    change=(f==1.)&(old[10:]<1.)
    out=[]
    for gap in (.01,.0001,.000001,1.e-8,1.e-10,1.e-12,0.):
        v=np.where(change,1.-gap,f)
        coeff=app.geometry([np.r_[np.ones(3),z,v]])[0,2:]*A
        h=np.divide(truth,coeff,out=np.zeros(3,REAL),where=coeff>0.)
        geom=app.geometry([np.r_[h,z,v]])[0]
        other=integral(subdivision(h,reach(v)),z)
        np.testing.assert_allclose(geom[2:]*A,truth,rtol=1.e-11,atol=1.e-11)
        out.append(dict(key=key,gap=gap,work=geom[1]*A,difference=new[1]-geom[1]*A,
                        width_fraction=geom[0],error_work=(other[1]-geom[1])*A,
                        error_area=(other[0]-geom[0])*A,error_volume=(other[2]-geom[2:].sum())*A,
                        volume=geom[2:].sum()*A,h0=h[0],h1=h[1],h2=h[2]))
    return out


def run(evidence,work,inputs):
    nominal=Front(work)
    ref=read(evidence/'matrix.json')
    assert nominal.build==ref['build']
    budget=read(work/'runtime.json')['elapsed']
    probe=instrument(work)
    items=read(evidence/'manifest.json')['records']
    previous=[x for file in sorted(evidence.glob('steps-*.csv.gz')) for x in rows(file)]
    first=max(previous,key=lambda x:float(x['peak_Measured']))
    primary=first['key']
    cases=[primary,primary.replace('-25-','-50-')]
    assert len(set(cases))==2
    checks=[]
    inspect=[]
    tests=[]
    for key in cases:
        top=max((v for v in previous if v['key']==key),key=lambda v:float(v['peak_Measured']))
        k=int(float(top['peak_TriangleIndex']))
        i=next(i for i,c in enumerate(ref['cases']) if c['key']==key)
        c=ref['cases'][i]
        assert budget<6000.
        m=terrain(c,inputs)
        states,t,peak,snapshot,trace,spent=capture(c,items[i],probe,m,k)
        budget+=spent
        location=m.x[m.t[k]]
        check=dict(key=key,triangle=k,nodes=m.t[k],xyz=location,area=m.area[k],
                   snapshot=snapshot,work=trace,step=peak+1,at=t[peak,I.At],
                   recorded=hashlib.sha256(pack(states)).hexdigest())
        checks.append(check)
        before,after=states[peak],states[peak+1]
        check.update(full=np.flatnonzero((after[10:]==1.)&(before[10:]<1.)))
        for j in range(peak-3,peak+4):
            a,b=states[j],states[j+1]
            q=geometry(nominal,b,m,k)
            d=(a[4:7]+location[:,2])@(b[7:10]-a[7:10])
            local=b[1]-a[1]-d
            row=dict(key=key,step=j+1,at=t[j,I.At],relative=j-peak,domain=t[j,I.Measured],
                     local=local,linear=d,largest=t[j,I.LargestGeo],**q)
            if j==peak:
                np.testing.assert_allclose(local,t[j,I.LargestGeo],rtol=1.e-11)
            inspect.append(row)
        if len(check['full']):
            tests.extend(limits(nominal,m,k,before,after,key))
        print(key,'peak',peak+1,'changed',check['full'],'seconds',spent,
              'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    outputs={}
    for filename,rows_to_write in [('spot.csv.gz',inspect),('limit.csv.gz',tests)]:
        if rows_to_write:
            table(evidence/filename,rows_to_write)
            outputs[filename]=signature(evidence/filename)
    emit(evidence/'spot.json',dict(build=probe.build,generated=probe.sources,records=checks,
         original=nominal.build,manifest=signature(evidence/'manifest.json'),outputs=outputs,
         sources={k:signature(HERE/k) for k in ['microscope.py','REMAINDER.md']}))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--evidence',type=Path,default=OUT)
    cli.add_argument('--work',type=Path,default=WORK)
    cli.add_argument('--inputs',type=Path,default=INPUT)
    args=cli.parse_args()
    run(args.evidence,args.work,args.inputs)
