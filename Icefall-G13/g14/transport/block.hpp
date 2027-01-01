// Simultaneous backward equations on connected, resolved, wet faces.
// The pair integrator remains available at wetting and drying fronts.
#pragma once
#include "exchange.hpp"
namespace mobile {
struct Prediction {
    double v,water,mass,fraction[2],dv,dm,out,cfl,speed;
    V2 u,du;
    Head H;
    int active;
};
struct Link {
    int k;
    Crest crest;
    double c,q,half,visc,pressure,hydro,mix;
    V2 adv;
};
struct Block {
    vector<Prediction> app;
    vector<Link> links;
    vector<unsigned char> used;
    vector<int> active;
    Block(int cells,int faces):app(cells),used(faces){}
    bool solve(vector<Cell>& cells,const vector<Face>& faces,Real* edges,Book book,double dt){
        links.clear();active.clear();
        std::fill(used.begin(),used.end(),0);
        for(int i=0;i<int(cells.size());i++){
            app[i].cfl=0.;app[i].active=0;
        }
        // Face-specific stability estimates use the current hydraulic
        // areas and storage gradients. There is no depth tolerance.
        for(int k=0;k<int(faces.size());k++){
            auto& e=faces[k];
            if(e.j<0)continue;
            auto& l=cells[e.i];auto& r=cells[e.j];
            if(!l.m||!r.m)continue;
            auto crest=e.crest(l.b,r.b);
            auto a=crest.at(l.level),b=crest.at(r.level);
            if(!(a.A>0.&&b.A>0.))continue;
            double c=std::sqrt(g*max(a.depth,b.depth));
            double normal=max(abs(dot(l.u,e.n)),abs(dot(r.u,e.n)));
            double speed=max(c+normal,3.*normal);
            double open=max(a.A,b.A),width=max(a.wet,b.wet);
            double cl=dt*speed*max(width/l.wet.area,open/double(l[V]));
            double cr=dt*speed*max(width/r.wet.area,open/double(r[V]));
            if(max(cl,cr)>1.5)continue;
            app[e.i].cfl+=cl;
            app[e.j].cfl+=cr;
            links.push_back({k,crest,c,0.,0.,0.,0.,0.,0.,{}});
        }
        int count=0;
        double maximum=0.;
        for(int k=0;k<int(links.size());k++){
            auto& e=faces[links[k].k];
            double rate=max(app[e.i].cfl,app[e.j].cfl);
            if(rate>1.5)continue;
            maximum=max(maximum,rate);
            for(int i:{e.i,e.j}){
                if(app[i].active)continue;
                app[i].active=1;
                active.push_back(i);
                auto& a=app[i];auto& c=cells[i];
                a.H=c.level;a.u=c.u;
                a.v=a.water=double(c[V]);
                a.mass=double(c.m);
                a.fraction[0]=double(c[Sand]/c[V]);a.fraction[1]=double(c[Granule]/c[V]);
                a.speed=std::sqrt(g*c.level.h)+length(c.u);
            }
            if(count!=k)links[count]=links[k];
            ++count;
        }
        if(!count)return false;
        links.erase(links.begin()+count,links.end());
        double relax=1./(1.+.75*maximum);
        for(int it=0;it<96;it++){
            book[BlockIterations]+=count;
            for(int i:active){
                auto& a=app[i];a.dv=a.dm=a.out=0.;a.du={};
            }
            for(auto& f:links){
                const auto& e=faces[f.k];
                auto& l=app[e.i];auto& r=app[e.j];
                auto A=f.crest.at(l.H),B=f.crest.at(r.H);
                double ul=dot(l.u,e.n),ur=dot(r.u,e.n),u=.5*(ul+ur);
                double q=dt*((u>0.?A.A:B.A)*u+.5*f.c*(A.A-B.A));
                auto& d=q>0.?l:r;
                double dm=q*(d.mass/d.water);
                double eta=.5*dt*f.c*min(A.A,B.A);
                f.q=q;f.half=.5*dt*(A.P-B.P);f.visc=eta*(ul-ur);
                f.pressure=.5*dt*(A.P+B.P);
                f.adv=dm*d.u;
                f.hydro=q*(l.H-r.H)-2.*f.half*u/g;
                f.mix=abs(dm)*sq(l.u-r.u)/(2.*g);
                d.out+=abs(q);
                l.dv-=q;r.dv+=q;l.dm-=dm;r.dm+=dm;
                l.du=l.du+((f.half-f.visc)*e.n-f.adv);
                r.du=r.du+((f.half+f.visc)*e.n+f.adv);
            }
            double norm=0.;
            for(int i:active){
                auto& a=app[i];auto& c=cells[i];
                if(a.out>=a.water||!std::isfinite(a.dv+a.dm+a.du.x+a.du.y)){
                    book[BlockRetry]+=count;
                    return false;
                }
                double dv=a.water+a.dv-a.v;
                V2 du=(a.mass*c.u+a.du)/(a.mass+a.dm)-a.u;
                norm=max(norm,max(abs(dv)/a.water,(abs(du.x)+abs(du.y))/a.speed));
                a.v+=relax*dv;
                a.u=a.u+relax*du;
                a.H=c.b.level(a.v);
            }
            if(norm<=2.e-12){
                book.peak(BlockTolerance,norm);
                commit(cells,faces,edges,book);
                return true;
            }
        }
        book[BlockRetry]+=count;
        return false;
    }
    void commit(vector<Cell>& cells,const vector<Face>& faces,Real* edges,Book book){
        book[BlockFaces]+=links.size();
        for(auto& f:links){
            const auto& e=faces[f.k];
            auto& l=cells[e.i];auto& r=cells[e.j];
            auto& d=app[f.q>0.?e.i:e.j];
            auto row=edges+f.k*nLedger;
            used[f.k]=1;
            for(int j=0;j<3;j++){
                Real transfer=j?Real(f.q)*d.fraction[j-1]:f.q;
                l[j]-=transfer;r[j]+=transfer;
                row[(f.q>0.?SendV:ReturnV)+j]+=abs(transfer);
            }
            for(int j=0;j<2;j++){
                Real n=j?e.n.y:e.n.x,v=j?f.adv.y:f.adv.x;
                l[Mx+j]+=(f.half-f.visc)*n-v;
                r[Mx+j]+=(f.half+f.visc)*n+v;
                row[FluxX+j]+=v+(f.pressure+f.visc)*n;
            }
            row[BedL]+=f.pressure+f.half;
            row[BedR]+=f.pressure-f.half;
            book.minimum(MinHydro,f.hydro);
            book[PairGravity]+=f.hydro;
            book[PairViscosity]+=f.visc*dot(app[e.i].u-app[e.j].u,e.n)/g;
            book[PairMix]+=f.mix;
            row[PeakStep]=max(row[PeakStep],Real(max(abs(l.b.z[e.a]-r.b.z[e.c]),
                                                     abs(l.b.z[e.b]-r.b.z[e.d]))));
            auto x=f.crest.at(app[e.i].H),y=f.crest.at(app[e.j].H);
            row[PeakGap]=max(row[PeakGap],Real(abs(x.depth-y.depth)));
        }
        for(int i:active){
            auto& c=cells[i];
            Real pw=c.pw,ps=c.ps,m=c.m;
            auto u=c.u;
            c.refresh(book);
            book[BackwardP]+=pw-c.pw+(Real(c.level.base)+c.level.h)*app[i].dv;
            book[BackwardK]+=m*sq(c.u-u)/(2.*g);
            book[MoveS]+=c.ps-ps;
            book.peak(MaxLocalRatio,app[i].out/app[i].water);
        }
    }
};
}
