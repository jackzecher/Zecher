// First-order depth-integrated flux experiment. SI units, square cells.
// Storage order: depth, downstream discharge/width, cross-stream discharge/width.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
namespace {
constexpr double G=9.80665;
struct U { double h,x,y; };
struct P { double z,h,u,v; };
struct Face { U f; double a,b; };
inline double pressure(double h){return (.5*G)*h*h;}
inline U transport(double h,double u,double v) {return {h*u,h*u*u+pressure(h),h*u*v};}
inline Face flux(P l,P r){
    // Face normal expressed as the x axis. Use a single positive face bed.
    const double dz=r.z-l.z;
    const double a=max(0.,l.h-max(0.,dz));
    const double b=max(0.,r.h+min(0.,dz));
    const double lp=pressure(l.h)-pressure(a), rp=pressure(r.h)-pressure(b);
    if(a==0 && b==0)return {{0,0,0},lp,rp};
    const double cl=sqrt(G*a),cr=sqrt(G*b);
    const double lm=(a==0?r.u-2*cr:b==0?l.u-cl:min(l.u-cl,r.u-cr));
    const double rm=(b==0?l.u+2*cl:a==0?r.u+cr:max(l.u+cl,r.u+cr));
    const U fl=transport(a,l.u,l.v),fr=transport(b,r.u,r.v);
    if(lm>=0)return {fl,lp,rp};
    if(rm<=0)return {fr,lp,rp};
    const double inv=1./(rm-lm);
    auto hll=[&](double x,double y,double diff){return (rm*x-lm*y+lm*rm*diff)*inv;};
    const double q=hll(fl.h,fr.h,b-a);
    // Upwind tangential velocity with the same mass flux.
    return {{q,hll(fl.x,fr.x,fr.h-fl.h),q*(q>=0?l.v:r.v)},lp,rp};
}
inline P turn(const P &p){ return {p.z,p.h,p.v,p.u}; }
inline P reflect(P p){p.u=-p.u;return p;}
}
// west, east, south, north boundary types: 0 reflecting, 1 outgoing,
// 2 periodic in pairs. 3 is a controlled west flux with transverse cells
// outside the supplied inflow behaving like other outflow boundaries.
// stats: seconds, steps, west/east/south/north outward, prescribed inflow,
// roundoff-added volume, largest speed, lowest attempted depth,
// accumulated transports across middle and last quarter planes,
// time integral of hydraulic energy supplied (head-volume relative to zref),
// maximum per-update change in depth, integrated volume through outlet band.
// A separate output accumulates edge-by-edge outlet discharge.
extern "C" int advance(int nx,int ny,double d,double duration,double cfl,double rough,
 const double *Z,U *w,const int *bc,const U *inlet,double *stats,double *out,
 int limit,double zref,double band){
    const int n=nx*ny;
    vector<P> p(n);
    vector<U> rhs(n);
    int step=0;
    double time=0;
    fill(stats,stats+15,0.);
    fill(out,out+ny,0.);
    double inlet_bound=0.;
    if(bc[0]==3)for(int y=0;y<ny;y++)if(inlet[y].h>0)
         inlet_bound=max(inlet_bound,inlet[y].x/inlet[y].h+2*sqrt(G*inlet[y].h));
    while(time<duration){
        if(++step>limit)return 1;
        double wave=inlet_bound;
        for(int j=0;j<n;j++){
            const auto a=w[j];
            if(!isfinite(a.h+a.x+a.y)||a.h<0)return 2;
            double u=a.h>0?a.x/a.h:0.,v=a.h>0?a.y/a.h:0.;
            p[j]={Z[j],a.h,u,v};
            if(a.h>0){
                wave=max(wave,abs(u)+abs(v)+2*sqrt(G*a.h));
                stats[8]=max(stats[8],u*u+v*v);
            }
        }
        const double dt=wave==0?duration-time:min(duration-time,cfl*d/wave);
        if(!(time+dt>time)||!isfinite(dt))return 3;
        const double vol=dt*d,scale=dt/d;
        fill(rhs.begin(),rhs.end(),U{0,0,0});
        auto face=[&](int a,int b,bool Y){
            if(p[a].h==0&&p[b].h==0)return;
            Face f=Y?flux(turn(p[a]),turn(p[b])):flux(p[a],p[b]);
            auto &l=rhs[a],&r=rhs[b];
            l.h-=f.f.h; r.h+=f.f.h;
            if(Y){
                l.y-=f.f.x+f.a;r.y+=f.f.x+f.b;
                l.x-=f.f.y;r.x+=f.f.y;
            }else{
                l.x-=f.f.x+f.a;r.x+=f.f.x+f.b;
                l.y-=f.f.y;r.y+=f.f.y;
            }
            return;
        };
        for(int y=0;y<ny;y++){
            int row=y*nx;
            for(int x=1;x<nx;x++){
                int a=row+x-1,b=a+1;
                if(x==nx/2||x==3*nx/4){
                    Face f=flux(p[a],p[b]);
                    stats[x==nx/2?10:11]+=vol*f.f.h;
                }
                face(a,b,false);
            }
            if(bc[0]==2)face(row+nx-1,row,false);
        }
        for(int i=nx;i<n;i++)face(i-nx,i,true);
        if(bc[2]==2)for(int i=0;i<nx;i++)face(n-nx+i,i,true);
        for(int k=0;k<4;k++){
            if(bc[k]==2)continue;
            bool Y=k>=2,plus=k%2;
            int sign=plus?1:-1;
            int count=Y?nx:ny;
            for(int t=0;t<count;t++){
                int j=Y?(plus?n-nx+t:t):(t*nx+(plus?nx-1:0));
                P a=Y?turn(p[j]):p[j];
                U f;
                if(k==0&&bc[k]==3&&inlet[t].h>0){
                    const auto h=inlet[t].h, u=inlet[t].x/h;
                    f=transport(h,u,0.);
                    stats[6]+=vol*f.h;
                    stats[12]+=vol*f.h*(a.z-zref+h+u*u/(2*G));
                }else{
                    if(!a.h)continue;
                    if(bc[k]==0||a.u*sign<0){
                        f=plus?flux(a,reflect(a)).f:flux(reflect(a),a).f;
                    }else f=transport(a.h,a.u,a.v);
                    stats[2+k]+=vol*f.h*sign;
                    if(k==1){
                        out[t]+=vol*f.h;
                        if(abs((t+.5-.5*ny)*d)<=band)stats[14]+=vol*f.h;
                    }
                }
                rhs[j].h-=sign*f.h;
                rhs[j].x-=sign*(Y?f.y:f.x);
                rhs[j].y-=sign*(Y?f.x:f.y);
            }
        }
        for(int i=0;i<n;i++){
            U &a=w[i];const U r=rhs[i];
            if(!a.h&&!r.h&&!r.x&&!r.y)continue;
            a.h+=scale*r.h;
            stats[13]=max(stats[13],abs(scale*r.h));
            stats[9]=min(stats[9],a.h);
            if(a.h< -1.e-12)return 4;
            if(a.h<=0){
                stats[7]-=a.h*d*d;
                a={0,0,0};
                continue;
            }
            a.x+=scale*r.x;
            a.y+=scale*r.y;
            if(rough>0){
                // q_t = -g n^2 |q| q / h^(7/3), integrate over fixed h.
                // At the dry front both discharge and h^(7/3) can underflow.
                // Form the bounded multiplier, preserving an exact zero flux.
                const double m=hypot(a.x,a.y);
                if(m>0.){
                    const double hp=a.h*a.h*cbrt(a.h);
                    const double f=hp==0.?0.:hp/(hp+dt*G*rough*rough*m);
                    a.x*=f;a.y*=f;
                }
            }
            if(!isfinite(a.h+a.x+a.y))return 5;
        }
        time+=dt;
    }
    stats[0]=time;stats[1]=step;stats[8]=sqrt(stats[8]);
    return 0;
}
