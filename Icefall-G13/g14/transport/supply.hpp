// Finite water from an exterior donor at rest. Its available head and
// volume constrain the common delivery head across all wetted legs.
#pragma once
#include "exchange.hpp"
namespace mobile {
struct Inflow {
    double q{},imp{},moment{},w{},dq{},dl{};
};
inline Inflow incoming(double a,double b,double len,Head E,Head L){
    const double h=E.depth(min(a,b)),D=E-L;
    if(h<=0.||D<=0.)return {};
    const double u=max(0.,E.depth(max(a,b))),span=abs(a-b);
    Inflow f;
    f.w=span>h?len*h/span:len;
    // e=E-z <= 3D. Critical entry d=2e/3 with exact excess pressure.
    if(u<3.*D){
        const double w=min(h,3.*D),length=h<=3.*D?f.w:len*(w-u)/span;
        double x=std::sqrt(u/w),s2=1.+x+x*x,s4=s2+x*x*x*(1.+x);
        const double scale=std::sqrt(2.*g*w/3.);
        f.q=length*scale*w*(4./15.)*s4/(1.+x);
        f.dq=length*scale*(2./3.)*s2/(1.+x);
        double arm=(2.+x*(4.+x*(6.+x*(8.+x*(10.+x*5.)))))/(7.*(1.+x)*s4);
        f.moment=f.q*((f.w-length)+length*arm)/len;
        f.imp=(2./9.)*length*g*(w*w+w*u+u*u);
        if(w>D){
            double high=w-D,low=max(0.,u-D),wet=u>=D?length:len*high/span;
            f.imp-=g*wet*(high*high+low*high+low*low)/6.;
        }
    }
    // e >= 3D. Equal depths, kinetic head limited by tailwater.
    if(h>3.*D||u==3.*D){
        double w=max(u,3.*D),length=u>=3.*D?f.w:len*(h-w)/span;
        double speed=std::sqrt(2.*g*D);
        double high=h-D,low=w-D,q=length*speed*.5*(high+low);
        f.q+=q;f.imp+=speed*q;
        f.moment+=q*length/len*(high+2.*low)/(3.*(high+low));
        f.dq+=q/(2.*D);
        f.dl+=q/(2.*D)-speed*length; // minus derivative in L
    }
    if(b<a)f.moment=f.q-f.moment;
    return f;
}

struct Gate {
    Face face;
    Real* log;
    Inflow f;
};
struct Entry {
    Cell* cell;
    vector<Gate> gates;
    double volume{},derivative{},q{},error{};
    Head head{};
    void trial(Head E,double dt,double x){
        volume=x;
        head=cell->b.level(double((*cell)[V]+x));
        double area=cell->b.wet(head.h).area;
        double dl=0.,de=0.;
        q=0.;
        for(auto& row:gates){
            auto& e=row.face;
            row.f=incoming(cell->b.z[e.a],cell->b.z[e.b],e.L,E,head);
            q+=row.f.q;dl+=row.f.dl;de+=row.f.dq;
        }
        derivative=area>0.?dt*de/(1.+dt*dl/area):dt*de;
        error=dt*q-x;
    }
    void solve(Head E,double dt){
        trial(E,dt,0.);
        if(!q)return;
        double lo=0.,hi=dt*q;
        for(int k=0;k<60;k++){
            double x=.5*(hi+lo);
            if(k<16){
                double area=cell->b.wet(head.h).area,dl=0.;
                for(auto& row:gates)dl+=row.f.dl;
                if(area>0.){
                    double step=volume+error/(1.+dt*dl/area);
                    if(step>lo&&step<=hi)x=step;
                }else if(!k)x=hi;
            }
            if(!(x>lo&&x<=hi))break;
            trial(E,dt,x);
            if(error>=0.){
                lo=x;
                if(error<=2.e-13*x)return;
            }else hi=x;
            if(hi-lo<=3.e-15*hi)break;
        }
        if(volume!=lo)trial(E,dt,lo);
    }
    void deliver(Book book,Head E,double dt,double time){
        if(volume==0.){book[InletWithheld]+=error;return;}
        Cell& r=*cell;
        Real v=volume,old=r.pw,load=r.ps,m=r.m;
        V2 u=r.u;
        book[Sources]++;
        Real delivered=0.,px=0.,py=0.,slack=0.;
        for(auto& row:gates){
            auto& e=row.face;
            auto& f=row.f;
            if(!f.q)continue;
            Real a=v*f.q/q,b=v*f.imp/q;
            Real deficit=a*(E-head)-b*b/(2.*g*a);
            book.minimum(MinSlack,deficit);
            slack+=deficit;
            row.log[ReturnV]+=a;
            row.log[FluxX]+=b*e.n.x;row.log[FluxY]+=b*e.n.y;
            row.log[SrcX]+=v*(f.q-f.moment)/q;
            row.log[SrcY]+=v*f.moment/q;
            row.log[Opening]+=f.w*dt;
            row.log[ClockIn]+=a*time;
            px-=b*e.n.x;py-=b*e.n.y;
            delivered+=a;
        }
        book[Admitted]+=delivered;book[MeasureInput]+=delivered;book[Arrival]+=time*delivered;
        r[V]+=delivered;r[Mx]+=px;r[My]+=py;
        r.refresh(book);
        const Real raw=abs(error);
        book[Defect]+=raw;book.peak(Residual,raw);book.peak(InletResidual,raw);
        if(raw>1.e-10L*v){book[Unresolved]++;book.peak(ResidualDry,v);
            book[InletUnresolved]++;book.peak(InletAffected,v);}
        book[ArriveWork]+=delivered*(Real(E.base)+E.h);
        book[BackwardP]+=old-r.pw+delivered*(Real(r.level.base)+r.level.h);
        book[BackwardK]+=m*sq(r.u-u)/(2.*g);
        book[ArriveSlack]+=slack;
        book[InletS]+=r.ps-load;
        for(auto& row:gates)if(row.f.q){
            V2 entry=(-row.f.imp/row.f.q)*row.face.n;
            book[ArriveMix]+=v*(row.f.q/q)*sq(r.u-entry)/(2.*g);
        }
        book.peak(CeilingDefeat,r.level-E);
        book.peak(EntryPeak,E.elevation());
    }
};

struct Donor {
    vector<Entry> receivers;
    Real carry;
    Head E{};
    double derivative{};
    void append(Cell& c,const Face& e,Real* log){
        for(auto& row:receivers)if(row.cell==&c){
            row.gates.push_back({e,log,{}});
            return;
        }
        receivers.push_back({&c,{{e,log,{}}}});
    }
    Real possible(double h,double dt){
        E.h=h;
        Real total=0.;
        derivative=0.;
        for(auto& row:receivers){
            row.solve(E,dt);total+=row.volume;derivative+=row.derivative;
        }
        return total;
    }
    void feed(Book book,const Params& p,double time){
        need(!receivers.empty(),"absent aperture");
        E.base=p.cap;
        for(auto& row:receivers)for(auto& x:row.gates){
            auto& b=row.cell->b;
            E.base=min(E.base,min(b.z[x.face.a],b.z[x.face.b]));
        }
        Real grant=Real(p.supply)*p.dt,available=grant+carry;
        book[Issued]+=grant;
        double lo=0.,hi=p.cap-E.base;
        Real admitted=possible(hi,p.dt);
        if(admitted>available){
            for(int k=0;k<64;k++){
                double x=.5*(hi+lo);
                if(k<20&&derivative>0.){
                    double next=E.h+double((available-admitted)/derivative);
                    if(next>lo&&next<hi)x=next;
                }
                if(x==lo||x==hi)break;
                admitted=possible(x,p.dt);
                if(admitted<=available){
                    lo=x;
                    if(available-admitted<2.e-13L*available)break;
                }else hi=x;
            }
            if(E.h!=lo)admitted=possible(lo,p.dt);
        }
        need(admitted<=available&&admitted>=0.,"source work exceeded");
        carry=available-admitted;
        book.peak(Backing,carry);
        for(auto& row:receivers)row.deliver(book,E,p.dt,time);
    }
};
}
