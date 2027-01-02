// Passive concentration on the accepted implicit glacier-face volumes.
// Units of length for all volumes divided by the common raster area.
// Per-species histories include no label or cap based on terrain outcomes.
#include <array>
#include <limits>

namespace passive {
constexpr int nf=6;
using V=std::array<double,nf>;
struct Timing {
    double time=0.,power=0.,first=0.,last=0.;
};
struct Mass {
    double kept=0.,input=0.,received=0.,exported=0.,melt=0.,calve=0.,dry=0.;
    double climb=0.,lift=0.;
};
struct Face {
    int target=-1;
    double flux=0.;
};
struct Cell {
    Face edge[4]{};
    int n=0;
    double liquid=0.,melt=0.,front=0.,surface=0.,released=0.;
    double denominator() const {return liquid+melt+front+released;}
};
struct Trend {
    double iterations=0.,cycle_steps=0.,cycle_max=0.,peak_m3=0.,rows=0.,exchanges=0.;
    double rejected_depth=0.;
};
static_assert(sizeof(Mass)==9*sizeof(double)&&sizeof(Timing)==4*sizeof(double)&&
              sizeof(Trend)==7*sizeof(double),"Observer ABI changed");

static inline bool connect(std::vector<Cell>& x,int i,int j,double q){
    if(j<0||q==0.)return true;
    if(q<0.){q=-q;std::swap(i,j);}
    Cell& f=x[i];
    if(f.n>=4||!std::isfinite(q))return false;
    f.edge[f.n++]={j,q};
    f.released+=q;
    return true;
}

static int transport(int N,double area,const int* ids,const std::vector<Cell>& x,
      const std::vector<V>& source,Mass* ledger,Trend& stats,bool reverse) {
    int m=x.size();
    std::vector<int> pending(m);
    std::vector<V> rhs(source),used(m),incoming(m);
    std::vector<int> order;
    order.reserve(m);
    for(int i=0;i<m;i++){
        for(int f=0;f<nf;f++){
            auto &h=ledger[f*N+ids[i]];
            double in=source[i][f];
            if(!(in>=0.)||!std::isfinite(in))return -11;
            rhs[i][f]+=h.kept;
            h.input+=in;
        }
        for(int e=0;e<x[i].n;e++)pending[x[i].edge[e].target]++;
    }
    for(int k=0;k<m;k++){
        int i=reverse?m-1-k:k;
        if(pending[i]==0)order.push_back(i);
    }
    // Process the acyclic region in exact causal order.
    for(size_t a=0;a<order.size();a++){
        int i=order[a];
        double B=x[i].denominator();
        used[i]=rhs[i];
        for(int k=0;k<x[i].n;k++){
            int e=reverse?x[i].n-1-k:k;
            int j=x[i].edge[e].target;
            double w=x[i].edge[e].flux/B;
            for(int f=0;f<nf;f++)rhs[j][f]+=w*used[i][f];
            if(--pending[j]==0)order.push_back(j);
        }
    }
    if((int)order.size()<m){
        std::vector<int> rest;
        for(int k=0;k<m;k++){
            int i=reverse?m-1-k:k;
            if(pending[i]>0)rest.push_back(i);
        }
        stats.cycle_steps++;
        stats.cycle_max=std::max(stats.cycle_max,double(rest.size()));
        std::vector<V> next(m);
        // Monotone series for the residual substochastic transition matrix.
        // Includes all downstream vertices of an oriented cycle.
        int iter=0;
        for(;;){
            for(int i:rest)next[i]=rhs[i];
            for(int i:rest)for(int e=0;e<x[i].n;e++){
                int j=x[i].edge[e].target;
                double w=x[i].edge[e].flux/x[i].denominator();
                for(int f=0;f<nf;f++)next[j][f]+=w*used[i][f];
            }
            bool done=true;
            for(int i:rest){
                for(int f=0;f<nf;f++){
                    double defect=fabs(next[i][f]-used[i][f]);
                    if(defect>1.e-12/area+1.e-13*next[i][f])done=false;
                }
                used[i]=next[i];
            }
            if(++iter>100000)return -12;
            if(done)break;
        }
        stats.iterations=std::max(stats.iterations,double(iter));
    }
    // Independent face loop for recorded local receipts and expenditures.
    for(int i=0;i<m;i++){
        for(int e=0;e<x[i].n;e++){
            int j=x[i].edge[e].target;
            double w=x[i].edge[e].flux/x[i].denominator();
            for(int f=0;f<nf;f++){
                double sent=w*used[i][f];
                auto &h=ledger[f*N+ids[i]];
                h.exported+=sent;
                incoming[j][f]+=sent;
                if(x[j].surface>x[i].surface){
                    h.climb+=sent;
                    h.lift+=sent*(x[j].surface-x[i].surface);
                }
            }
            stats.exchanges++;
        }
    }
    for(int i=0;i<m;i++){
        double B=x[i].denominator();
        for(int f=0;f<nf;f++){
            auto &h=ledger[f*N+ids[i]];
            double total=used[i][f];
            double have=h.kept+source[i][f]+incoming[i][f];
            h.received+=incoming[i][f];
            h.kept=B>0.?total*(x[i].liquid/B):0.;
            double melted=B>0.?total*(x[i].melt/B):0.;
            double calved=B>0.?total*(x[i].front/B):0.;
            double off=B>0.?0.:total;
            double sent=B>0.?total*(x[i].released/B):0.;
            h.melt+=melted;h.calve+=calved;h.dry+=off;
            double spent=h.kept+melted+calved+off+sent;
            double err=fabs(spent-have)*area;
            if(!std::isfinite(have+spent)||std::min({total,melted,calved,h.kept,off})<0.)return -13;
            if(err>1.e-8+1.e-10*area*std::max(have,spent))return -14;
            stats.peak_m3=std::max(stats.peak_m3,err);
            if(have>0.)stats.rows++;
        }
    }
    return 0;
}

static __attribute__((noinline)) int trace_step(
    int n,double dx,const int *indices,int m,const double *base,
    const int* east,const int* west,const int* north,const int* south,
    const double* H,const double* sr,const double* sk,const double* cv,
    const double* px,const double* py,const double* qx,const double* qy,
    int step,double dt,int mode,const double* source,Timing* window,Mass* ledger,Trend* stats){
    const int N=n*n;
    const double scale=dt/(dx*dx);
    std::vector<Cell> graph(mode?m:0);
    std::vector<V> add(mode?m:0);
    for(int i=0;i<m;i++){
        int k=indices[i];
        double e=east[i]<0?0.:px[k]*H[i]-qx[k]*H[east[i]];
        double w=west[i]<0?0.:px[k-1]*H[west[i]]-qx[k-1]*H[i];
        double u=north[i]<0?0.:py[k]*H[i]-qy[k]*H[north[i]];
        double l=south[i]<0?0.:py[k-n]*H[south[i]]-qy[k-n]*H[i];
        double square=0.;
        auto &t=window[k];
        if(H[i]>5.){
            double velocity=std::hypot(e+w,u+l)*.5/(dx*H[i]);
            square=velocity*velocity;
            if(mode==0){
                t.time+=dt;
                t.power+=dt*square;
                if(!t.first)t.first=step;
                t.last=step;
            }
        }
        if(mode==0)continue;
        Cell &a=graph[i];
        a.liquid=H[i];
        a.melt=H[i]*sk[i];
        a.front=H[i]*cv[i];
        a.surface=base[k]+.5*H[i];
        if(!connect(graph,i,east[i],scale*e)||!connect(graph,i,north[i],scale*u))return -15;
        add[i][0]=sr[i]; // ideal test particle at one unit per clean ice volume
        if(H[i]>5.){
            if(!(t.time>0.))return -16;
            add[i][1]=source[k]*(dt/t.time);
            add[i][2]=source[N+k]*(dt/t.time);
            add[i][3]=t.first==step?source[k]:0.;
            add[i][4]=t.last==step?source[k]:0.;
            if(t.power>0.)add[i][5]=source[k]*(dt*square/t.power);
        }
    }
    return mode?transport(N,dx*dx,indices,graph,add,ledger,*stats,mode==2):0;
}
}

// Known chain, drying cell and cyclic flow controls. No island fields.
extern "C" int test_passive(double* result,passive::Trend* profile){
    using namespace passive;
    int ids[3]={0,1,2};
    std::vector<V> q(3);
    q[0][0]=20.;
    for(int k=0;k<4;k++){
        std::vector<Mass> mass(3*nf);
        std::vector<Cell> graph(3);
        graph[0].liquid=5.;
        graph[1].liquid=2.;
        graph[1].melt=2.;
        graph[1].front=1.;
        graph[2].liquid=k==1?0.:5.;
        connect(graph,0,1,5.);
        connect(graph,1,2,5.);
        if(k>=2)connect(graph,2,0,5.);
        int status=transport(3,1.,ids,graph,q,mass.data(),profile[k],k==3);
        if(status<0)return status;
        for(int j=0;j<3;j++){
            auto r=mass[j];
            double values[]={r.kept,r.melt,r.calve,r.dry,r.received,r.exported};
            std::copy(values,values+6,result+18*k+6*j);
        }
    }
    return 0;
}

