// Backward two-cell flux on each actual stepped face.
// Choose orientation once from the zero-transfer Riemann problem.
#pragma once
#include "stores.hpp"
namespace mobile {
struct Trial {
    double x{},y{},half{},eta{},ud{},ur{};
    Real r{},model{};
    Head hd{},hr{};
    EdgeWater d{},a{};
};
struct Pair {
    const Cell &d,&a;
    const Crest &edge;
    double dt,c,nd,na;
    Trial operator()(double x,double y)const{
        Trial t;
        t.x=x;t.y=y;
        Real q=x*d[V];
        t.hd=x?d.b.level(double(y*d[V])):d.level;
        t.hr=x?a.b.level(double(a[V]+q)):a.level;
        t.d=edge.at(t.hd);t.a=edge.at(t.hr);
        t.half=.5*dt*(t.d.P-t.a.P);
        t.eta=.5*dt*c*min(t.d.A,t.a.A);
        Real transfer=x*d.m;
        Real denom=a.m+transfer+t.eta;
        Real left=d.m*nd+t.half,right=a.m*na+t.half;
        if(!denom){
            // A dry receiver gives a pole at x=0. Divide the residual
            // by 1+dt*c*A*rho/(2*(m_r+moved+eta)) and take the limit.
            t.r=-Real(t.half)*d[V]/(d.m*c);
            return t;
        }
        Real f=t.eta/denom;
        t.ud=double((left+f*right)/(d.m+f*a.m));
        t.ur=double((right+(transfer+t.eta)*t.ud)/denom);
        double u=.5*(t.ud+t.ur);
        t.model=Real(dt)*((u>0.?t.d.A:t.a.A)*u+.5*c*(t.d.A-t.a.A));
        Real stabilizer=.5*dt*c*t.d.A*(d.m/d[V]);
        t.r=(q-t.model)*(denom/(denom+stabilizer));
        return t;
    }
};
struct Open {
    const Cell& d;
    Bar edge;
    double dt,c,nd;
    Trial operator()(double x,double y)const{
        Trial t;
        t.x=x;t.y=y;
        t.hd=x?d.b.level(double(y*d[V])):d.level;
        edge.measure(t.hd,t.d);
        t.half=dt*.5*t.d.P;
        t.ud=nd+double(t.half/d.m);
        t.model=Real(dt)*t.d.A*(max(0.,t.ud)+.5*c);
        t.r=x*d[V]-t.model;
        return t;
    }
};

// Illinois secants with a bracket. Approximate donor exhaustion in the
// retained fraction y, never by truncating a discharge to the stock.
template<class T>
Trial root(const T& problem,Trial first,Book book){
    const Real volume=problem.d[V];
    need(first.r<=0.,"non-bracketing flow orientation");
    Trial answer=first;
    if(first.r<0.){
        Trial end=problem(1.,0.);
        need(end.r>=0.,"non-bracketing full discharge");
        double lo=0.,hi=1.;
        Real a=first.r,b=end.r;
        int side=0;
        Real scale=min(volume,abs(a));
        for(int k=0;k<68;k++){
            double x=a+b>0.?lo+(hi-lo)*double(-a/(b-a)):hi-(hi-lo)*double(b/(b-a));
            if(!(x>lo&&x<hi)||k>26)x=.5*(lo+hi);
            if(x==lo||x==hi)break;
            Trial t=problem(x,1.-x);
            book[Iterations]++;
            if(abs(t.r)<abs(answer.r)||!answer.x)answer=t;
            if(abs(t.r)<=2.e-13L*(scale+x*volume)){answer=t;break;}
            if(t.r>0.){
                hi=x;b=t.r;
                if(side>0)a*=.5;
                side=1;
            }else{
                lo=x;a=t.r;
                if(side<0)b*=.5;
                side=-1;
            }
            if(lo>1.-1.e-6&&hi==1.)break;
        }
        if(lo>1.-1.e-6&&hi==1.&&abs(answer.r)>2.e-13L*volume){
            // Geometrically bracket a very small retained volume, down to
            // the smallest positive binary64 fraction. Keep unresolved
            // terminal cases in the numerical ledger.
            double bottom=std::log(std::numeric_limits<double>::denorm_min());
            double top=std::log(1.-lo);
            for(int i=0;i<58;i++){
                double mid=.5*(bottom+top),y=std::exp(mid);
                Trial t=problem(1.-y,y);
                book[Iterations]++;
                if(abs(t.r)<abs(answer.r))answer=t;
                if(abs(t.r)<=2.e-13L*volume)break;
                if(t.r>0.)bottom=mid;
                else top=mid;
            }
        }
    }
    Real error=abs(answer.x*volume-answer.model);
    book[Exchanges]++;
    book[Defect]+=error;
    book.peak(Residual,error);
    if(error>1.e-10L*volume){
        book[Unresolved]++;
        book.peak(ResidualDry,volume);
    }
    need(answer.y>0.&&answer.x>=0.&&std::isfinite(error),"invalid pair solve");
    return answer;
}

inline void pair(Cell& l,Cell& r,const Face& face,Real* log,Book book,double dt){
    if(!l.m&&!r.m)return;
    Crest crest=face.crest(l.b,r.b);
    auto L=crest.at(l.level),R=crest.at(r.level);
    const double depth=max(L.depth,R.depth);
    if(depth<=0.)return;
    const double c=std::sqrt(g*depth);
    V2 n=face.n;
    double ul=dot(n,l.u),ur=dot(n,r.u);
    Pair forward{l,r,crest,dt,c,ul,ur};
    Pair backward{r,l,crest,dt,c,-ur,-ul};
    Trial zero;
    bool reverse=!l.m;
    if(!reverse){zero=forward(0.,1.);reverse=zero.r>0.;}
    if(reverse){
        need(r.m>0.,"dry backflow");
        zero=backward(0.,1.);
        n=-1.*n;
    }
    auto& d=reverse?r:l;
    auto& a=reverse?l:r;
    auto t=root(reverse?backward:forward,zero,book);
    Real x=t.y<.5?1.-Real(t.y):t.x,y=t.x<.5?1.-Real(t.x):t.y;
    Real q=x*d[V],dm=x*d.m,hd=Real(t.hd.base)+t.hd.h,ha=Real(t.hr.base)+t.hr.h;
    Real old_d=d.pw,old_a=a.pw,load=d.ps+a.ps;
    V2 vin=d.u,other=a.u;
    double vn=t.ud-t.ur;
    Real visc=t.eta*vn;
    const int offset=reverse?ReturnV:SendV;
    for(int j=0;j<3;j++){
        Real sent=x*d[j];
        log[offset+j]+=sent;
        a[j]+=sent;d[j]*=y;
    }
    for(int j=0;j<2;j++){
        Real v=j?n.y:n.x;
        Real accelerated=d[Mx+j]+v*(t.half-visc);
        Real adv=accelerated*x;
        d[Mx+j]=accelerated*y;
        a[Mx+j]+=adv+v*(t.half+visc);
        Real flux=adv+v*(.5*dt*(t.d.P+t.a.P)+visc);
        log[FluxX+j]+=reverse?-flux:flux;
    }
    log[BedL]+=dt*(reverse?t.a.P:t.d.P);
    log[BedR]+=dt*(reverse?t.d.P:t.a.P);
    Real md=d.m,ma=a.m;
    d.refresh(book);a.refresh(book);
    Real hydro=q*(t.hd-t.hr)-Real(t.half)*(t.ud+t.ur)/g;
    book.minimum(MinHydro,hydro);
    book[PairGravity]+=hydro;
    book[PairViscosity]+=visc*vn/g;
    book[PairMix]+=dm*sq(d.u-a.u)/(2.*g);
    book[BackwardP]+=(old_d-d.pw-hd*q)+(old_a-a.pw+ha*q);
    book[BackwardK]+=(md*sq(vin-d.u)+ma*sq(other-a.u))/(2.*g);
    book[MoveS]+=(d.ps+a.ps)-load;
    book.peak(MaxLocalRatio,t.x);
    log[PeakStep]=max(log[PeakStep],Real(max(abs(l.b.z[face.a]-r.b.z[face.c]),
                                            abs(l.b.z[face.b]-r.b.z[face.d]))));
    log[PeakGap]=max(log[PeakGap],Real(abs(t.d.depth-t.a.depth)));
}

inline void boundary(Cell& d,const Face& face,Real* log,Book book,double dt,double time){
    if(!d.m)return;
    Bar e=face.edge(d.b);
    EdgeWater water;
    e.measure(d.level,water);
    if(!(water.depth>0.))return;
    V2 n=face.n;
    double un=dot(n,d.u),c=std::sqrt(g*water.depth);
    if(face.mode==2){
        Real old=d.ke;
        Real factor=dt*c*water.A;
        d.impulse(n,-un*d.m*factor/(d.m+factor),WallX);
        d.refresh(book);
        book[WallLoss]+=old-d.ke;
        return;
    }
    Open problem{d,e,dt,c,un};
    Trial t=root(problem,problem(0.,1.),book);
    Real x=t.y<.5?1.-Real(t.y):t.x,y=t.x<.5?1.-Real(t.x):t.y;
    Real q=x*d[V],dm=x*d.m,hd=Real(t.hd.base)+t.hd.h;
    Real old=d.pw,m=d.m,load=d.ps,depart=x*(d[Sand]+d[Granule]);
    V2 vin=d.u;
    for(int j=0;j<3;j++){log[j]+=x*d[j];book[TrialV+j]+=x*d[j];d[j]*=y;}
    for(int j=0;j<2;j++){
        Real v=j?n.y:n.x;
        Real accelerated=d[Mx+j]+v*t.half;
        log[FluxX+j]+=x*accelerated+v*t.half;
        d[Mx+j]=accelerated*y;
    }
    log[BedL]+=dt*t.d.P;
    if(q>0.){
        double a=t.hd.depth(d.b.z[face.a]),b=t.hd.depth(d.b.z[face.b]);
        double start=a<0.?a/(a-b):0.,end=b<0.?a/(a-b):1.;
        a=max(0.,a);b=max(0.,b);
        double at=a+b>0.?start+(end-start)*(a+2.*b)/(3.*(a+b)):
                  (d.b.z[face.a]==d.b.z[face.b]?.5:double(d.b.z[face.b]<d.b.z[face.a]));
        log[OutX]+=q*(1.-at);log[OutY]+=q*at;
        if(t.ud<0.){log[ReversedV]+=q;book[Backflow]+=q;}
        log[ClockOut]+=q*time;
        if(!log[FirstOut])log[FirstOut]=time;
        log[LastOut]=time;
    }
    d.refresh(book);
    Real outload=s*depart*(hd-(t.d.A?t.d.P/(g*t.d.A):0.));
    book[LeaveWork]+=q*hd+dm*sq(d.u)/(2.*g)-t.half*t.ud/g;
    book[LeaveLoad]+=outload;
    book[BackwardP]+=(old-d.pw-hd*q);
    book[BackwardK]+=m*sq(vin-d.u)/(2.*g);
    book[MoveS]+=d.ps-load+outload;
    book.peak(MaxLocalRatio,t.x);
}
}
