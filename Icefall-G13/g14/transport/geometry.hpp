// Exact volume, pressure and wetted-area integrals on an affine bed.
// Heights at wet fronts are stored relative to the lowest triangle corner.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace mobile {
using std::min;
using std::max;
using std::array;
using std::vector;
using Real=long double;
using std::abs;
inline void need(bool ok,const char* message){
    if(!ok)throw std::runtime_error(message);
}
constexpr double g=9.80665;
constexpr double s=2.65; // mass of a solid volume in water-density units
constexpr double viscosity=1.e-6;
struct V2 { double x,y; };
inline V2 operator+(V2 a,V2 b){return {a.x+b.x,a.y+b.y};}
inline V2 operator-(V2 a,V2 b){return {a.x-b.x,a.y-b.y};}
inline V2 operator*(double k,V2 v){return {k*v.x,k*v.y};}
inline V2 operator/(V2 a,double b){return {a.x/b,a.y/b};}
inline double dot(V2 a,V2 b){return a.x*b.x+a.y*b.y;}
inline double cross(V2 a,V2 b){return a.x*b.y-a.y*b.x;}
inline double length(V2 a){return std::hypot(a.x,a.y);}
inline double sq(V2 a){return dot(a,a);}
inline V2 turn(V2 a){return {-a.y,a.x};}
struct Point { V2 xy; double z,solid; };
struct Head {
    double base,h;
    double elevation()const{return base+h;}
    double depth(double z)const{return (base-z)+h;}
    double operator-(Head other)const{return (base-other.base)+(h-other.h);}
};
struct Wet {double v,area,j;}; // J = integral of half the squared depth
struct Floor {
    double area,z[3];
    int lo,mid,top;
    double a,b,c,mean,var,split,full;
    // a is the minimum absolute height. b,c are the next two rises above a.
    void update(){
        lo=0;mid=1;top=2;
        if(z[lo]>z[mid])std::swap(lo,mid);
        if(z[mid]>z[top])std::swap(mid,top);
        if(z[lo]>z[mid])std::swap(lo,mid);
        a=z[lo];b=z[mid]-a;c=z[top]-a;
        mean=(b+c)/3.;
        var=(b*b+c*c+(c-b)*(c-b))/36.;
        split=c>0.?area*b*b/(3.*c):0.;
        full=area*(c+(c-b))/3.;
    }
    Wet wet(double h)const{
        if(h<=0.)return {};
        if(h>=c)return {area*(h-mean),area,.5*area*((h-mean)*(h-mean)+var)};
        if(h<=b){
            double w=area*(h/b)*(h/c);
            return {w*h/3.,w,w*h*h/12.};
        }
        double x=h-b,k=area/c,r=x/(c-b);
        return {k*(b*b/3.+x*(b+x*(1.-r/3.))),
                k*(b+x*(2.-r)),
                k*(b*b*b/12.+x*(b*b/3.+x*(b/2.+x*(1./3.-r/12.))))};
    }
    Head level(double v)const{
        if(v==0.)return {a,0.};
        if(v>=full)return {a,mean+v/area};
        if(v<=split)return {a,std::cbrt(v*(3.*b*c/area))};
        double y=(v-split)*c/area;
        double x=2.*y/(b+std::sqrt(b*b+8.*y/3.));
        for(int k=0;k<9;k++){
            double r=x/(c-b);
            double dx=(x*(b+x*(1.-r/3.))-y)/(b+x*(2.-r));
            x-=dx;
            if(abs(dx)<2.e-15*x)break;
        }
        return {a,b+x};
    }
    // Areal mean of each barycentric shape function over the wet part.
    array<double,3> shares(double h)const{
        array<double,3> w{};
        if(h<=0.)return w;
        if(h>=c)return {1./3.,1./3.,1./3.};
        if(h<=b){
            w[mid]=(h/b)/3.;w[top]=(h/c)/3.;
            w[lo]=1.-w[mid]-w[top];
            return w;
        }
        // Split the wet quadrilateral (lo,mid,mid-top,lo-top) at lo.
        double x=(h-b)/(c-b), y=h/c;
        double A=x,B=(1.-x)*y;
        double inv=1./(3.*(A+B));
        w[lo]=inv*(A+B*(2.-y));
        w[mid]=inv*(A*(2.-x)+B*(1.-x));
        w[top]=inv*(A*x+B*(x+y));
        return w;
    }
    // Integral of a product of two linear functions on the whole triangle.
    Real product(const double *a,const double *b)const{
        Real u=0.,v=0.,q=0.;
        for(int k=0;k<3;k++){u+=a[k];v+=b[k];q+=Real(a[k])*b[k];}
        return (u*v+q)*area/12.;
    }
};
struct EdgeWater {
    double A=0.,P=0.,wet=0.,depth=0.;
    // Integrated cross section, pressure / water density, wet length, deepest point.
};
struct Bar {
    double lo,hi,len;
    void measure(Head h,EdgeWater& r)const{
        const double a=h.depth(lo);
        if(a<=0.)return;
        double b=h.depth(hi),w=len;
        if(b<0.){w*=a/(hi-lo);b=0.;}
        r.A+=w*.5*(a+b);
        r.P+=g*w*(a*a+a*b+b*b)/6.;
        r.wet+=w;r.depth=max(r.depth,a);
    }
};
struct Crest {
    int n=0;
    Bar bar[2];
    void add(double a,double b,double l){
        if(l>0.)bar[n++]={min(a,b),max(a,b),l};
    }
    Crest(double a,double b,double l){add(a,b,l);}
    Crest(double a,double b,double c,double d,double l){
        // Only the portion above both beds participates in transmission.
        double first=a-c,last=b-d;
        if((first<0.&&last>0.)||(first>0.&&last<0.)){
            double t=first/(first-last),z=a+t*(b-a);
            add(max(a,c),z,l*t);
            add(z,max(b,d),l*(1.-t));
        }else add(max(a,c),max(b,d),l);
    }
    EdgeWater at(Head h)const{
        EdgeWater q{};
        for(int j=0;j<n;j++)bar[j].measure(h,q);
        return q;
    }
};
struct Face {
    int i,j,mode,a,b,c,d;
    V2 n;
    double L;
    // a,b index corners of the first triangle. c,d index the same two
    // positions in the neighbour, in the original endpoint order.
    Crest crest(const Floor &l,const Floor &r)const{
        return Crest(l.z[a],l.z[b],r.z[c],r.z[d],L);
    }
    Bar edge(const Floor &l)const{return {min(l.z[a],l.z[b]),max(l.z[a],l.z[b]),L};}
};
}
