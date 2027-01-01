// Short, closed-boundary response of a glacier and the solid mantle it carries.
// Heights in metres, time in years, work in rho_ice*g*m^4. No empirical
// clipping of a rock column or upper pressure limit. See RESPONSE.md.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <numeric>
#include <limits>
using std::max;
using std::min;

namespace response {
constexpr double rho=1./.34;
struct Cell {
    double h,c,d,b;
    double height()const{return b+h+c+d;}
    double weight()const{return h+rho*c;}
    double phi_h()const{return b+.5*(h+c+weight())+rho*d;}
    double phi_c()const{return rho*(b+.5*(h+c))+.5*weight()+rho*d;}
    double phi_d()const{return rho*height();}
    long double E(double initial_b)const{
        return .5L*rho*(b-initial_b)*(b+initial_b)
              +(h+rho*c)*(b+.5L*(h+c))+rho*d*(b+h+c+.5L*d);
    }
};
struct Account {
    double hi=0.,ho=0.,ci=0.,co=0.,di=0.,doo=0.,gi=0.,go=0.;
    double emerged=0.,melt=0.,deposited=0.;
};
struct Face {int i,j;double dx,w;};
static constexpr double r[4]={1.,.5-0.1*3.87298334620741688518,.5,.5+0.1*3.87298334620741688518};
static constexpr double weight[4]={0.,5./18.,8./18.,5./18.};
}

