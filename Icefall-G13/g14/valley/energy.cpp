// An observer on the exact dry planes. No supplied head or reconstructed
// channel depth is involved. Included to reuse the identical geometric walk.
#include "rays.cpp"
#include <array>

struct Strip {double ds,z0,z1;};
using Side = vector<Strip>;
constexpr double coeff2=8.*9.80665/27.;
double capacity(const Strip &s,double H){
    double deep=H-min(s.z0,s.z1);
    if(deep<=0.)return 0.;
    double thin=H-max(s.z0,s.z1);
    double width=thin>=0.?s.ds:s.ds*deep/(deep-thin);
    double a=std::sqrt(deep),b=std::sqrt(max(thin,0.));
    // Difference of fifth powers over difference of squares, including a=b.
    double p4=(a*a)*(a*a+a*b+b*b)+(b*b)*b*(a+b);
    return width*std::sqrt(coeff2)*.4*p4/(a+b);
}
struct Transect {
    Side sides[2];
    double crest[2],column,width;
    void scan(const Map &M,int side,int t,P p,P d,double radius){
        auto &v=sides[side];
        v.clear();
        double left=radius,old=column;
        crest[side]=column;
        for(int k=0;k<M.m;k++){
            double length=0.,u=0.;
            int e=M.exit(t,p,d,length,u);
            bool stop=length>=left-1.e-9;
            double step=stop?left:length;
            if(step>0.){
                p=p+step*d;
                double next_z=M.height(t,p);
                v.push_back({step,old,next_z});
                crest[side]=max(crest[side],next_z);
                old=next_z;
                left-=step;
            }
            if(stop)return;
            int h=M.twin[e];
            check(h>=0,"open section");
            t=h/3;
        }
        throw std::runtime_error("unbounded profile");
    }
    double total(double H,bool stop_at_ridge)const{
        double q=0.;
        for(const auto &v:sides){
            for(auto s:v){
                if(stop_at_ridge && s.z0>=H)break;
                q+=capacity(s,H);
                if(stop_at_ridge && s.z1>=H)break;
            }
        }
        return q;
    }
    void solve(double Q,double *out)const{
        double E=min(crest[0],crest[1]);
        double low=column,high=column;
        for(auto &v:sides)for(auto s:v){low=min(low,s.z1);high=max(high,s.z1);}
        high+=std::cbrt((Q/width)*(Q/width)/coeff2)+1.e-10;
        check(total(low,false)==0.&&total(high,false)>=Q,"inverse bracket");
        for(int k=0;k<56;k++){
            double mid=.5*(low+high);
            if(mid==low||mid==high)break;
            if(total(mid,false)<Q)low=mid;else high=mid;
        }
        *out++=column;
        *out++=crest[0];*out++=crest[1];
        *out++=sides[0].back().z1;*out++=sides[1].back().z1;
        *out++=total(E,false);
        *out++=total(E,true);
        *out++=high;
        *out++=total(high,false)/Q-1.;
    }
};
extern "C" int capacities(const Map*M,int n,int use,const int*i,const double*f,
                          const double*radius,const double*q,int k,double*out)TRY{
    Walk w{};
    Transect section{};
    for(int a=0;a<n;a++){
        check(i[a]>=0&&i[a]<M->n&&f[a]>0.&&f[a]<1.&&q[a]>0.,"bad measurement");
        w.trace(*M,i[a],use);
        double length=w.length(),left=f[a]*length;
        bool found=false;
        for(auto l:w.legs){
            P v=l.end-l.start;
            double len=norm(v);
            if(left>len){left-=len;continue;}
            check(len>0.,"zero chord");
            P p=l.start+(left/len)*v;
            P d={-v.y/len,v.x/len};
            section.column=M->height(l.t,p);
            for(int b=0;b<k;b++){
                check(*radius>0.,"bad width");
                section.width=2.*(*radius);
                section.scan(*M,0,l.t,p,(-1.)*d,*radius);
                section.scan(*M,1,l.t,p,d,*radius++);
                section.solve(q[a],out);out+=9;
            }
            found=true;break;
        }
        check(found,"missing station");
    }
    return 0;
}CATCH
extern "C" int strip_test(int n,const double *x,const double*z,double H,double *out)TRY{
    check(n>1,"empty strip");
    double q=0.;
    for(int i=1;i<n;i++){
        check(x[i]>x[i-1],"invalid strip spacing");
        q+=capacity({x[i]-x[i-1],z[i-1],z[i]},H);
    }
    *out=q;
    return 0;
}CATCH
