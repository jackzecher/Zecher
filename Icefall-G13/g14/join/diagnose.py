"""Identify which donor exhausts the binary64 step bound."""
import resource
import numpy as np
import model
from model import HERE,WORK,EVIDENCE,read,grid,initial,emit


def variant(folder):
    text=(HERE/'flux.hpp').read_text()
    tag='    need(dt>0.&&std::isfinite(dt)&&time+dt>time,"unresolved time step");'
    patch="""    if(!(dt>0.&&std::isfinite(dt)&&time+dt>time)){
        int at=-1;
        double bound=1.e100;
        for(int k=0;k<int(node.size());k++){
            auto& a=node[k];
            if(a.out>0.&&par.fraction*a.v/a.out<bound){
                at=k;bound=par.fraction*a.v/a.out;
            }
        }
        need(at>=0,"no limiting donor");
        auto& a=node[at];
        char reason[290];
        std::snprintf(reason,sizeof(reason),
            "step=%d time=%.18Lg dt=%.12g vertex=%d x=%.9g y=%.9g V=%.15g out=%.15g h=%.15g speed=%.15g quotient_first=%.15g",
            total_steps,time,dt,at,a.pos.p.x,a.pos.p.y,a.v,a.out,a.h,a.u.norm(),(a.v/a.out)*par.fraction);
        throw std::runtime_error(reason);
    }"""
    if text.count(tag)!=1:
        raise ValueError('step diagnostic')
    folder.mkdir(exist_ok=True,parents=True)
    for k in model.FILES:
        (folder/k).write_bytes((HERE/k).read_bytes())
    (folder/'flux.hpp').write_text('#include <cstdio>\n'+text.replace(tag,patch))
    try:
        model.HERE=folder
        return model.Model()
    finally:
        model.HERE=HERE


def run():
    cfg=read(EVIDENCE/'controls.json')
    if cfg['build']!=model.Model().build:
        raise ValueError('control kernel changed')
    app=variant(WORK/'probe')
    checks=[]
    for ny in (4,64):
        m=grid(320,ny,20.,ny/16.)
        x=m.x[:,0]-10.
        start=initial(m,np.where(x<0.,1.,np.where(x==0.,.5,0.)))
        for dt in (.05,.025):
            row=dict(ny=ny,dt=dt)
            try:
                app.run(m,[.6],start,dt=dt,fraction=8.*dt,n=0.)
                row.update(status='integrated')
            except ArithmeticError as e:
                row.update(status='failed',reason=str(e))
            print(row,flush=True)
            checks.append(row)
            emit(EVIDENCE/'probe.json',dict(reference=cfg['build'],diagnostic=app.build,
                                           records=checks))
    print('peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    run()
