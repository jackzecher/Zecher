// Geometry and unit-width dry granular redistribution. No channel or site logic.
// Compile to a scratch path, see README.md.
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

using std::abs;
using std::max;
using std::min;

// Barycentric section knots on an immutable projected triangulation.
// At a vertex, inspect all opposite edges. At an edge, inspect only its
// incident triangles. Along-edge coincidences are represented by vertices.
// Return count per path. Negative results indicate exhausted storage or rim.
extern "C" int rays(int n, int m, const double *xy, const int *tri, int k,
                    const int *src, const int *next, double range, int stride,
                    int *count, int *a, int *b, double *x, double *fraction) {
    if (n <= 0 || m <= 0 || stride < 2 || range <= 0.) return -1;
    std::vector<int> ptr(n+1,0), faces(3*m);
    for (int u=0; u<3*m; ++u) {
        if (tri[u]<0 || tri[u]>=n) return -2;
        ptr[tri[u]+1]++;
    }
    for (int i=0;i<n;++i) ptr[i+1]+=ptr[i];
    std::vector<int> at(ptr);
    for (int u=0;u<3*m;++u) faces[at[tri[u]]++]=u/3;
    constexpr double eps=1.e-8;
    for (int i=0;i<k;++i) {
        int v=src[i], r=next[i];
        if (v<0 || v>=n || r<0 || r>=n) return -3;
        double ox=xy[2*v], oy=xy[2*v+1], dx=xy[2*r]-ox, dy=xy[2*r+1]-oy;
        double norm=std::hypot(dx,dy);
        if (norm<=eps) return -4;
        dx/=norm;
        dy/=norm;
        const int base=i*stride;
        a[base]=b[base]=v;
        x[base]=fraction[base]=0.;
        int p=v,q=v,size=1;
        double current=0.;
        while (current<range && size<stride) {
            int left=-1,right=-1;
            double best=std::numeric_limits<double>::infinity(), f=0.;
            for (int j=ptr[p]; j<ptr[p+1]; ++j) {
                const int *t=tri+3*faces[j];
                if (q!=p && t[0]!=q && t[1]!=q && t[2]!=q) continue;
                for (int e=0;e<3;++e) {
                    int u=t[e], w=t[(e+1)%3];
                    double xu=xy[2*u]-ox, yu=xy[2*u+1]-oy;
                    double xw=xy[2*w]-ox, yw=xy[2*w+1]-oy;
                    double du=dx*yu-dy*xu, dw=dx*yw-dy*xw;
                    auto accept = [&](double d, int l, int h, double z) {
                        if (d>current+eps && d<best) {
                            best=d;
                            left=l;
                            right=h;
                            f=z;
                        }
                    };
                    if (abs(du)<=eps) accept(dx*xu+dy*yu,u,u,0.);
                    if (abs(dw)<=eps) accept(dx*xw+dy*yw,w,w,0.);
                    if (du*dw<0. && abs(du)>eps && abs(dw)>eps) {
                        double z=du/(du-dw);
                        double d=(1.-z)*(dx*xu+dy*yu)+z*(dx*xw+dy*yw);
                        accept(d,u,w,z);
                    }
                }
            }
            if (left<0) break;
            int s=base+size++;
            x[s]=current=best;
            a[s]=p=left;
            b[s]=q=right;
            fraction[s]=f;
        }
        count[i]=current>=range ? size : -size;
    }
    return 0;
}

// Static one-way avalanche with a hard lower bound. y = rock + thickness +
// mu*x is the friction-adjusted level. If y_i exceeds y_(i+1), only exposed
// immobile rock can remain there. Raise a pool to the next saddle. If that
// saddle stands above a second depression, spill first into this depression,
// merging only after it fills to saddle height. The final cell is closed.
static int pour(double *y, int n, int i, double &vol, double cap) {
    int j=i;
    double h=y[i];
    while (vol>0. && h<cap) {
        if (j+1<n && y[j+1]<h) {
            int p=pour(y,n,j+1,vol,h);
            if (vol<=0.) break;
            j=p;
            continue;
        }
        double limit=j+1<n ? min(cap,y[j+1]) : cap;
        double d=(limit-h)*(j-i+1);
        if (d>=vol) {
            h+=vol/(j-i+1);
            vol=0.;
            break;
        }
        vol-=d;
        h=limit;
        if (h==cap) break;
        ++j;
    }
    std::fill(y+i,y+j+1,h);
    return j;
}

extern "C" int settle(int n, double dx, double mu, const double *base,
                      const double *mobile, double *out) {
    if (n<=0 || n>20000 || mu<0. || dx<=0.) return -1;
    for (int i=n-1; i>=0; --i) {
        if (!std::isfinite(base[i]+mobile[i]) || mobile[i]<0.) return -2;
        out[i]=base[i]+mu*dx*i;
        double stock=mobile[i];
        if (stock>0.) pour(out,n,i,stock,std::numeric_limits<double>::infinity());
    }
    for (int i=0; i<n; ++i) out[i]-=base[i]+mu*dx*i;
    return 0;
}
