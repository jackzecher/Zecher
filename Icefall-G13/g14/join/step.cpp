#include "flux.hpp"
#include <cstdio>

namespace join {
struct Energy {
    R volume{},wet{},kinetic{},potential{},lump{};
};
static Energy energy(const Domain& d){
    Energy out;
    for(auto& t:d.tri){
        out.wet+=R(t.area)*t.cover;
        out.potential+=t.potential;
    }
    for(auto& a:d.node){
        out.volume+=a.v;
        out.kinetic+=R(a.v)*a.u.sq()/(2.*g);
        out.lump+=R(a.v)*(a.pos.z+.5*a.h);
    }
    return out;
}
void Domain::totals(bool start){
    Energy q=energy(*this);
    auto v=book.x+(start?InitialV:FinalV);
    v[0]=q.volume;v[1]=q.kinetic;v[2]=q.potential;v[3]=q.lump;
    book[start?InitialWet:FinalWet]=q.wet;
    book.high(MaxWet,q.wet);
}
void Domain::update(double dt){
    for(auto& a:node){
        if(a.v)book.high(MaxFraction,R(dt)*a.out/a.v);
        if(a.dv||a.dm.sq()){
            a.v+=dt*a.dv;
            a.m+=a.dm*dt;
        }
    }
    storage(false);
    for(auto& a:node){
        a.log[MinVolume]=min(a.log[MinVolume],R(a.v));
        if(!a.v)continue;
        auto u=a.u;
        if(par.n&&u.sq()){
            double s=dt*g*par.n*par.n*u.norm()/std::pow(a.h,4./3.);
            need(std::isfinite(s),"unresolved resistance");
            double factor=2./(1.+std::sqrt(1.+4.*s));
            a.u=u*factor;
            a.m=a.u*a.v;
            a.friction=a.u-u;
            a.impulse(ResistanceX,a.friction,a.v);
            book[DragLoss]+=R(a.v)*(u.sq()-a.u.sq())/(2.*g);
        }
        book.high(PeakSpeed,a.u.norm());book.high(PeakDepth,a.h);
        book.low(MinActive,a.v);
    }
    for(auto& t:tri)if(t.cover){
        Vec resistance{};
        for(int k=0;k<3;k++){
            auto& a=node[t.v[k]];
            resistance+=a.friction*(a.h*t.w[k]);
        }
        t.log[FrictionX]+=resistance.x;t.log[FrictionY]+=resistance.y;
        t.log[ImpulseNorm]+=resistance.norm();
    }
    for(auto& e:edge){
        auto& l=node[e.i];auto& r=node[e.j];
        if(e.q){
            bool both=l.h>0.&&r.h>0.;
            if(!both){
                book[ClosedAfter]++;
                book[AfterVolume]+=R(dt)*abs(e.q);
            }else e.log[TransferAfter]+=R(dt)*abs(e.q);
            if((e.q>0.?r.h:l.h)<=0.)book[Broken]++;
        }
        if(e.bc==3)for(int k=0;k<2;k++)if(e.in[k]>0.){
            double rise=(k?r:l).level()-par.head;
            book.high(HighestEntryGap,rise);book.low(SmallestEntryGap,rise);
        }
    }
}
void Domain::close(){
    totals(false);
    book[Withheld]=carry;
    for(auto& a:node){
        R* x=a.log;
        x[Depth]=a.h;x[Ux]=a.u.x;x[Uy]=a.u.y;
        x[Volume]=a.v;x[Px]=a.m.x;x[Py]=a.m.y;
        x[RootError]=R(a.w)*a.h-a.v;
        x[WaterResidual]=x[WaterIn]-x[WaterOut]-(R(a.v)-a.oldV);
        x[WaterScale]=max(max(x[WaterIn],x[WaterOut]),abs(R(a.v)-a.oldV));
        x[XResidual]=-(R(a.m.x)-a.oldM.x);x[YResidual]=-(R(a.m.y)-a.oldM.y);
        for(int k:{FluxX,PressureX,ReactionX,WallX,InputX,ResistanceX}){
            x[XResidual]+=x[k];x[YResidual]+=x[k+1];
        }
        x[PScale]=max(x[NormFlux],R((a.m-a.oldM).norm()));
        book.high(MassError,abs(x[WaterResidual]));
        book.high(MomentumError,std::hypot(x[XResidual],x[YResidual]));
    }
    for(auto& t:tri){
        R* x=t.log;
        Vec p=triangle_momentum(t,node);
        x[AreaWet]=R(t.area)*t.cover;x[Stored]=t.volume;
        x[Potential]=t.potential;x[MomX]=p.x;x[MomY]=p.y;
        x[VolumeResidual]=x[FromEdges]-x[ToEdges]-(R(t.volume)-t.oldV);
        x[VolumeScale]=max(max(x[FromEdges],x[ToEdges]),abs(R(t.volume)-t.oldV));
        x[MomentumResidualX]=x[ImpulseX]+x[SlopeX]+x[FrictionX]-(R(p.x)-t.oldM.x);
        x[MomentumResidualY]=x[ImpulseY]+x[SlopeY]+x[FrictionY]-(R(p.y)-t.oldM.y);
        x[MomentumScale]=max(x[ImpulseNorm],R((p-t.oldM).norm()));
        book.high(TriangleError,abs(x[VolumeResidual]));
        book[PrimalMismatch]+=abs(x[VolumeResidual]);
        if(x[VolumeScale])book.high(MaxMassRatio,abs(x[VolumeResidual])/x[VolumeScale]);
        if(x[MomentumScale])book.high(MaxMomentumRatio,
                std::hypot(x[MomentumResidualX],x[MomentumResidualY])/x[MomentumScale]);
    }
    for(auto& e:edge){
        R* x=e.log;
        auto a=section(e,node[e.i],node[e.j]);
        x[Section]=a.area;x[Pressure]=a.pressure;
        x[WetLength]=a.length;x[FluxNow]=a.flux;
        x[MomentumNowX]=a.momentum.x;x[MomentumNowY]=a.momentum.y;
        x[FinalReach]=double(a.length>0.);
        book[ContactLength]+=a.length;
    }
    for(int k:{Smallest,MinActive,SmallestEntryGap})if(!std::isfinite(book[k]))book[k]=0.;
    for(int k:{EntryHead,HighestEntryGap})if(!std::isfinite(book[k]))book[k]=0.;
}
static thread_local char description[300];
extern "C" const char* reason(){return description;}
extern "C" int run(int n,int t,int e,const Point* points,const int* triangles,
                    const int* faces,const double* crest,const double* state,
                    const double* config,int intervals,const double* times,
                    R* totals,R* vertices,R* elements,R* side){
    try{
        static_assert(sizeof(Point)==3*sizeof(double));
        Params p{config[0],config[1],config[2],config[3],config[4],config[5],int(config[6])};
        Domain d(n,t,e,points,triangles,faces,crest,p);
        for(int i=0;i<n;i++){
            auto& a=d.node[i];a.h=state[3*i];a.u={state[3*i+1],state[3*i+2]};
        }
        d.storage(true);
        for(int obs=0;obs<intervals;obs++){
            d.book.x=totals+obs*CountSummary;
            auto book=d.book;
            book[Smallest]=book[MinActive]=book[SmallestEntryGap]=inf;
            book[EntryHead]=book[HighestEntryGap]=-inf;
            int j=0;
            for(auto& a:d.node){
                a.log=vertices+(n*obs+j++)*CountVertex;
                a.oldV=a.v;a.oldM=a.m;a.log[MinVolume]=a.v;
            }
            j=0;
            for(auto& a:d.tri){
                a.log=elements+(t*obs+j++)*CountElement;
                a.oldV=a.volume;a.oldM=triangle_momentum(a,d.node);
            }
            j=0;
            for(auto& a:d.edge){
                a.log=side+(e*obs+j++)*CountFace;
                a.log[InitialReach]=double(section(a,d.node[a.i],d.node[a.j]).length>0.);
            }
            d.totals(true);
            need(times[obs]>=d.time,"reversed observation");
            Energy initial=energy(d);
            while(d.time<times[obs]){
                need(d.total_steps++<p.maxsteps,"step limit");
                bool feed=d.time<p.stop&&p.rate>0.;
                double limit=feed?min(p.stop,times[obs]):times[obs];
                R remain=R(limit)-d.time;
                R input=book[EntryWork],output=book[ExitWork];
                double dt=d.estimate(min(p.dt,double(remain)),feed);
                d.trace(dt);
                d.update(dt);
                Energy final=energy(d);
                R defect=(final.potential-initial.potential)+(final.kinetic-initial.kinetic)
                            -(book[EntryWork]-input)+(book[ExitWork]-output);
                book[EnergyDefect]+=defect;
                book[PositiveDefect]+=max(0.L,defect);
                book.high(MaxDefect,defect);
                initial=final;
                book[Steps]++;book.low(Smallest,dt);
                d.time=dt>=double(remain)?limit:d.time+dt;
            }
            d.close();
        }
        return 0;
    }catch(const std::exception& error){
        std::snprintf(description,sizeof(description),"%s",error.what());
        return 1;
    }
}
}
