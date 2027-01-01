#pragma once
#include "wet.hpp"
namespace join {
inline double effective_width(double length,double x,double y){
    // Select endpoint weights whose free critical rates sum to the exact
    // sloping-edge integral. Zero positive head gives zero discharge.
    if(y>x)std::swap(x,y);
    if(x<=0.)return 0.;
    if(y<=0.)return .4*length*x/(x-y);
    double r=std::sqrt(y/x);
    return .4*length*(1.+r+r*r*(1.+r+r*r))/((1.+r)*(1.+r*r*r));
}
inline double incoming(const Node& a,double E,double width,double& force){
    double head=E-a.pos.z,tail=a.h;
    force=0.;
    if(head<=tail||!width)return 0.;
    double d=2.*head/3.;
    double v=tail<=d?std::sqrt(g*d):std::sqrt(2.*g*(head-tail));
    double q=width*max(d,tail)*v;
    force=q*v+(tail<=d?.5*g*width*(d*d-tail*tail):0.);
    return q;
}
inline R evaluate(Domain& d,double E){
    R flow=0.;
    for(int k:d.gate){
        Edge& e=d.edge[k];
        auto& a=d.node[e.i];auto& b=d.node[e.j];
        double width=effective_width(e.len,E-a.pos.z,E-b.pos.z);
        e.in[0]=incoming(a,E,width,e.extra[0]);
        e.in[1]=incoming(b,E,width,e.extra[1]);
        flow+=R(e.in[0])+e.in[1];
    }
    return flow;
}
inline void Domain::forcing(double dt){
    R available=carry+R(par.rate)*dt;
    double hi=par.head,lo=hi,E=hi;
    R x=evaluate(*this,hi)*dt;
    if(x>available){
        for(int k:gate){
            auto& e=edge[k];
            lo=min(lo,min(node[e.i].pos.z,node[e.j].pos.z));
        }
        for(int it=0;it<60;it++){
            E=.5*(lo+hi);
            if(E==lo||E==hi)break;
            R trial=evaluate(*this,E)*dt;
            if(trial>available)hi=E;
            else{
                lo=E;
                if(available-trial<1.e-13L*available)break;
            }
        }
        E=lo;
        x=evaluate(*this,E)*dt;
    }
    need(x<=available&&x>=0.,"inlet overdraw");
    carry=available-x;
    book[Offered]+=R(par.rate)*dt;
    book[Admitted]+=x;
    book[EntryWork]+=x*E;
    if(x>0.)book.high(EntryHead,E);
    for(int k:gate){
        auto& e=edge[k];
        for(int r=0;r<2;r++){
            auto& a=node[r?e.j:e.i];
            double q=e.in[r];
            if(!q)continue;
            need(E>a.pos.z+a.h-1.e-13,"uphill delivery");
            double speed=e.extra[r]/q;
            double surplus=(E-a.pos.z)-a.h-speed*speed/(2.*g);
            book.high(BoundViolation,-surplus);
            book[EntryForced]+=R(dt)*q*max(0.,-surplus);
            a.add(q,e.n*(-e.extra[r]));
            e.log[WorkIn]+=R(dt)*q*E;
        }
    }
}
// Edge of the vertex control volumes. Its flux is oriented i to j.
inline void exchange(Edge& e,Node& l,Node& r){
    e.q=e.p=0.;e.impulse=e.fa=e.fb={};
    if(l.h==0.&&r.h==0.)return;
    double D=e.dual.norm();
    if(D==0.)return;
    Vec normal=e.dual/D;
    double delta=(l.pos.z-r.pos.z)+(l.h-r.h);
    double a,b;
    if(std::isfinite(e.sill)){
        a=max(0.,(l.pos.z-e.sill)+l.h);
        b=max(0.,(r.pos.z-e.sill)+r.h);
    }else{
        double difference=l.h-r.h;
        double common=min(l.h,r.h);
        a=common+max(0.,min(difference,delta));
        b=common+max(0.,min(-difference,-delta));
    }
    if(a==0.&&b==0.)return;
    double x=l.u.dot(normal),y=r.u.dot(normal);
    double wave=max(abs(x)+std::sqrt(g*a),abs(y)+std::sqrt(g*b));
    double forward=.5*D*a*(wave+x);
    double back=.5*D*b*(wave-y);
    double diffusion=.5*D*wave*min(a,b);
    l.out+=forward+diffusion;
    r.out+=back+diffusion;
    e.q=forward-back;
    need((e.q<=0.||l.v>0.)&&(e.q>=0.||r.v>0.),"absent donor");
    e.impulse=(e.q>0.?l.u:r.u)*e.q+(l.u-r.u)*diffusion;
    e.fa=e.dual*(.5*g*a*delta);
    e.fb=e.dual*(.5*g*b*delta);
    e.p=.5*g*a*b;
    l.add(-e.q,e.fa-e.impulse);
    r.add(e.q,e.fb+e.impulse);
}
inline double Domain::estimate(double dt,bool feeding){
    for(auto& a:node)a.reset();
    for(auto& e:edge){
        auto& a=node[e.i];auto& b=node[e.j];
        exchange(e,a,b);
        if(!e.bc)continue;
        double length=e.len;
        if(!a.h||!b.h)length*=a.h?fraction(a,b):b.h?fraction(b,a):0.;
        for(int r=0;r<2;r++){
            e.in[r]=e.extra[r]=e.out[r]=0.;
            if(e.bc==2||(e.bc==3&&feeding))continue;
            auto& c=r?b:a;
            double v=max(0.,c.u.dot(e.n))+.5*std::sqrt(g*c.h);
            double q=.5*length*c.h*v;
            e.out[r]=q;c.out+=q;
            c.add(-q,c.u*(-q));
        }
    }
    for(auto& a:node)if(a.out>0.)dt=min(dt,par.fraction*a.v/a.out);
    need(dt>0.&&std::isfinite(dt)&&time+dt>time,"unresolved time step");
    if(feeding)forcing(dt);
    return dt;
}
inline void triangular(Triangle& t,double q,Vec impulse,double dt){
    t.log[q>0.?FromEdges:ToEdges]+=R(dt)*abs(q);
    t.log[ImpulseX]+=R(dt)*impulse.x;
    t.log[ImpulseY]+=R(dt)*impulse.y;
    t.log[ImpulseNorm]+=R(dt)*impulse.norm();
}
// Read the physical discharge on original triangle edges independently.
inline void Domain::trace(double dt){
    for(auto& e:edge){
        auto& a=node[e.i];auto& b=node[e.j];
        auto x=section(e,a,b);
        auto* row=e.log;
        double q=x.flux;
        Vec impulse=x.momentum;
        if(e.bc){
            q=0.;impulse={};
            for(int j=0;j<2;j++){
                auto& v=j?b:a;
                double send=e.out[j],take=e.in[j],f=e.extra[j];
                Vec wall=e.n*(.25*g*v.h*v.h*e.len);
                v.mass(R(dt)*take);v.mass(-R(dt)*send);
                v.impulse(WallX,wall,-dt);
                v.impulse(InputX,e.n,-dt*f);
                v.impulse(FluxX,v.u,-dt*send);
                row[BoundaryPressure]+=R(dt)*(.25*g*v.h*v.h*e.len+f);
                q+=send-take;
                impulse+=v.u*send+e.n*f+wall;
                R work=R(dt)*send*(v.level()+v.u.sq()/(2.*g));
                book[ExitWork]+=work;
                row[WorkOut]+=work;book[Exported]+=R(dt)*send;
            }
        }
        row[q>0.?LeftToRight:RightToLeft]+=R(dt)*abs(q);
        row[NormalX]+=R(dt)*impulse.x;
        row[NormalY]+=R(dt)*impulse.y;
        row[OpenTime]+=dt*double(x.length>0.);
        row[GroundSpan]+=R(dt)*x.length;
        row[MaxFlux]=max(row[MaxFlux],R(abs(q)));
        triangular(tri[e.left],-q,impulse*(-1.),dt);
        if(e.right>=0)triangular(tri[e.right],q,impulse,dt);
        // Independently bind the vertex ledger to pressure, support and
        // transport impulses. Full median faces close around each node.
        Vec push=e.dual*e.p;
        a.mass(-R(dt)*e.q);b.mass(R(dt)*e.q);
        a.impulse(FluxX,e.impulse,-dt);b.impulse(FluxX,e.impulse,dt);
        a.impulse(PressureX,push,-dt);b.impulse(PressureX,push,dt);
        a.impulse(ReactionX,e.fa+push-e.full*(.5*g*a.h*a.h),dt);
        b.impulse(ReactionX,e.fb-push+e.full*(.5*g*b.h*b.h),dt);
        row[e.q>0.?Forward:Backward]+=R(dt)*abs(e.q);
        if(std::isfinite(e.sill)){
            if((a.pos.z-e.sill)+a.h<=0.&&(b.pos.z-e.sill)+b.h<=0.){
                book[Blocked]++;book[CrossStep]+=R(dt)*abs(e.q);
            }else{book[Overtopped]++;book[PassStep]+=R(dt)*abs(e.q);}
        }
        if(e.q){
            book[Transfers]++;book[DualWater]+=R(dt)*abs(e.q);
            if(!a.h||!b.h){book[Fronts]++;book[EarlyVolume]+=R(dt)*abs(e.q);}
            if(!x.length){book[ClosedBefore]++;book[BeforeVolume]+=R(dt)*abs(e.q);}
            if(x.length>0.)row[TransferBefore]+=R(dt)*abs(e.q);
        }
        // The same semi-discrete pressure balance splits into three
        // nonnegative losses. Re-evaluate them independently of the update.
        if((a.h||b.h)&&e.dual.sq()>0.){
            auto normal=e.dual/e.dual.norm();
            double delta=(a.pos.z-b.pos.z)+(a.h-b.h);
            double l=min(a.h,b.h)+max(0.,min(a.h-b.h,delta));
            double r=min(a.h,b.h)+max(0.,min(b.h-a.h,-delta));
            if(std::isfinite(e.sill)){
                l=max(0.,(a.pos.z-e.sill)+a.h);
                r=max(0.,(b.pos.z-e.sill)+b.h);
            }
            double wave=max(abs(a.u.dot(normal))+std::sqrt(g*l),abs(b.u.dot(normal))+std::sqrt(g*r));
            double viscosity=.5*wave*e.dual.norm()*min(l,r);
            double energy=(a.u-b.u).sq()/g;
            double jump=.5*wave*e.dual.norm()*(l-r)*delta;
            double mix=.5*abs(e.q)*energy;
            double visc=viscosity*energy;
            double work=-delta*e.q+(a.u.dot(e.fa-e.impulse)+b.u.dot(e.fb+e.impulse)
                                +.5*e.q*(a.u.sq()-b.u.sq()))/g;
            book[PowerResidual]+=R(dt)*abs(work+jump+mix+visc);
            book[JumpLoss]+=R(dt)*jump;book[MixLoss]+=R(dt)*mix;
            book[ViscousLoss]+=R(dt)*visc;
            book[CellPressureWork]+=R(dt)*(a.u.dot(e.fa)+b.u.dot(e.fb))/g;
        }
    }
    for(auto& a:tri){
        Vec force=a.slope*(-g*a.volume);
        a.log[SlopeX]+=R(dt)*force.x;
        a.log[SlopeY]+=R(dt)*force.y;
        a.log[ImpulseNorm]+=R(dt)*force.norm();
    }
}
}