extern "C" int respond(
    int n,const int *p,const int *nb,const double *distance,const double *width,
    const double *area,const double *bed,const double *clean,double *H,double *C,
    double *D,double *B,double *local,double *book,
    double Gs,double Gd,double mu,double attenuation,double years,int steps,
    int feedback,int reverse,int thermal,int gravity){
    using namespace response;
    if(n<=0||steps<=0||years<0.||Gs<0.||Gd<0.||!(mu>0.)||attenuation<0.)return -1;
    std::fill(book,book+24,0.);
    std::vector<Cell> a(n);
    std::vector<Account> q(n);
    std::vector<unsigned char> tagged(n,0);
    std::vector<int> active;
    auto mark=[&](int i){if(!tagged[i]){active.push_back(i);tagged[i]=1;}};
    long double E0=0.,E1=0.,plug=0.,deform=0.,melt=0.,fall=0.,gain=0.;
    for(int i=0;i<n;i++){
        if(!(area[i]>0.)||min({H[i],D[i],C[i],B[i],clean[i]})<0.
           ||!std::isfinite(bed[i]+area[i]+H[i]+D[i]+C[i]+B[i]+clean[i]))return -2;
        a[i]={H[i],C[i],D[i],bed[i]+B[i]};
        if(H[i]>0.||C[i]>0.||D[i]>0.)mark(i);
        E0+=area[i]*a[i].E(bed[i]);
    }
    // Gravity acts on exposed loose solids exactly while they are mobile.
    // No unsupported residual is returned to the carrier on a later call.
    auto repose=[&](){
        if(gravity){
            int sweep=0;
            for(;;){
                bool changed=false;
                bool reversed=bool(reverse)^bool(sweep%2);
                int count=active.size();
                for(int m=0;m<count;m++){
                    int i=active[reversed?count-1-m:m];
                    Cell &x=a[i];
                    if(x.d<=0.)continue;
                    int j=-1;double best=0.,over=0.;
                    for(int k=p[i];k<p[i+1];k++){
                        int t=nb[k];
                        double excess=x.height()-a[t].height()-mu*distance[k];
                        if(excess>.001&&excess/distance[k]>best){
                            best=excess/distance[k];over=excess;j=t;
                        }
                    }
                    if(j<0)continue;
                    Cell &y=a[j];
                    double inv=1./area[i]+1./area[j];
                    double available=area[i]*x.d;
                    double v=min(available,over/inv);
                    if(!(v>0.))continue;
                    fall+=rho*v*(x.height()-y.height()-.5*inv*v);
                    x.d=v==available?0.:x.d-v/area[i];
                    y.d+=v/area[j];
                    if(x.d<0.)return -8;
                    q[i].go+=v;q[j].gi+=v;
                    changed=true;mark(j);
                }
                if(!changed)break;
                if(++sweep>16384)return -7;
            }
            book[9]=max(book[9],double(sweep));
        }
        for(int i:active){
            Cell &x=a[i];
            if(x.h==0.){
                // Every entrained parcel moves proportionally with ice.
                if(x.c!=0.)return -3;
                if(x.d>0.){
                    double v=area[i]*x.d;
                    q[i].deposited+=v;
                    x.b=bed[i]+B[i]+q[i].deposited/area[i];
                    x.d=0.;
                }
            }
        }
        return 0;
    };
    int status=repose();
    if(status<0)return status;
    std::vector<Face> faces;
    faces.reserve(active.size()*5);
    size_t enrolled=0;
    for(int t=0;t<steps;t++){
        const double dt=years/steps;
        // Build each edge only once, as its first endpoint becomes wet.
        for(;enrolled<active.size();enrolled++){
            int i=active[enrolled];
            for(int k=p[i];k<p[i+1];k++){
                int j=nb[k];
                if(tagged[j]==2||width[k]==0.)continue;
                if(!(distance[k]>0.)||width[k]<0.)return -4;
                faces.push_back({i,j,distance[k],width[k]});
            }
            tagged[i]=2;
        }
        bool backwards=bool(reverse)^bool(t%2);
        // Upwind half edges. Each vertical shear mode moves a proportional
        // fraction of ice and embedded tracer plus the surface mantle.
        for(size_t m=0;m<faces.size();m++){
            const Face &f=faces[backwards?faces.size()-1-m:m];
            for(int dir=0;dir<2;dir++){
                bool up=bool(dir)^backwards;
                int i=up?f.j:f.i,j=up?f.i:f.j;
                Cell &x=a[i],&y=a[j];
                if(x.h<=0.)continue;
                for(int o=0;o<4;o++){
                    int k=backwards?3-o:o;
                    if(x.h<=0.)break;
                    // A dry wall above the ice face cannot be crossed
                    // by pressure alone. Use the thickness open to flow.
                    double full=x.h+x.c;
                    double fraction=y.b<=x.b?1.:1.-(y.b-x.b)/full;
                    if(!(fraction>0.))break;
                    double layer=fraction*r[k];
                    double rh=layer*x.h,rc=layer*x.c,rd=x.d;
                    auto u=x.phi_h()-y.phi_h(),v=x.phi_c()-y.phi_c(),w=x.phi_d()-y.phi_d();
                    double energy=rh*u+rc*v+rd*w;
                    double drive=feedback?energy:rh*((x.b+x.h)-(y.b+y.h));
                    if(!(drive>0.))continue;
                    double L=std::hypot(f.dx,feedback?x.height()-y.height():(x.b+x.h)-(y.b+y.h));
                    double stress=drive/L;
                    double denom=feedback?fraction*x.weight()+rho*x.d:fraction*x.h;
                    // Divide the stress by the load *before* multiplying by
                    // mobility. Gs / tiny H overflowed at a wetting front,
                    // despite the cubic law tending to zero for these donors.
                    if(!(denom>0.))continue;
                    double factor=k?5.*weight[k]*Gd*fraction*(feedback?x.h+x.c:x.h)*stress
                                   :Gs*(stress/denom);
                    if(!(factor>0.))continue;
                    double area_factor=1./area[i]+1./area[j];
                    double curvature=area_factor*((rh+rho*rc)*(rh+rc)+rho*rd*(2.*(rh+rc)+rd));
                    double dynamic=feedback?curvature:area_factor*rh*rh;
                    // dX/dt = fw * mobility * [(drive - curvature*X)/L]^3
                    // on a frozen donor ray. Exact solution, limited solely by
                    // donor inventory. The next edge sees the new elevations.
                    double displacement=dt*f.w*factor*stress*stress;
                    if(displacement==0.)continue;
                    double root=std::sqrt(1.+2.*displacement*dynamic/drive);
                    double dA=min(area[i],2.*displacement/(root*(1.+root)));
                    if(!std::isfinite(dA)||!std::isfinite(displacement)){
                        double diag[]={double(t),double(i),double(j),double(k),x.h,x.c,x.d,stress,denom,factor,displacement,dA};
                        std::copy(diag,diag+12,book+10);
                        return -5;
                    }
                    if(!(dA>0.))continue;
                    double work=dA*(energy-.5*dA*curvature);
                    if(work<0.){
                        gain-=work;
                        if(feedback)return -6;
                    }
                    if(k)deform+=work;else plug+=work;
                    double vh=rh*dA,vc=rc*dA,vd=rd*dA;
                    double at=dA/area[i];
                    x.h*=1.-at*layer;x.c*=1.-at*layer;x.d*=1.-at;
                    y.h+=vh/area[j];y.c+=vc/area[j];y.d+=vd/area[j];
                    q[i].ho+=vh;q[j].hi+=vh;
                    q[i].co+=vc;q[j].ci+=vc;
                    q[i].doo+=vd;q[j].di+=vd;
                    mark(j);
                    book[5]=max(book[5],stress);
                    book[6]=max(book[6],displacement/area[i]);
                    book[7]+=dA==area[i]?1.:0.;
                    book[8]++;
                }
            }
        }
        if(thermal)for(int i:active){
            Cell &x=a[i];
            if(x.h<=0.||clean[i]<=0.)continue;
            // Uniformly mixed inclusions emerge with the receding surface.
            // Integrate continuous insulation growth exactly during ablation.
            double heat=clean[i]*dt;
            double r0=x.c/x.h;
            double a0=attenuation>0.?1.+x.d/attenuation:1.;
            double a1=attenuation>0.?r0/attenuation:0.;
            double dh=min(x.h,2.*heat/(a0+std::sqrt(a0*a0+2.*a1*heat)));
            double dc=x.c*(dh/x.h);
            long double before=x.E(bed[i]);
            x.h-=dh;x.c-=dc;x.d+=dc;
            q[i].emerged+=area[i]*dc;q[i].melt+=area[i]*dh;
            melt+=(before-x.E(bed[i]))*area[i];
        }
        status=repose();
        if(status<0)return status;
    }
    for(int i=0;i<n;i++){
        Cell &x=a[i];
        if(!std::isfinite(x.b+x.h+x.c+x.d)||min({x.h,x.d,x.c})<0.)return -9;
        E1+=area[i]*x.E(bed[i]);
        Account &s=q[i];
        double supply[]={area[i]*H[i]+s.hi,area[i]*C[i]+s.ci,
                         area[i]*D[i]+s.di+s.gi+s.emerged,area[i]*B[i]+s.deposited};
        double use[]={area[i]*x.h+s.ho+s.melt,area[i]*x.c+s.co+s.emerged,
                      area[i]*x.d+s.doo+s.go+s.deposited,area[i]*(B[i]+s.deposited/area[i])};
        for(int k=0;k<4;k++){
            double error=std::abs(supply[k]-use[k]);
            double scale=max(supply[k],use[k]);
            if(error>1.e-8+1.e-10*scale)return -10-k;
            book[10+k]=max(book[10+k],error);
            if(scale>0.)book[14+k]++;
        }
        H[i]=x.h;C[i]=x.c;D[i]=x.d;B[i]+=s.deposited/area[i];
        double values[]={s.hi,s.ho,s.ci,s.co,s.di,s.doo,s.gi,s.go,s.emerged,s.melt,s.deposited};
        std::copy(values,values+11,local+11*i);
    }
    book[0]=E0;book[1]=E1;book[2]=plug;book[3]=deform;book[4]=fall;
    book[18]=melt;book[19]=gain;book[20]=E0-E1-plug-deform-fall-melt;
    book[21]=active.size();book[22]=faces.size();
    if(std::abs(book[20])>1.e-5+1.e-10*(std::abs(E0)+std::abs(E1)+
               std::abs(plug)+std::abs(deform)+std::abs(fall)+std::abs(melt)))return -14;
    return 0;
}
