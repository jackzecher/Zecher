// SI units. Volume, momentum per water density and energy per density and g.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <limits>
#include <map>
#include <stdexcept>
#include <utility>
#include <vector>
namespace join {
using std::array;
using std::vector;
using std::min;
using std::max;
using std::abs;
using R=long double;
constexpr double g=9.80665;
constexpr double inf=std::numeric_limits<double>::infinity();
inline void need(bool ok,const char* problem){
    if(!ok)throw std::runtime_error(problem);
}
struct Vec {
    double x{},y{};
    Vec operator+(Vec b)const{return {x+b.x,y+b.y};}
    Vec operator-(Vec b)const{return {x-b.x,y-b.y};}
    Vec operator*(double s)const{return {x*s,y*s};}
    Vec operator/(double s)const{return {x/s,y/s};}
    Vec& operator+=(Vec b){x+=b.x;y+=b.y;return *this;}
    Vec& operator-=(Vec b){x-=b.x;y-=b.y;return *this;}
    double dot(Vec b)const{return x*b.x+y*b.y;}
    double sq()const{return x*x+y*y;}
    double norm()const{return std::hypot(x,y);}
    Vec cw()const{return {y,-x};}
};
struct Point {Vec p;double z;};
struct Params {
    double dt,fraction,n,rate,head,stop;
    int maxsteps;
};
// Individually observable histories, in the order read by the Python wrapper.
enum Summary {
    Steps,Smallest,MaxFraction,Iterations,MaxIterations,StorageResidual,StorageAbsolute,
    Trials,Transfers,Fronts,ClosedBefore,ClosedAfter,Broken,Blocked,Overtopped,
    DualWater,BeforeVolume,AfterVolume,EarlyVolume,CrossStep,PassStep,
    Offered,Admitted,Withheld,EntryHead,EntryWork,BoundViolation,EntryForced,
    Exported,ExitWork,DragLoss,JumpLoss,MixLoss,ViscousLoss,PowerResidual,
    InitialV,InitialK,InitialP,InitialLump,FinalV,FinalK,FinalP,FinalLump,
    EnergyDefect,PositiveDefect,MaxDefect,InitialWet,FinalWet,MaxWet,
    PeakSpeed,PeakDepth,MinActive,HighestEntryGap,SmallestEntryGap,
    MassError,MomentumError,TriangleError,PrimalMismatch,ContactLength,
    MaxMassRatio,MaxMomentumRatio,CellPressureWork,CountSummary
};
enum Vertex {
    Depth,Ux,Uy,Volume,Px,Py,RootError,WaterIn,WaterOut,FluxX,FluxY,PressureX,PressureY,
    ReactionX,ReactionY,WallX,WallY,InputX,InputY,ResistanceX,ResistanceY,
    NormFlux,WaterResidual,WaterScale,XResidual,YResidual,PScale,MinVolume,CountVertex
};
enum Element {
    AreaWet,Stored,Potential,MomX,MomY,FromEdges,ToEdges,ImpulseX,ImpulseY,ImpulseNorm,
    SlopeX,SlopeY,FrictionX,FrictionY,VolumeResidual,VolumeScale,
    MomentumResidualX,MomentumResidualY,MomentumScale,CountElement
};
enum Face {
    Forward,Backward,LeftToRight,RightToLeft,NormalX,NormalY,Section,Pressure,
    WetLength,OpenTime,GroundSpan,FluxNow,MomentumNowX,MomentumNowY,
    TreatedWet,TransferBefore,TransferAfter,InitialReach,FinalReach,
    BoundaryPressure,WorkIn,WorkOut,MaxFlux,CountFace
};
struct Book {
    R* x{};
    R& operator[](int k){return x[k];}
    void high(int k,R v){if(v>x[k])x[k]=v;}
    void low(int k,R v){if(v<x[k])x[k]=v;}
};
struct Node {
    Point pos;
    Vec u,m;
    double h{},v{},area{},span{},fixed{},w{},dw{};
    double dv{},out{};
    Vec dm,friction;
    double oldV;
    Vec oldM;
    R* log{};
    double level()const{return pos.z+h;}
    void reset(){dv=0.;out=0.;dm={};friction={};}
    void add(double q,Vec f){
        dv+=q;dm+=f;
    }
    void mass(R q){log[q>=0.?WaterIn:WaterOut]+=abs(q);}
    void impulse(int key,Vec p,double weight=1.){
        log[key]+=R(weight)*p.x;log[key+1]+=R(weight)*p.y;
        log[NormFlux]+=R(weight)*p.norm();
    }
};
struct Triangle {
    int v[3],e[3];
    Vec dual[3],slope;
    double area;
    double cover,w[3];
    double volume,potential,oldV;
    Vec momentum,oldM;
    R* log{};
};
struct Edge {
    int i,j,left,right,bc;
    double sill,len;
    Vec n,full,dual;
    // Discharge along the oriented dual, and pressure and impulse rates.
    double q{},p{};
    Vec impulse,fa,fb;
    // Each physical boundary half is assigned to its adjacent vertex.
    double out[2]{},in[2]{},extra[2]{};
    R* log{};
};
struct Domain {
    vector<Node> node;
    vector<Triangle> tri;
    vector<Edge> edge;
    vector<int> gate,partial,active;
    Params par;
    Book book;
    R time{},carry{};
    int total_steps=0;
    Domain(int np,int nt,int nf,const Point* points,const int* t,const int* faces,
           const double* crest,Params config):node(np),tri(nt),edge(nf),par(config){
        need(np>=3&&nt>0&&nf>0,"empty mesh");
        for(int k=0;k<np;k++)node[k].pos=points[k];
        std::map<std::pair<int,int>,int> ids;
        for(int k=0;k<nf;k++){
            const int* v=faces+5*k;
            auto& e=edge[k];
            e.i=v[0];e.j=v[1];e.left=v[2];e.right=v[3];e.bc=v[4];e.sill=crest[k];
            need(e.i>=0&&e.i<np&&e.j>=0&&e.j<np&&e.i!=e.j,"edge indices");
            need(e.left>=0&&e.left<nt&&e.right<nt&&((e.bc==0)==(e.right>=0)),"incidence");
            need(ids.emplace(std::minmax(e.i,e.j),k).second,"repeated edge");
            auto d=points[e.j].p-points[e.i].p;
            e.len=d.norm();
            need(e.len>0.,"zero length");
            e.n=d.cw()/e.len;
            if(e.bc==3)gate.push_back(k);
            if(std::isfinite(e.sill)){
                need(e.sill>=max(points[e.i].z,points[e.j].z),"invalid step height");
            }
            for(auto i:{e.i,e.j})node[i].span=max(node[i].span,abs(points[e.i].z-points[e.j].z));
        }
        vector<Vec> check(np);
        for(int k=0;k<nt;k++){
            auto& a=tri[k];
            for(int r=0;r<3;r++){
                a.v[r]=t[3*k+r];
                need(a.v[r]>=0&&a.v[r]<np,"triangle index");
            }
            const auto& l=points[a.v[0]];
            const auto& m=points[a.v[1]];
            const auto& h=points[a.v[2]];
            auto b=m.p-l.p,c=h.p-l.p;
            a.area=.5*b.dot(c.cw());
            need(a.area>0.,"nonpositive area");
            a.slope=(c.cw()*(m.z-l.z)-b.cw()*(h.z-l.z))/(2.*a.area);
            for(int r=0;r<3;r++){
                int i=a.v[r],j=a.v[(r+1)%3],q=a.v[(r+2)%3];
                node[i].area+=a.area/3.;
                int ix=ids.at(std::minmax(i,j));a.e[r]=ix;
                auto& e=edge[ix];
                double sign=e.i==i?1.:-1.;
                need((sign==1.?e.left:e.right)==k,"wrong orientation");
                // Centroid minus side midpoint, turned toward j.
                Vec v=((points[q].p-points[i].p)+(points[q].p-points[j].p)).cw()/6.;
                a.dual[r]=v*sign;
                e.full+=a.dual[r];
                check[i]+=v;check[j]-=v;
                if(e.right<0){
                    check[i]+=e.n*(.5*e.len);
                    check[j]+=e.n*(.5*e.len);
                }
            }
        }
        for(int k=0;k<np;k++){
            need(node[k].area>0.&&check[k].norm()<1.e-9*sqrt(node[k].area),"open vertex polygon");
        }
        need(par.dt>0.&&par.fraction>0.&&par.fraction<1.&&par.n>=0.&&par.rate>=0.,"parameters");
        need(!par.rate||!gate.empty(),"missing prescribed inlet");
    }
    void storage(bool initial);
    void totals(bool start);
    double estimate(double maxdt,bool feeding);
    void forcing(double dt);
    void update(double dt);
    void trace(double dt);
    void close();
};
}
