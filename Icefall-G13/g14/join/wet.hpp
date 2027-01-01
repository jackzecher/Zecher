// Wet support belongs to the native planes. A dry high corner contributes
// a line of zero depth. No water is assigned to that corner.
#pragma once
#include "state.hpp"
namespace join {
inline double fraction(const Node& a,const Node& b){
    double rise=b.pos.z-a.pos.z;
    return rise>a.h?a.h/rise:1.;
}
inline double potential(double area,double h,double u,double v,double a,double b,double c){
    double t=h+u+v;
    return (area/12.)*(t*(a+b+c)+h*a+u*b+v*c+.5*(t*t+h*h+u*u+v*v));
}
template<bool finish> inline void fringe(Triangle& t,vector<Node>& n){
    int l=0,r=0,count=0;
    for(int k=0;k<3;k++)if(n[t.v[k]].h>0.){l=k;count++;}
    else r=k;
    need(count==1||count==2,"invalid wet fringe");
    int p=count==1?l:r;
    int q=(p+1)%3,s=(p+2)%3;
    auto& a=n[t.v[p]];
    auto& b=n[t.v[q]];
    auto& c=n[t.v[s]];
    double A=t.area/3.;
    if(count==1){
        double u=fraction(a,b),v=fraction(a,c);
        double w=A*u*v;
        a.w+=w;
        a.dw+=w*((u<1.)+(v<1.));
        if constexpr(finish){
            t.cover=u*v;
            t.w[p]=w;t.w[q]=t.w[s]=0.;
            double x=a.pos.z+u*(b.pos.z-a.pos.z);
            double y=a.pos.z+v*(c.pos.z-a.pos.z);
            t.potential=potential(t.area*t.cover,a.h,0.,0.,a.pos.z,x,y);
        }
    }else{
        double u=fraction(b,a),v=fraction(c,a);
        double wb=A*(u+.5*v*(1.-u));
        double wc=A*(v+.5*u*(1.-v));
        b.w+=wb;c.w+=wc;
        if(u<1.)b.dw+=A*u*(1.-.5*v);
        if(v<1.)c.dw+=A*v*(1.-.5*u);
        if constexpr(finish){
            t.cover=u+v*(1.-u);
            t.w[p]=0.;t.w[q]=wb;t.w[s]=wc;
            double x=b.pos.z+u*(a.pos.z-b.pos.z);
            double y=c.pos.z+v*(a.pos.z-c.pos.z);
            // Mean potential of the two diagonal choices, kept distinct
            // from the potential of a bilinear interpolation.
            t.potential=.5*(potential(t.area*u,b.h,c.h,0.,b.pos.z,c.pos.z,x)
                        +potential(t.area*v*(1.-u),c.h,0.,0.,c.pos.z,x,y)
                        +potential(t.area*v,b.h,c.h,0.,b.pos.z,c.pos.z,y)
                        +potential(t.area*u*(1.-v),b.h,0.,0.,b.pos.z,x,y));
        }
    }
}
inline void Domain::storage(bool initial){
    active.clear();partial.clear();
    for(int i=0;i<int(node.size());i++){
        auto& a=node[i];a.fixed=0.;
        if(initial){
            need(a.h>=0.&&std::isfinite(a.h),"initial depth");
            need(a.h>0.||!a.u.sq(),"momentum in dry initial state");
        }else{
            need(a.v>=0.&&std::isfinite(a.v),"negative or nonfinite volume");
            if(!a.v){
                need(!a.m.sq(),"dry impulse");
                a.h=0.;a.u={};
            }else{
                if(!a.h){
                    double mean=a.v/a.area;
                    a.h=max(mean,std::cbrt(mean*a.span*a.span));
                    need(a.h>0.,"underflow at front");
                }
                a.u=a.m/a.v;
                need(std::isfinite(a.u.sq()),"nonfinite velocity");
            }
        }
        if(a.h>0.)active.push_back(i);
    }
    for(int i=0;i<int(tri.size());i++){
        auto& t=tri[i];
        int wet=0;
        for(int k:t.v)wet+=node[k].h>0.;
        if(wet==3){
            for(int k:t.v)node[k].fixed+=t.area/3.;
            t.cover=1.;
        }else if(wet)partial.push_back(i);
        else{
            t.w[0]=t.w[1]=t.w[2]=0.;
            t.cover=0.;t.potential=0.;
        }
    }
    // Diagonal Newton. Each derivative is nonnegative. Write in positive
    // form so that near-empty volumes are retained without a depth floor.
    int it=0;
    if(!initial){
        for(;;){
            for(int k:active){auto& a=node[k];a.w=a.fixed;a.dw=0.;}
            for(int j:partial)fringe<false>(tri[j],node);
            double error=0.;
            for(int k:active){
                auto& a=node[k];
                double r=abs(a.w*a.h-a.v);
                error=max(error,r/a.v);
                if(r>2.e-14*a.v){
                    a.h=(a.v+a.dw*a.h)/(a.w+a.dw);
                    need(a.h>0.&&std::isfinite(a.h),"inverse height");
                }
            }
            it++;
            if(error<=1.e-12)break;
            need(it<100,"storage iteration limit");
        }
        book[Iterations]+=it;book.high(MaxIterations,it);
    }
    for(auto& a:node){a.w=a.fixed;a.dw=0.;}
    for(int j:partial)fringe<true>(tri[j],node);
    for(auto& a:node){
        if(initial){a.v=a.h*a.w;a.m=a.u*a.v;}
        else if(a.v){
            double error=abs(a.h*a.w-a.v);
            book.high(StorageAbsolute,error);
            book.high(StorageResidual,error/a.v);
            need(error<=2.e-12*a.v,"unresolved storage");
        }
    }
    for(auto& e:edge)e.dual={};
    for(auto& t:tri){
        t.volume=0.;
        if(!t.cover)continue;
        auto& a=node[t.v[0]];
        auto& b=node[t.v[1]];
        auto& c=node[t.v[2]];
        if(a.h>0.&&b.h>0.&&c.h>0.){
            for(double& w:t.w)w=t.area/3.;
            t.potential=potential(t.area,a.h,b.h,c.h,a.pos.z,b.pos.z,c.pos.z);
        }
        for(int r=0;r<3;r++){
            t.volume+=t.w[r]*node[t.v[r]].h;
            edge[t.e[r]].dual+=t.dual[r]*t.cover;
        }
    }
}
inline Vec triangle_momentum(const Triangle& t,const vector<Node>& nodes){
    Vec v{};
    for(int r=0;r<3;r++){
        const auto& a=nodes[t.v[r]];
        v+=a.u*(a.h*t.w[r]);
    }
    return v;
}
struct Line {
    double length{},area{},pressure{},flux{};
    Vec momentum{};
};
inline Line section(const Edge& e,const Node& a,const Node& b){
    // Depth and normal velocity are linear on a wetted segment. A dry
    // endpoint takes the velocity limit from the wet endpoint.
    if(a.h==0.&&b.h==0.)return {};
    double L=e.len*(a.h==0.?fraction(b,a):b.h==0.?fraction(a,b):1.);
    Vec u=a.h?a.u:b.u,v=b.h?b.u:a.u;
    double left=u.dot(e.n),right=v.dot(e.n);
    double q=L*((2.*a.h+b.h)*left+(a.h+2.*b.h)*right)/6.;
    double pressure=g*L*(a.h*a.h+a.h*b.h+b.h*b.h)/6.;
    Vec impulse=(u*(a.h*left)+v*(b.h*right)+(u+v)*(.5*(a.h+b.h)*(left+right)))*(L/6.);
    return {L,.5*L*(a.h+b.h),pressure,q,impulse+e.n*pressure};
}
}
