// Horizontal-storage experiment over planar triangles. SI units. No wet mask.
// One exchange solves a scalar volume balance. Each transfer is used on both
// sides. Only the edge geometry and the two storage curves enter the solve.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>
using std::array;
using std::vector;
using std::max;
using std::min;
using std::sqrt;
using std::abs;
static constexpr double G=9.80665;
void verify(bool ok,const char*message){if(!ok)throw std::runtime_error(message);}
struct P {double x,y,z;};
P operator+(P a,P b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
P operator-(P a,P b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
P operator*(double k,P a){return {k*a.x,k*a.y,k*a.z};}
double dot(P a,P b){return a.x*b.x+a.y*b.y;}
double len(P a){return sqrt(dot(a,a));}
double twice(P a,P b,P c){return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);}
double sq(double x){return x*x;}

struct Column {double v,wet,j;}; // volume, wet plan area, integral of depth^2/2
struct Floor {
    P a,b,c;
    double area,t,d,r,mean,var,split,full;
    Floor(P a,P b,P c):a(a),b(b),c(c){
        double cross=twice(a,b,c);
        verify(cross>0.,"invalid floor");
        area=.5*cross;
        if(this->b.z<this->a.z)std::swap(this->b,this->a);
        if(this->c.z<this->b.z)std::swap(this->c,this->b);
        if(this->b.z<this->a.z)std::swap(this->b,this->a);
        t=this->b.z-this->a.z; d=this->c.z-this->b.z; r=this->c.z-this->a.z;
        mean=this->a.z+(r+t)/3.;
        var=(t*t+d*d+r*r)/36.;
        split=r>0.?area*t*t/(3.*r):0.;
        full=area*(d+r)/3.;
    }
    Column column(double h)const{
        if(h<=a.z)return {};
        if(h>=c.z)return {area*(h-mean),area,.5*area*(sq(h-mean)+var)};
        if(h<=b.z){
            double x=h-a.z,w=area*x*x/(t*r);
            return {w*x/3., w, w*x*x/12.};
        }
        // Expand about b. Avoid subtraction of two nearly full dry volumes.
        double x=h-b.z,k=area/r;
        double v=k*(t*t/3.+x*(t+x*(1.-x/(3.*d))));
        double j=k*(t*t*t/12.+x*(t*t/3.+x*(t/2.+x*(1./3.-x/(12.*d)))));
        return {v, k*(t+x*(2.-x/d)), j};
    }
    double head(double v)const{
        verify(v>=0.&&std::isfinite(v),"negative volume");
        if(v==0.)return a.z;
        if(v>=full)return mean+v/area;
        if(v<=split)return a.z+std::cbrt(3.*v*t*r/area);
        double y=(v-split)*r/area;
        double x=2.*y/(t+sqrt(t*t+8.*y/3.)); // upper bound for the cubic
        for(int k=0;k<8;k++){
            double dx=(x*(t+x*(1.-x/(3.*d)))-y)/(t+x*(2.-x/d));
            x-=dx;
            if(abs(dx)<1.e-14*x)break;
        }
        return b.z+x;
    }
    // The horizontal first moment of the water, for source displacement.
    P moment(double h)const{
        if(h<=a.z)return {};
        auto integral=[&](P u,P v,P w){
            double S=abs(twice(u,v,w))/24.;
            return S*((3.*h-u.z-v.z-w.z)*(u+v+w)+(h-u.z)*u+(h-v.z)*v+(h-w.z)*w);
        };
        if(h>=c.z)return integral(a,b,c);
        P ac=a+((h-a.z)/r)*(c-a);
        if(h<=b.z)return integral(a,a+((h-a.z)/t)*(b-a),ac);
        P bc=b+((h-b.z)/d)*(c-b);
        return integral(a,b,bc)+integral(a,bc,ac);
    }
};

struct Flux {
    double q,dh,dl,force,loss,u_momentum,along;
    // dh = dQ/dH, dl = -dQ/dL. Force and momentum divided by density.
};
struct Face {
    int i,j;
    P a,b;
    double length, drag;
    Face(int i,int j,P a,P b,double n2ell):i(i),j(j),a(a),b(b),length(len(a-b)),drag(n2ell) {
        verify(length>0.&&drag>=0.,"invalid face");
        if(a.z>b.z)std::swap(this->a,this->b);
    }
    Flux flux(double H,double L)const{
        // H is the donor head, L the receiving head. Open outfall uses L=a.z.
        // e=H-z, D=H-L, d=max(2e/3,L-z), u^2=(e-d)/(1/(2g)+n^2 ell/R^(4/3)).
        // Integrals include only wetted edge, split at e=3D.
        if(H<=a.z||H<=L)return {};
        double hi=H-a.z,lo=max(H-b.z,0.),span=b.z-a.z;
        double D=H-L,W=H>=b.z?length:length*(hi/span);
        double avg=.5*(hi+lo),R=(2./3.)*avg;
        double f=drag>0.?drag/(R*std::cbrt(R)):0.;
        double scale=1./sqrt(.5/G+f),fr=f*scale*scale;
        double q=0.,dh=0.,dl=0.,work=0.,eh=0.,momentum=0.;
        if(lo<3.*D){
            double u=min(hi,3.*D);
            double l=hi<=3.*D?W:length*(u-lo)/span;
            double s=sqrt(u),t=sqrt(lo);
            // Mean values of e^(1/2), e^(3/2) and e^(5/2). Factoring
            // s-t also handles constant-elevation faces.
            double p2=u+s*t+lo;
            double p4=u*p2+lo*t*(s+t);
            double p6=u*p4+lo*lo*t*(s+t);
            double coeff=l*scale/(sqrt(3.)*(s+t));
            double q1=coeff*(4./15.)*p4;
            double h1=coeff*(4./21.)*p6;
            q+=q1;dh+=coeff*(2./3.)*p2;work+=h1/3.;eh+=h1;
            momentum+=(2./27.)*scale*scale*l*(u*u+u*lo+lo*lo);
        }
        if(hi>3.*D||lo==3.*D){
            double u=max(lo,3.*D);
            double l=lo>=3.*D?W:length*(hi-u)/span;
            double mid=.5*(hi+u),a1=l*scale*sqrt(D),q1=a1*(mid-D);
            q+=q1;dh+=.5*q1/D;dl+=.5*q1/D-a1;
            work+=D*q1;momentum+=q1*scale*sqrt(D);
            eh+=mid*q1+a1*sq(hi-u)/12.;
        }
        dh+=q*(2./3.)*fr*(H>=b.z?1.:.5)/avg;
        double force=.5*G*W*(hi*hi+hi*lo+lo*lo)/3.;
        // Position on the low-to-high edge, using exact discharge moment.
        double x=(span>1.e-9*hi&&q>0.)?(hi-eh/q)/span:.5;
        return {q,dh,dl,force,fr*work,momentum,x};
    }
};

struct Volume {
    double v=0.,h=0.;
    array<double,2> s{},settled{};
    double energy(const Floor &f)const{return h*v-f.column(h).j;}
    void settle(const Floor &f,const double *w,double dt){
        if(v<=0.)return;
        double t=dt*f.column(h).wet/v;
        for(int k=0;k<2;k++){
            double ds=-std::expm1(-w[k]*t)*s[k];
            settled[k]+=ds;
            s[k]-=ds;
        }
    }
};
struct Exchange {
    double x,hu,hd;
    Flux p;
};
struct Solver {
    double max_root_width=0.,max_force_ratio=0.,sum_width=0.;
    int iterations=0,underresolved=0;
    Exchange solve(const Face&f,const Floor &a,const Floor &b,
                   const Volume &u,const Volume &v,bool exterior,double dt){
        // x = dt * Q(H_a(Va-x), H_b(Vb+x)). The right side is nonincreasing.
        // Bracket by zero and all donor water. No rejected volume is discarded.
        double H=u.h, L=exterior?f.a.z:v.h;
        if(H<=L||H<=f.a.z)return {};
        Flux p=f.flux(H,L);
        if(p.q==0.)return {};
        double left=0.,right=min(u.v,dt*p.q),x=0.;
        Exchange feasible{};
        for(int it=0;it<64;it++){
            iterations=max(iterations,it+1);
            double err=x-dt*p.q;
            bool admissible=H>f.a.z&&H>L&&p.q>0.;
            if(admissible){
                verify(p.u_momentum<=p.force*(1.+1.e-10)&&p.along>=-1.e-6&&p.along<=1.+1.e-6,
                       "pressure or location bound");
                max_force_ratio=max(max_force_ratio,p.u_momentum/p.force);
                if(abs(err)<=1.e-10*x)return {x,H,L,p};
            }
            if(err>0.||!admissible)right=x;
            else{left=x;feasible={x,H,L,p};}
            double mid=.5*(left+right);
            if(right-left<1.e-13*u.v||mid==right||mid==left){
                max_root_width=max(max_root_width,right-left);
                ++underresolved;sum_width+=right-left;
                return feasible;
            }
            double update=mid;
            if(admissible){
                double dh=p.dh/a.column(H).wet;
                double dl=(!exterior&&p.dl>0.)?p.dl/b.column(L).wet:0.;
                double trial=x-err/(1.+dt*(dh+dl));
                if(it<12&&trial>left&&trial<right)update=trial;
            }
            x=update;
            H=a.head(u.v-x);
            if(!exterior)L=b.head(v.v+x);
            p=f.flux(H,L);
        }
        throw std::runtime_error("uncertified hydraulic root");
    }
};
static char storage_message[512];
#define TRY try
#define CATCH catch(const std::exception &exception){std::snprintf(storage_message,sizeof(storage_message),"%s",exception.what());return -1;}
extern "C" {
const char *storage_error(){return storage_message;}
int columns(int n,const P*xyz,const double*h,double*result)TRY{
    Floor f(xyz[0],xyz[1],xyz[2]);
    for(int i=0;i<n;i++){
        auto c=f.column(h[i]);
        auto m=f.moment(h[i]);
        for(double x:{c.v,c.wet,c.j,f.head(c.v),m.x,m.y})*result++=x;
    }
    return 0;
}CATCH
int pressure(int n,const P*xyz,double drag,const double*h,double*result)TRY{
    Face f(0,1,xyz[0],xyz[1],drag);
    for(int i=0;i<n;i++){
        auto c=f.flux(h[2*i],h[2*i+1]);
        for(double x:{c.q,c.dh,c.dl,c.force,c.loss,c.u_momentum,c.along})*result++=x;
    }
    return 0;
}CATCH
int advance(int n,int m,int k,const P*x,const int*t,const int*e,double friction,
            double dt,int steps,int reverse,const double*supply,const double*concentration,
            const double*fall,double*state,double*face,double*input,double*meta)TRY{
    verify(dt>0. && steps>0 && friction>=0.,"clock or resistance");
    vector<Floor> floor;
    vector<Face> edges;
    vector<Volume> water(m);
    vector<int> active;
    floor.reserve(m);edges.reserve(k);
    for(int i=0;i<m;i++){
        for(int p=0;p<3;p++)verify(t[3*i+p]>=0&&t[3*i+p]<n,"bad triangle");
        floor.emplace_back(x[t[3*i]],x[t[3*i+1]],x[t[3*i+2]]);
        auto &u=water[i];
        u.v=state[8*i];u.h=floor[i].head(u.v);
        for(int p=0;p<2;p++){
            u.s[p]=state[8*i+1+p];u.settled[p]=state[8*i+3+p];
            verify(u.s[p]>=0.&&u.settled[p]>=0.&&fall[p]>=0.&&concentration[p]>=0.,"invalid load");
            verify(u.v>0.||u.s[p]==0.,"dry suspension");
        }
        verify(supply[i]>=0.,"negative source");
        if(supply[i]>0.)active.push_back(i);
    }
    for(int a=0;a<k;a++){
        int i=e[4*a],j=e[4*a+1],l=e[4*a+2],r=e[4*a+3];
        verify(i>=0&&i<m&&j>=-1&&j<m&&i!=j&&l>=0&&l<n&&r>=0&&r<n,"bad edge");
        double ell=(2./3.)*(floor[i].area+(j<0?0.:floor[j].area))/len(x[l]-x[r]);
        edges.emplace_back(i,j,x[l],x[r],friction*friction*ell);
    }
    Solver solver;
    double events=0.,max_head=-1.e300,first=-1.,lossless=0.;
    for(int s=0;s<steps;s++){
        for(int i:active){
            auto &u=water[i];auto &f=floor[i];
            double dv=dt*supply[i],E=u.energy(f);
            P p=f.moment(u.h);
            u.v+=dv;
            for(int l=0;l<2;l++)u.s[l]+=dv*concentration[l];
            u.h=f.head(u.v);max_head=max(max_head,u.h);
            auto dm=f.moment(u.h)-p;
            input[3*i]+=u.energy(f)-E;
            input[3*i+1]+=dm.x;
            input[3*i+2]+=dm.y;
        }
        for(int i=0;i<m;i++)water[i].settle(floor[i],fall,.5*dt);
        bool backwards=(reverse+s)%2;
        for(int b=0;b<k;b++){
            int a=backwards?k-1-b:b;
            auto &f=edges[a];
            int i=f.i,j=f.j;
            bool open=j<0;
            if(open&&water[i].h<=f.a.z)continue;
            if(!open&&water[i].h<water[j].h)std::swap(i,j);
            if(water[i].h<=f.a.z||(!open&&water[i].h==water[j].h))continue;
            auto &u=water[i];auto &v=water[open?i:j];
            auto tr=solver.solve(f,floor[i],floor[open?i:j],u,v,open,dt);
            if(tr.x==0.)continue;
            ++events;
            double *row=face+12*a;
            double *out=row+(i==f.i?0:3);
            double fraction=tr.x/u.v;
            double drag=tr.x*(tr.p.loss/tr.p.q);
            verify(fraction>0.&&fraction<=1.&&tr.hu>tr.hd&&drag>=0.,"invalid transfer");
            out[0]+=tr.x;
            for(int l=0;l<2;l++){
                double carried=fraction*u.s[l];
                out[l+1]+=carried;
                u.s[l]-=carried;
                if(!open)v.s[l]+=carried;
            }
            row[10]+=drag;
            row[11]+=1.;
            u.v-=tr.x;u.h=tr.hu;
            if(!open){
                v.v+=tr.x;v.h=tr.hd;
                row[9]+=tr.x*(tr.hu-tr.hd);
                verify(drag<=tr.x*(tr.hu-tr.hd)*(1.+1.e-9),"energy mismatch");
            }else{
                if(first<0.)first=(s+1)*dt;
                double alpha=tr.p.along;
                auto x_out=f.a+alpha*(f.b-f.a);
                row[6]+=tr.x*x_out.x;row[7]+=tr.x*x_out.y;
                row[8]+=tr.x*tr.hu-drag;
                row[9]+=drag;
            }
        }
        for(int i=0;i<m;i++)water[i].settle(floor[i],fall,.5*dt);
    }
    for(int i=0;i<m;i++){
        auto &u=water[i];
        auto &f=floor[i];
        auto col=f.column(u.h);
        lossless+=abs(col.v-u.v);
        auto p=state+8*i;
        for(double v:{u.v,u.s[0],u.s[1],u.settled[0],u.settled[1],u.h,col.wet,u.energy(f)}){
            verify(std::isfinite(v),"non-finite column");
            *p++=v;
        }
    }
    for(double v:{double(solver.iterations),solver.max_root_width,double(solver.underresolved),
                  solver.sum_width,solver.max_force_ratio,events,max_head,first,lossless})*meta++=v;
    return 0;
}CATCH
}
