// Kinematic support and conservative storage inversion.
#pragma once
#include "plane.hpp"
namespace join {
inline int side(const Edge& e,int i){return e.i==i?0:1;}
inline bool meets(const Edge& e){return e.f[0]+e.f[1]>=1.L;}
inline void advance(Domain& d,R dt){
    for(auto& a:d.node){
        a.born=a.v==0.L&&a.dv>0.L;
        a.speed=0.;
    }
    // Retain the fastest incident wave at each new vertex. A dry donor
    // never pays for a reach. No new internal state drives an earlier flux.
    for(auto& e:d.edge){
        if(!e.q&&e.bc!=3)continue;
        for(int i=0;i<2;i++){
            auto& a=d.node[i?e.j:e.i];
            auto& b=d.node[i?e.i:e.j];
            R signed_in=i?e.q:-e.q;
            if(a.born&&signed_in>0.L)
                a.speed=max(a.speed,b.u.norm()+2.L*std::sqrt(g*b.h));
            if(e.in[i]>0.L)a.speed=max(a.speed,e.wave[i]);
        }
    }
    for(auto& e:d.edge){
        for(int i=0;i<2;i++){
            auto& a=d.node[i?e.j:e.i];
            auto& b=d.node[i?e.i:e.j];
            e.upper[i]=0.;
            if(a.v==0.L&&!a.born)continue;
            auto t=(b.pos.p-a.pos.p)/e.len;
            R chi=max(a.speed,a.u.dot(t)+2.L*std::sqrt(g*a.h));
            R reach=min(1.L,e.f[i]+chi*dt/e.len);
            if(a.born&&(i?e.q:-e.q)>0.L){
                need(e.f[1-i]==1.L,"dry gap at interior admission");
                reach=1.L;
            }
            if(e.in[i]>0.L)reach=max(reach,e.aperture[i]);
            R rise=b.pos.z-a.pos.z;
            // Becoming wet at the opposite end cannot release an uphill
            // contact all at once. Its old pressure limit remains in force
            // until the traces have met.
            if(a.v>0.L&&!meets(e)&&(b.v>0.L||b.born)&&rise>0.L&&e.in[i]==0.L)
                reach=min(reach,max(e.f[i],a.h/rise));
            need(reach>0.L&&reach<=1.L,"invalid kinematic advance");
            e.upper[i]=reach;
        }
    }
}
inline void limit(Edge& e,const vector<Node>& nodes){
    for(int j=0;j<2;j++){
        e.f[j]=e.upper[j];
        e.trim[j]=false;
        if(!e.hydro[j])continue;
        const auto& a=nodes[j?e.j:e.i];
        const auto& b=nodes[j?e.i:e.j];
        R z=b.pos.z-a.pos.z;
        if(z*e.f[j]>a.h){
            e.f[j]=a.h/z;
            e.trim[j]=true;
        }
    }
}
inline Reach read(const Triangle& t,const vector<Edge>& edges){
    Reach d;
    for(int i=0;i<3;i++){
        int j=(i+1)%3;
        auto& e=edges[t.e[i]];
        int a=side(e,t.v[i]);
        d.f[i][j]=e.f[a];d.f[j][i]=e.f[1-a];
    }
    return d;
}
template<bool variable> inline void distribute(Triangle& t,vector<Node>& nodes,const vector<Edge>& edges){
    Reach d=read(t,edges);
    const auto& f=d.f;
    for(int i=0;i<3;i++){
        auto& a=nodes[t.v[i]];
        t.w[i]=d.weight(i)*(t.area/3.L);
        if constexpr(!variable)a.fixed+=t.w[i];
        else{
            a.w+=t.w[i];
            int j=(i+1)%3,k=(i+2)%3;
            const auto& b=edges[t.e[i]];
            const auto& c=edges[t.e[k]];
            if(b.trim[side(b,t.v[i])])
                a.dw+=(t.area/3.L)*f[i][j]*(f[i][k]-.5L*d.joint(i,k)*f[k][j]);
            if(c.trim[side(c,t.v[i])])
                a.dw+=(t.area/3.L)*f[i][k]*(f[i][j]-.5L*d.joint(i,j)*f[j][k]);
        }
    }
}
inline void Domain::storage(bool initial){
    active.clear();partial.clear();bank.clear();
    for(int i=0;i<int(node.size());i++){
        auto& a=node[i];a.fixed=0.;
        if(initial){
            need(a.h>=0.L&&std::isfinite(a.h),"invalid initial depth");
            need(a.h>0.L||!a.u.sq(),"momentum in dry initial state");
        }else{
            need(a.v>=0.L&&std::isfinite(a.v),"negative or nonfinite volume");
            if(!a.v){
                need(!a.m.sq()&&!a.born,"dry impulse or underflow");
                a.h=0.;a.u={};
            }else{
                if(!a.h){
                    R mean=a.v/a.area;
                    a.h=max(mean,std::cbrt(mean*a.span*a.span));
                    need(a.h>0.L,"underflow at front");
                }
                a.u=a.m/a.v;
                need(std::isfinite(a.u.sq()),"nonfinite velocity");
            }
        }
        if(a.h>0.L)active.push_back(i);
    }
    for(int i=0;i<int(edge.size());i++){
        auto& e=edge[i];e.dual={};
        for(int j=0;j<2;j++){
            auto& a=node[j?e.j:e.i];auto& b=node[j?e.i:e.j];
            if(initial)e.upper[j]=a.h>0.L?1.L:0.L;
            e.hydro[j]=a.h>0.L&&b.h==0.L&&b.pos.z>a.pos.z;
        }
        limit(e,node);
        if(e.hydro[0]||e.hydro[1])bank.push_back(i);
    }
    for(int i=0;i<int(tri.size());i++){
        auto& t=tri[i];
        bool any=false,shore=false;
        for(int k:t.v)any|=node[k].h>0.L;
        if(!any){
            t.w[0]=t.w[1]=t.w[2]=0.L;
            t.cover=t.volume=t.potential=0.L;
            continue;
        }
        t.cover=1.;
        for(int k:t.e)shore|=edge[k].hydro[0]||edge[k].hydro[1];
        if(shore)partial.push_back(i);
        else distribute<false>(t,node,edge);
    }
    auto weights=[&](){
        for(int k:active){auto& a=node[k];a.w=a.fixed;a.dw=0.;}
        for(int k:bank)limit(edge[k],node);
        for(int j:partial)distribute<true>(tri[j],node,edge);
    };
    if(!initial){
        int it=0;
        for(;;){
            weights();
            R error=0.;
            for(int k:active){
                auto& a=node[k];
                need(a.w>0.L&&a.dw>=0.L,"unsupported active vertex");
                R r=abs(a.w*a.h-a.v);
                error=max(error,r/a.v);
                if(r>2.e-14L*a.v){
                    a.h=(a.v+a.dw*a.h)/(a.w+a.dw);
                    need(a.h>0.L&&std::isfinite(a.h),"inverse height");
                }
            }
            it++;
            if(error<=1.e-12L)break;
            need(it<100,"storage iteration limit");
        }
        book[Iterations]+=it;book.high(MaxIterations,it);
    }
    weights();
    for(auto& a:node){
        if(initial){a.v=a.h*a.w;a.m=a.u*a.v;}
        else if(a.v){
            R error=abs(a.h*a.w-a.v);
            book.high(StorageAbsolute,error);
            book.high(StorageResidual,error/a.v);
            need(error<=2.e-12L*a.v,"unresolved storage");
        }
    }
    for(auto& t:tri){
        if(!t.cover)continue;
        R h[3],z[3];t.volume=0.;
        for(int i=0;i<3;i++){
            auto& a=node[t.v[i]];
            h[i]=a.h;z[i]=a.pos.z;
            t.volume+=a.h*t.w[i];
        }
        auto s=surface(read(t,edge),h,z);
        need(s.covered>0.L&&s.covered<=1.L+1.e-15L,"invalid wet area");
        t.cover=s.covered;t.potential=t.area*s.potential;
        for(int r=0;r<3;r++)edge[t.e[r]].dual+=t.dual[r]*t.cover;
    }
}
inline Vec triangle_momentum(const Triangle& t,const vector<Node>& nodes){
    Vec v{};
    for(int k=0;k<3;k++){
        const auto& a=nodes[t.v[k]];
        v+=a.u*(a.h*t.w[k]);
    }
    return v;
}
struct Line {R length{},area{},pressure{},flux{};Vec momentum{};};
inline Line section(const Edge& e,const Node& a,const Node& b){
    Line q;
    if(!a.h&&!b.h)return q;
    auto part=[&](R w,R h,R k,Vec u,Vec v){
        if(w<=0.L)return;
        R L=w*e.len;
        R x=u.dot(e.n),y=v.dot(e.n);
        q.length+=L;
        q.area+=.5L*L*(h+k);
        q.flux+=L*((2.L*h+k)*x+(h+2.L*k)*y)/6.L;
        q.pressure+=g*L*(h*h+h*k+k*k)/6.L;
        q.momentum+=(u*(h*x)+v*(k*y)+(u+v)*(.5L*(h+k)*(x+y)))*(L/6.L);
    };
    R x=e.f[0],y=e.f[1];
    if(x+y<=1.L){
        part(x,a.h,0.L,a.u,a.u);
        part(y,0.L,b.h,b.u,b.u);
    }else{
        R overlap=x+y-1.L;
        R h=a.h*(overlap/x),k=b.h*(overlap/y);
        part(1.L-y,a.h,h,a.u,a.u);
        part(overlap,h,k,a.u,b.u);
        part(1.L-x,k,b.h,b.u,b.u);
    }
    q.momentum+=e.n*q.pressure;
    return q;
}
}
