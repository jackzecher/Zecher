// The forcing coefficients and all branch boundaries are supplied by forcing.py.
// No simulation state. One worker. The caller accumulates disjoint time pieces.
#include <algorithm>
#include <cmath>

namespace {
struct Curve {
    double a, b, s, r, t, c, A, w, B, v, k, tol;
    double value(double x) const {
        double y = s+r*(x-t);
        if (c) y += c*std::pow((x-t)/86000.,.8);
        return y + A*std::sin(w*x) + B*std::sin(v*x);
    }
    double max_error(double l,double u) const {
        double dt=u-l,q=k*dt*dt;
        if (!c) return q;
        double x=(l-t)/86000.,d=dt/86000.;
        return q+std::abs(c)*(x>0 ? .02*std::pow(x,-1.2)*d*d : std::pow(d,.8));
    }
    static double sinc(double x) { return x == 0. ? 1. : std::sin(x)/x; }
    double average(double l,double u) const {
        double half=(u-l)*.5,m=l+half;
        double y=s+r*(m-t);
        if (c) {
            double f=(u-l)/(u-t);
            double g=f>=1. ? 1. : -std::expm1(1.8*std::log1p(-f));
            y += c*std::pow((u-t)/86000.,.8)*g/(1.8*f);
        }
        return y+A*std::sin(w*m)*sinc(w*half)+B*std::sin(v*m)*sinc(v*half);
    }
};
struct Cell {
    double time=0., integral=0., unknown=0., remainder=0.;
    void chord(double dt,double x,double y) {
        if (x<=0. && y<=0.) return;
        if (x>=0. && y>=0.) {
            time+=dt;
            integral+=(x+y)*.5*dt;
        } else {
            double m=std::max(x,y), part=dt*(m/std::abs(x-y));
            time+=part;
            integral+=.5*part*m;
        }
    }
    bool visit(const Curve& p, double l,double u,double sl,double su,
               double zl,double zu,double err,double mean) {
        double x=sl-zl,y=su-zu;
        if (std::max(x,y)+err<=0.) return true;
        double dt=u-l;
        if (std::min(x,y)>=err) {
            double h=mean-(zl+zu)*.5;
            if (h < -1e-9) return false;
            time+=dt;
            integral+=dt*std::max(0.,h);
            return true;
        }
        if (dt<=p.tol) {
            unknown+=dt;
            remainder+=dt*err;
            chord(dt,x,y);
            return true;
        }
        double m=l+.5*dt, sm=p.value(m), zm=zl+(zu-zl)*((m-l)/dt);
        return visit(p,l,m,sl,sm,zl,zm,p.max_error(l,m),p.average(l,m)) &&
               visit(p,m,u,sm,su,zm,zu,p.max_error(m,u),p.average(m,u));
    }
};
}

// sf and st are the sea levels at either endpoint of this branch, always
// one-sided values. Never integrate across the weather-history jumps.
extern "C" int batch_piece(int n,double a,double b,double sf,double st,
                           const double* pars, const double* z0,const double* z1,
                           double* out,double tol) {
    if (a>=b || n<0 || !std::isfinite(tol) || tol<1.e-8) return -1;
    Curve p{a,b,pars[0],pars[1],pars[2],pars[3],pars[4],pars[5],pars[6],pars[7],0.,tol};
    p.k=(std::abs(p.A)*p.w*p.w+std::abs(p.B)*p.v*p.v)/8.;
    bool linear=p.k==0. && p.c==0.;
    double err=p.max_error(a,b), mean=p.average(a,b);
    for (int j=0;j<n;j++) {
        Cell e;
        if (linear) e.chord(b-a,sf-z0[j],st-z1[j]);
        else if (!e.visit(p,a,b,sf,st,z0[j],z1[j],err,mean)) return -2;
        out[j]+=e.time;
        out[n+j]+=e.integral;
        out[2*n+j]+=e.unknown;
        out[3*n+j]+=e.remainder;
    }
    return 0;
}
