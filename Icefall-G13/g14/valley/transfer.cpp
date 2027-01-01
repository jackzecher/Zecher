// Uniform-velocity section controls, conditional on the supplied total head.
#include "energy.cpp"
constexpr double gravity=9.80665;
struct Curve {
    double A0=0.,A1=0.,A2=0.;
    double value(double t)const{return A0+t*(A1+t*A2);}
};
// Between two consecutive profile elevations the submerged interval connected
// to the axis has the same end segments. Its area is quadratic in stage.
// At an interior crest the two one-sided limits can differ.
Curve curve(const Transect &t,double origin,double H){
    Curve A{};
    for(auto &v:t.sides){
        for(auto s:v){
            if(s.z0>=H)break;
            if(s.z1<H){
                A.A0+=s.ds*(.5*(origin-s.z0)+.5*(origin-s.z1));
                A.A1+=s.ds;
            }else{
                double k=.5*s.ds/(s.z1-s.z0),b=origin-s.z0;
                A.A0+=k*b*b;
                A.A1+=2.*k*b;
                A.A2+=k;
                break;
            }
        }
    }
    return A;
}
double contained(const Transect &t,double E){
    const double crest=min(t.crest[0],t.crest[1]),C=t.column,top=min(E,crest);
    if(top<=C)return 0.;
    vector<double> knots{C,top};
    for(auto &v:t.sides)for(auto s:v)if(s.z1>C && s.z1<top)knots.push_back(s.z1);
    std::sort(knots.begin(),knots.end());
    double q=0.;
    for(size_t j=1;j<knots.size();j++){
        double lo=knots[j-1],hi=knots[j],w=hi-lo,k=E-lo;
        if(w<=0.)continue;
        // The segment topology at hi is that of the interval immediately
        // below it. This also handles adjacent representable elevations.
        auto a=curve(t,lo,hi);
        auto visit=[&](double x){
            if(x>=0.&&x<=w)q=max(q,a.value(x)*std::sqrt(2.*gravity*(k-x)));
        };
        visit(0.);visit(w);
        // d/dx [ A(x)^2 (k-x) ] / A = -5 A2 x² + b x + c.
        double b=4.*a.A2*k-3.*a.A1,c=2.*a.A1*k-a.A0;
        if(a.A2>0.){
            double disc=b*b+20.*a.A2*c;
            if(disc>0.){
                double s=std::sqrt(disc);
                visit(b>=0.?(b+s)/(10.*a.A2):2.*c/(s-b));
            }
        }else if(a.A1>0.)visit(c/(3.*a.A1));
    }
    return q;
}
void station(const Map &M,const Walk &walk,double f,double radius,Transect &t){
    double left=f*walk.length();
    for(auto l:walk.legs){
        P v=l.end-l.start;
        double len=norm(v);
        if(left>len){left-=len;continue;}
        check(len>0.,"station chord");
        P p=l.start+(left/len)*v;
        P d={-v.y/len,v.x/len};
        t.column=M.height(l.t,p);
        t.width=2.*radius;
        t.scan(M,0,l.t,p,(-1.)*d,radius);
        t.scan(M,1,l.t,p,d,radius);
        return;
    }
    throw std::runtime_error("station outside route");
}
extern "C" int transfer(const Map*M,int n,int use,const int*i,const double*r,const double*q,
                         const double*packed,double*out)TRY{
    Walk w{};
    std::array<Transect,3> sec{};
    constexpr double d[3]={.05,.1,.2};
    for(int a=0;a<n;a++){
        check(i[a]>=0&&i[a]<M->n&&q[a]>0.,"bad source");
        w.trace(*M,i[a],use);
        for(int j=0;j<3;j++){
            check(r[3*a+j]>0.,"invalid width");
            station(*M,w,(j+1)*.25,r[3*a+j],sec[j]);
        }
        for(int j=0;j<2;j++){
            const auto &u=sec[j],&v=sec[j+1];
            double up=min(u.crest[0],u.crest[1]),down=min(v.crest[0],v.crest[1]);
            double rise=up-u.column;
            for(int mode=0;mode<6;mode++){
                double H,A;
                if(mode<3)H=u.column+d[mode];
                else if(mode==3)H=u.column+.5*rise;
                else if(mode==4)H=up;
                else H=packed[4*a+2*j];
                if(mode==5)A=packed[4*a+2*j+1];
                else if(mode>=3 && rise<=1.e-9)A=0.;
                else A=curve(u,H,H).A0;
                check(A>=0.,"negative area");
                double vel=0.,E=0.,all=0.,axis=0.,uniform=0.;
                if(A>0.){
                    vel=q[a]/A;
                    E=H+vel*vel/(2.*gravity);
                    all=v.total(E,false);
                    axis=v.total(E,true);
                    uniform=contained(v,E);
                    check(uniform<=axis*(1.+1.e-9)+1.e-10&&axis<=all,"bounds violated");
                }
                // A=0 is an absent upstream section. The observer excludes
                // all of the placeholder zeros from that row's measurements.
                for(double x:{u.column,up,H,A,vel,E,v.column,down,all,axis,uniform})*out++=x;
            }
        }
    }
    return 0;
}CATCH
extern "C" int uniform_test(int n,const double*x,const double*z,int center,double H,double E,double*out)TRY{
    check(n>=3&&center>0&&center<n-1,"center");
    Transect t{};
    t.column=z[center];t.width=x[n-1]-x[0];
    for(int k=0;k<2;k++){
        int step=k?1:-1;
        t.crest[k]=t.column;
        for(int i=center;i+step>=0&&i+step<n;i+=step){
            double w=step*(x[i+step]-x[i]);
            check(w>0.,"non-increasing coordinates");
            t.sides[k].push_back({w,z[i],z[i+step]});
            t.crest[k]=max(t.crest[k],z[i+step]);
        }
    }
    *out++=curve(t,H,H).A0;
    *out++=contained(t,E);
    *out++=t.total(E,true);
    return 0;
}CATCH
