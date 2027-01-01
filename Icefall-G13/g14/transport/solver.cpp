#include <cstdio>
#include "supply.hpp"
#include "block.hpp"
using namespace mobile;

static thread_local char failure[300];
extern "C" const char* drainage_error(){return failure;}

template<class F> static int attempt(const F& run){
    try{run();return 0;}
    catch(const std::exception& e){
        std::snprintf(failure,sizeof(failure),"%s",e.what());
        return 1;
    }
}

static void parameters(Book book,const Params& p){
    need(p.dt>0.&&p.rough>=0.&&p.efficiency>=0.&&p.efficiency<=1.&&p.fall>=0.,
         "inadmissible step or material");
    book[MinCover]=std::numeric_limits<double>::infinity();
}

extern "C" int advance(int np,int nt,int ne,const Point* x,const int* tri,const int* conn,
                       const double* config,int steps,int reverse,int permeable,int simultaneous,Real* carry,
                       Real* state,Real* columns,Real* edges,Real* records,Real* timeline){
    return attempt([&](){
        static_assert(sizeof(Point)==sizeof(double)*4);
        Params p{config[0],config[1],config[2],config[3],config[4],config[5],config[6],reverse};
        Book book{records};
        parameters(book,p);
        vector<Cell> cells(nt);
        vector<Face> faces(ne);
        Donor donor{{},*carry};
        Block block(nt,ne);
        for(int i=0;i<nt;i++){
            Cell& c=cells[i];
            c.p=state+i*nState;c.col=columns+i*nColumn;
            auto a=tri+3*i;
            c.col[MinStock]=std::numeric_limits<double>::infinity();
            for(int j=0;j<3;j++)need(a[j]>=0&&a[j]<np,"unknown corner");
            c.b.area=.5*cross(x[a[1]].xy-x[a[0]].xy,x[a[2]].xy-x[a[0]].xy);
            need(c.b.area>0.,"wrong winding");
            for(int j=0;j<3;j++){
                c.start[j]=Real(c.b.area)*x[a[j]].solid/6.;
                c.base[j]=x[a[j]].z;
            }
            c.ground(book);
            c.refresh(book);
            book[InitialW]+=c.pw;book[InitialS]+=c.ps;
            book[InitialK]+=c.ke;book[InitialB]+=c.pb;
        }
        for(int k=0;k<ne;k++){
            auto q=conn+7*k;
            Face& e=faces[k];
            e={q[0],q[1],q[2],q[3],q[4],q[5],q[6],{},0.};
            need(e.i>=0&&e.i<nt&&e.j>=-1&&e.j<nt&&e.j!=e.i,"invalid adjacent cell");
            need(e.a>=0&&e.a<3&&(e.a+1)%3==e.b,"wrong edge");
            need((e.j<0&&e.mode>=1&&e.mode<=3)||
                 (e.j>=0&&e.mode==0&&e.d>=0&&e.d<3&&(e.d+1)%3==e.c),"invalid edge mode");
            auto a=tri+3*e.i;
            auto delta=x[a[e.b]].xy-x[a[e.a]].xy;
            e.L=length(delta);e.n=(-1./e.L)*turn(delta);
            if(e.mode==3)donor.append(cells[e.i],e,edges+k*nLedger);
        }
        for(int tick=0;tick<steps;tick++){
            double t=(tick+1)*p.dt;
            for(auto& c:cells)if(c.m)material(c,book,p,.5*p.dt);
            if(p.supply>0.)donor.feed(book,p,t);
            bool together=simultaneous&&block.solve(cells,faces,edges,book,p.dt);
            bool back=(tick+reverse)%2;
            for(int ix=0;ix<ne;ix++){
                const int k=back?ne-1-ix:ix;
                if(together&&block.used[k])continue;
                const auto& e=faces[k];
                Real* row=edges+k*nLedger;
                if(e.j>=0)pair(cells[e.i],cells[e.j],e,row,book,p.dt);
                else if(e.mode!=3||p.supply<=0.||permeable)
                    boundary(cells[e.i],e,row,book,p.dt,t);
            }
            Real thick=0.;
            for(auto& c:cells)if(c.m){
                material(c,book,p,.5*p.dt);
                c.col[WetSeconds]+=p.dt;
                c.col[AreaSeconds]+=p.dt*c.wet.area;
                c.col[LoadSeconds]+=p.dt*(c[Sand]+c[Granule]);
                book[VolumeTime]+=c[V]*p.dt;
                book[WetAreaTime]+=p.dt*c.wet.area;
                book[LoadTime]+=(c[Sand]+c[Granule])*p.dt;
                if(c[Sand]+c[Granule]>.01*c[V])thick+=c[V];
            }
            if(thick){
                book[WaterThick]+=p.dt*thick;
                book[TimeThick]+=p.dt;
                if(!book[FirstThick])book[FirstThick]=t;
                book.peak(MaxThickVolume,thick);
            }
            for(int j=0;j<4;j++){
                timeline[4*tick+j]=book[TrialV+j];
                book[TrialV+j]=0.;
            }
            book[Steps]++;
        }
        *carry=donor.carry;
        book[MaximumSpeed]=std::sqrt(book[MaximumSpeed]);
        for(Cell& c:cells){
            c.observe();
            book[FinalW]+=c.pw;book[FinalS]+=c.ps;
            book[FinalK]+=c.ke;book[FinalB]+=c.pb;
        }
    });
}

// Independent observers use these kernels outside the integration loop.
extern "C" int column_test(int n,const double* input,double* output){
    return attempt([&](){
        for(int i=0;i<n;i++){
            auto x=input+5*i;
            Floor b{};
            b.area=x[0];
            for(int k=0;k<3;k++)b.z[k]=x[k+1];
            b.update();
            double h=x[4]-b.a;
            auto w=b.wet(h);
            auto y=output+i*7;
            y[0]=w.v;y[1]=w.area;y[2]=w.j;y[3]=b.level(w.v).elevation();
            auto z=b.shares(h);for(int k=0;k<3;k++)y[k+4]=z[k];
        }
    });
}
extern "C" int face_test(int n,const double* input,double* output){
    return attempt([&](){
        for(int i=0;i<n;i++){
            auto x=input+7*i;
            Head E{x[5],0.},L{x[6],0.};
            Crest crest(x[0],x[1],x[2],x[3],x[4]);
            auto wet=crest.at(E);
            auto f=incoming(x[0],x[1],x[4],E,L);
            auto y=output+10*i;
            y[0]=wet.A;y[1]=wet.P;y[2]=wet.wet;y[3]=wet.depth;
            y[4]=f.q;y[5]=f.imp;y[6]=f.moment;y[7]=f.w;
            y[8]=f.dq;y[9]=f.dl;
        }
    });
}
