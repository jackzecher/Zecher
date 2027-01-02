// Read only quantities at the original failure guard.
if(!(dt>0.L&&std::isfinite(dt)&&time+dt>time)){
    R minimum=inf,exterior=0.,interior=0.,largest=0.,crest=0.,adjacent=0.,distance=0.;
    int at=-1,other=-1;bool gate_node=false;
    for(int i=0;i<int(node.size());i++){
        const auto& a=node[i];
        if(a.out>0.L&&(a.v/a.out)*par.fraction<minimum){
            minimum=(a.v/a.out)*par.fraction;at=i;
        }
    }
    need(at>=0,"time limit without active rate");
    const auto& p=node[at];
    for(auto& e:edge){
        if(e.i!=at&&e.j!=at)continue;
        gate_node|=e.bc==3;
        const int ix=e.i==at?e.j:e.i;
        auto& b=node[ix];
        const R d=e.dual.norm();
        exterior+=e.out[e.i==at?0:1];
        if(d==0.L)continue;
        const auto normal=e.dual*((e.i==at?1.L:-1.L)/d);
        const R delta=(p.pos.z-b.pos.z)+(p.h-b.h);
        const R low=min(p.h,b.h);
        const R a=low+max(0.L,min(p.h-b.h,delta));
        const R y=low+max(0.L,min(b.h-p.h,-delta));
        const R speed=max(abs(p.u.dot(normal))+std::sqrt(g*a),
                          abs(b.u.dot(normal))+std::sqrt(g*y));
        const R share=.5L*d*(a*(speed+p.u.dot(normal))+speed*min(a,y));
        interior+=share;
        if(share>largest){
            largest=share;other=ix;crest=b.pos.z;adjacent=b.h;distance=e.len;
        }
    }
    char msg[1800];
    std::snprintf(msg,sizeof(msg),
        "unresolved time step|%d|%.20Lg|%.20Lg|%.20Lg|%d|%d|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|"
        "%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%.16Lg|%d|%.16Lg|%.16Lg|%.16Lg|%.16Lg",
        total_steps,time,std::nextafter(time,inf)-time,dt,at,int(gate_node),
        p.pos.p.x,p.pos.p.y,p.pos.z,p.h,p.v,p.u.norm(),p.area,p.w,p.out,interior,exterior,
        largest,other,crest,adjacent,distance,book[Admitted]);
    throw std::runtime_error(msg);
}
if(total_steps==par.maxsteps){
    last_bound=inf;last_at=-1;last_volume=last_rate=0.;
    for(int i=0;i<int(node.size());i++){
        const auto& a=node[i];
        if(a.out>0.L&&(a.v/a.out)*par.fraction<last_bound){
            last_bound=(a.v/a.out)*par.fraction;last_at=i;last_volume=a.v;last_rate=a.out;
        }
    }
}
