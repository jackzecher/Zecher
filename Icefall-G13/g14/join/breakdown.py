"""Reproduce the failed guard, without accepting any further step."""
from argparse import ArgumentParser
from pathlib import Path
import time
import model
from model import WORK,EVIDENCE,INPUT,HERE,signature,read,emit
from field import terrain,TIMES
from extended import fresh,code


CLOCK='unresolved time step'
INVERSE='storage iteration limit'
MAXIMUM='step limit'
DRAG='unresolved resistance'
LAYOUT={
    CLOCK:'step time spacing dt vertex inlet x y z h volume speed area weight out internal exterior '
          'largest neighbor adjacent_z adjacent_h distance admitted_interval',
    INVERSE:'step time iteration error post_error vertex x y z h volume area weight derivative speed',
    DRAG:'step time dt vertex x y z h volume speed numerator denominator',
    MAXIMUM:'step time interval_min vertex volume out proposed',
}
STORAGE=r'''if(it>=100){
    // Re-evaluate the last equation only inside the failed branch.
    for(int k:active){auto& a=node[k];a.w=a.fixed;a.dw=0.;}
    for(int j:partial)fringe<false>(tri[j],node);
    int at=-1;R maximum=-1.L;
    for(int k:active){
        auto& a=node[k];
        R r=abs(a.w*a.h-a.v)/a.v;
        if(r>maximum){maximum=r;at=k;}
    }
    need(at>=0,"no failed equation");
    auto& a=node[at];
    char msg[1800];
    std::snprintf(msg,sizeof(msg),
        "storage iteration limit|%d|%.20Lg|%d|%.16Lg|%.16Lg|%d|%.16Lg|%.16Lg|%.16Lg|"
        "%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg",
        total_steps,time,it,error,maximum,at,a.pos.p.x,a.pos.p.y,a.pos.z,a.h,a.v,a.area,a.w,a.dw,a.u.norm());
    throw std::runtime_error(msg);
}'''
CEILING=r'''if(d.total_steps++>=p.maxsteps){
    char msg[1800];
    std::snprintf(msg,sizeof(msg),"step limit|%d|%.20Lg|%.16Lg|%d|%.16Lg|%.16Lg|%.16Lg",
        d.total_steps,d.time,book[Smallest],last_at,last_volume,last_rate,last_bound);
    throw std::runtime_error(msg);
}'''


DRAG_STOP=r'''if(!std::isfinite(s)){
    char msg[1800];
    std::snprintf(msg,sizeof(msg),
        "unresolved resistance|%d|%.20Lg|%.20Lg|%d|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg",
        total_steps,time,dt,int(&a-node.data()),a.pos.p.x,a.pos.p.y,a.pos.z,a.h,a.v,
        u.norm(),dt*g*par.n*par.n*u.norm(),std::pow(a.h,4.L/3.L));
    throw std::runtime_error(msg);
}'''


def build(work):
    folder=work/'stopped'
    folder.mkdir(parents=True,exist_ok=True)
    for name in model.FILES:
        data=code(name)
        if name=='flux.hpp':
            data=fresh(data,'namespace join {',"""namespace join {
                static thread_local int last_at=-1;
                static thread_local R last_volume=0.,last_rate=0.,last_bound=inf;
            """)
            data=fresh(data,'need(dt>0.L&&std::isfinite(dt)&&time+dt>time,"unresolved time step");',
                       (HERE/'stop.inc').read_text())
        elif name=='wet.hpp':
            data='#include <cstdio>\n'+fresh(data,'need(it<100,"storage iteration limit");',STORAGE)
        elif name=='step.cpp':
            data=fresh(data,'need(std::isfinite(s),"unresolved resistance");',DRAG_STOP)
            data=fresh(data,'description[300]','description[1800]')
            data=fresh(data,'need(d.total_steps++<p.maxsteps,"step limit");',CEILING)
        (folder/name).write_text(data)
    try:
        model.HERE=folder
        return model.Model(work)
    finally:
        model.HERE=HERE


def run(evidence,work,inputs):
    header=read(evidence/'matrix.json')
    failed=read(evidence/'manifest.json')
    elapsed=read(work/'runtime.json')['elapsed']
    app=build(work)
    report=dict(original=header['build'],diagnostic=app.build,manifest=signature(evidence/'manifest.json'),
                source={k:signature(HERE/k) for k in ('stop.inc','BREAK.md','breakdown.py')},prefixes=[])
    for c,row in zip(header['cases'],failed['records'],strict=True):
        assert c['key']==row['key']
        if row['status']!='unresolved':
            continue
        record=dict(key=c['key'],registered=row['reason'])
        report['prefixes'].append(record)
        if row['reason'] not in LAYOUT:
            record.update(status='unmodified guard')
            continue
        if elapsed>=6000.:
            record.update(status='time limit')
            continue
        m=terrain(c,inputs)
        start=time.monotonic()
        try:
            app.run(m,TIMES,dt=c['dt'],fraction=c['fraction'],n=.043,
                    rate=c['rate'],head=m.head,stop=120.,limit=100000)
        except ArithmeticError as exc:
            reason,*values=str(exc).split('|')
            record.update(reason=reason,status='matched' if reason==record['registered'] else 'different')
            if values:
                record.update(dict(zip(LAYOUT[reason].split(),values,strict=True)))
        else:
            record.update(status='did not reproduce')
        elapsed+=time.monotonic()-start
        print(record,flush=True)
        emit(work/'probe-time.json',dict(total_elapsed=elapsed))
    emit(evidence/'stops.json',report)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.evidence,opts.work,opts.inputs)
