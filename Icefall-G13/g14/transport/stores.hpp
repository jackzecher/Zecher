// Conserved stocks, independently integrated ledgers and local bed exchange.
#pragma once
#include "geometry.hpp"
namespace mobile {

// Rows shared with model.py. Units are m, s and water density, except that
// energy has also been divided by g and is reported in m^4.
enum State { V,Sand,Granule,Mx,My,B0,B1,B2,C0,C1,C2,nState };
enum Column { Height,Low,Depth,WetArea,WaterP,LoadP,BedP,Kinetic,Speed,MinStock,
              SandOut,GranuleOut,SandIn,GranuleIn,DragX,DragY,SinkX,SinkY,WallX,WallY,
              PeakC,PeakSpeed,WetSeconds,AreaSeconds,LoadSeconds,PeakWater,nColumn };
enum Ledger { SendV,SendS,SendG,ReturnV,ReturnS,ReturnG,FluxX,FluxY,BedL,BedR,
              OutX,OutY,SrcX,SrcY,Opening,ReversedV,ClockOut,ClockIn,
              LastOut,FirstOut,PeakStep,PeakGap,nLedger };
enum Record { InitialW,InitialS,InitialB,InitialK,FinalW,FinalS,FinalB,FinalK,
              Issued,Admitted,Arrival,Backing,ArriveWork,ArriveMix,ArriveSlack,
              LeaveWork,LeaveLoad,PairGravity,PairViscosity,PairMix,
              BackwardP,BackwardK,WallLoss,DragWork,SettledLoss,PickupLoss,
              LiftCost,DragPlant,ChangeW,ChangeB,ChangeS,MoveS,InletS,
              Rise,Drop,PeakIncrease,MinHydro,MaxPower,MinSlack,
              Exchanges,Iterations,Sources,Unresolved,Defect,Residual,ResidualDry,
              TinyWater,Stalled,MaximumC,MaximumSpeed,MaxLocalRatio,MinCover,
              WetAreaTime,LoadTime,TimeThick,WaterThick,MaxThickVolume,FirstThick,
              OpenClock,Steps,CeilingDefeat,EntryPeak,Backflow,VolumeTime,BlockFaces,BlockRetry,BlockIterations,BlockTolerance,InletUnresolved,InletResidual,InletAffected,InletWithheld,
              TrialV,TrialS,TrialG,MeasureInput,nRecord };

struct Book {
    Real *r;
    Real& operator[](int k)const{return r[k];}
    void minimum(int k, Real x){r[k]=min(x,r[k]);}
    void peak(int k, Real x){r[k]=max(x,r[k]);}
};

struct Grain {
    double d,fall,critical;
    explicit Grain(double diameter):d(diameter){
        double Rg=(s-1.)*g, star=d*std::cbrt(Rg/(viscosity*viscosity));
        double theta=.3/(1.+1.2*star)+.055*(1.-std::exp(-.02*star));
        fall=Rg*d*d/(18.*viscosity+std::sqrt(.75*Rg*d*d*d));
        critical=theta*Rg*d; // critical shear divided by water density
    }
};
struct Params {
    double dt,rough,efficiency,cap,supply,fall,post;
    int reverse;
    Grain grain[2]={Grain(.0002),Grain(.002)};
};
struct Cell {
    Real *p,*col;
    Floor b{};
    Real start[3]{};
    double base[3]{};
    Head level{};
    Wet wet{};
    V2 u{};
    Real m{},pw{},ps{},ke{},pb{};
    Real& operator[](int k)const{return p[k];}
    Real cover(int i)const{return start[i%3]+p[B0+i];}
    void ground(Book book){
        double change[3],mid[3];
        for(int j=0;j<3;j++){
            Real least=min(cover(j),cover(3+j));
            need(least>=0.,"negative ground cover");
            book.minimum(MinCover,least);
            col[MinStock]=min(col[MinStock],least);
            change[j]=double((p[B0+j]+p[C0+j])*3./b.area);
            mid[j]=base[j]+.5*change[j];
            b.z[j]=base[j]+change[j];
        }
        b.update();
        pb=s*b.product(change,mid);
    }
    void refresh(Book book){
        need(p[V]>=0.&&p[Sand]>=0.&&p[Granule]>=0.,"negative moving store");
        level=b.level(double(p[V]));
        wet=b.wet(level.h);
        Real load=p[Sand]+p[Granule];
        m=p[V]+s*load;
        if(!m){
            need(!p[Mx]&&!p[My],"empty cell has momentum");
            u={};pw=ps=ke=0.;
            return;
        }
        need(p[V]>0.,"solid moving without water");
        u={double(p[Mx]/m),double(p[My]/m)};
        pw=p[V]*(Real(level.base)+level.h)-wet.j;
        ps=s*load*(pw/p[V]);
        ke=.5*(u.x*p[Mx]+u.y*p[My])/g;
        Real concentration=load/p[V];
        double speed2=sq(u);
        need(std::isfinite(speed2)&&std::isfinite(pw+ps+ke),"nonfinite wet state");
        col[PeakC]=max(col[PeakC],concentration);
        col[PeakSpeed]=max(col[PeakSpeed],Real(speed2));
        col[PeakWater]=max(col[PeakWater],p[V]);
        book.peak(MaximumC,concentration);
        book.peak(MaximumSpeed,speed2);
        if(!wet.area){
            book[Stalled]++;
            book.peak(TinyWater,p[V]);
        }
    }
    void observe(){
        col[Height]=level.elevation();col[Low]=level.base;
        col[Depth]=level.h;col[WetArea]=wet.area;
        col[WaterP]=pw;col[LoadP]=ps;col[BedP]=pb;col[Kinetic]=ke;
        col[Speed]=length(u);col[PeakSpeed]=std::sqrt(col[PeakSpeed]);
    }
    void impulse(V2 n,Real a,int k){
        Real x=a*n.x,y=a*n.y;
        p[Mx]+=x;p[My]+=y;
        col[k]+=x;col[k+1]+=y;
    }
};

inline void material(Cell& c,Book book,const Params& p,double dt){
    if(!(c.wet.area>0.&&c[V]>0.))return;
    const double area=c.wet.area,depth=double(c[V]/area);
    double d43=depth*std::cbrt(depth);
    double resistance=dt*g*p.rough*p.rough*length(c.u);
    double fraction=resistance>0.?resistance/(resistance+d43):0.;
    double retain=resistance>0.?d43/(resistance+d43):1.;
    const Real W=c.ke*fraction*(1.+retain);
    const double shear=double(c.m/(area*dt))*length(c.u)*fraction;
    book[DragWork]+=W;
    for(int j=0;j<2;j++){
        c.col[DragX+j]-=c[Mx+j]*fraction;
        c[Mx+j]*=retain;
    }
    if(!(c[Sand]+c[Granule]>0.||W*p.efficiency>0.)){
        if(fraction>0.)c.refresh(book);
        return;
    }
    auto w=c.b.shares(c.level.h);
    Real pickup[6]{},settled[2]{};
    Real removal=0.,addition=0.,cost=0.;
    double velocity_head=sq(c.u)*(p.post?retain*retain:1.)/(2.*g);
    for(int k=0;k<2;k++){
        const auto& grain=p.grain[k];
        settled[k]=c[Sand+k]*(-std::expm1(-grain.fall*p.fall*dt/depth));
        removal+=settled[k];
        if(!(shear>grain.critical&&W*p.efficiency>0.))continue;
        const Real charge=s*(grain.d+c.level.h+velocity_head);
        const Real potential=p.efficiency*W*(1.-grain.critical/shear)/charge;
        for(int j=0;j<3;j++){
            int i=3*k+j;
            Real stock=c.cover(i),total=c.cover(j)+c.cover(j+3);
            if(!(stock>0.&&w[j]>0.))continue;
            Real E=stock*(-std::expm1(-double(w[j]*potential/total)));
            pickup[i]=E;
            addition+=E;
            cost+=E*charge;
        }
    }
    if(!(removal>0.||addition>0.)){
        if(fraction>0.)c.refresh(book);
        return;
    }
    book[LiftCost]+=cost;book[DragPlant]+=p.efficiency*W;
    book.peak(MaxPower,cost-p.efficiency*W);
    Real old=c.ke,water=c.pw,load=c.ps,bed=c.pb;
    for(int k=0;k<2;k++){
        c.col[SandIn+k]+=settled[k];
        c[Sand+k]-=settled[k];
        for(int j=0;j<3;j++){
            int i=3*k+j;
            Real stock=c.cover(i),D=w[j]*settled[k],E=pickup[i];
            // Use the retained stock when the withdrawal is nearly complete.
            if(E>stock*.5)c[B0+i]=(stock-E+D)-c.start[j];
            else c[B0+i]+=D-E;
            c.col[SandOut+k]+=E;
            c[Sand+k]+=E;
        }
    }
    Real f=s*removal/c.m;
    for(int j=0;j<2;j++){
        c.col[SinkX+j]-=c[Mx+j]*f;
        c[Mx+j]*=1.-f;
    }
    Real settled_loss=old*retain*retain*f;
    Real uptake_loss=old*retain*retain*(1.-f)*(s*addition)/(c.m*(1.-f)+s*addition);
    book[SettledLoss]+=settled_loss;
    book[PickupLoss]+=uptake_loss;
    c.ground(book);
    c.refresh(book);
    book[ChangeW]+=c.pw-water;book[ChangeB]+=c.pb-bed;
    book[ChangeS]+=c.ps-load;
    Real difference=(c.pw-water)+(c.pb-bed)+(c.ps-load)+(c.ke-old);
    if(difference>0.)book[Rise]+=difference;
    else book[Drop]-=difference;
    book.peak(PeakIncrease,difference);
}
}
