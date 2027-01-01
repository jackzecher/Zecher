// Isolated candidate. Same four passes, piecewise-linear coastline and
// cross-shore potential as form.py shoreface(). Search only up to saturation.
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <vector>
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize("no-fast-math","fp-contract=off")
#endif
namespace shore_distance {
struct Point { double x,y; };
struct Tree {
    struct Box {double x0,x1,y0,y1;};
    std::vector<Point> points;
    std::vector<Box> limits;
    void build(int a,int b,int axis){
        int m=(a+b)>>1;
        Box box{points[a].x,points[a].x,points[a].y,points[a].y};
        for(int i=a+1;i<b;i++){
            box.x0=std::min(box.x0,points[i].x); box.x1=std::max(box.x1,points[i].x);
            box.y0=std::min(box.y0,points[i].y); box.y1=std::max(box.y1,points[i].y);
        }
        limits[m]=box;
        if(b-a<=10)return;
        axis=(box.x1-box.x0>box.y1-box.y0)?0:1;
        auto less=[axis](Point u,Point v){return axis?u.y<v.y:u.x<v.x;};
        std::nth_element(points.begin()+a,points.begin()+m,points.begin()+b,less);
        build(a,m,1-axis);build(m+1,b,1-axis);
    }
    double query(int a,int b,int axis,double x,double y,double best)const{
        const Box &box=limits[(a+b)>>1];
        double gx=std::max(0.,std::max(x-box.x1,box.x0-x)), gy=std::max(0.,std::max(y-box.y1,box.y0-y));
        if(gx*gx+gy*gy>=best)return best;
        if(b-a<=10){
            for(int i=a;i<b;i++){
                double dx=x-points[i].x,dy=y-points[i].y;
                best=std::min(best,dx*dx+dy*dy);
            }
            return best;
        }
        int m=(a+b)>>1;
        double dx=x-points[m].x,dy=y-points[m].y;
        best=std::min(best,dx*dx+dy*dy);
        axis=(box.x1-box.x0>box.y1-box.y0)?0:1;
        double gap=axis?dy:dx;
        if(gap<0){
            best=query(a,m,1-axis,x,y,best);
            if(gap*gap<best)best=query(m+1,b,1-axis,x,y,best);
        } else{
            best=query(m+1,b,1-axis,x,y,best);
            if(gap*gap<best)best=query(a,m,1-axis,x,y,best);
        }
        return best;
    }
};
}
extern "C" int shoreface_fast(int N,const int *p,const int *nb,const double *xy,
    const double *bed,double sea,const uint8_t *zone,double *pot){
    using std::vector;
    vector<double> a(N),b(N),w(N);
    for(int i=0;i<N;i++){
        a[i]=bed[i]>=sea?1.:0.;
        w[i]=.5/(p[i+1]-p[i]);
        pot[i]=0.;
    }
    for(int r=0;r<4;r++){
        for(int i=0;i<N;i++){
            double sum=0.;
            for(int e=p[i];e<p[i+1];e++)sum+=a[nb[e]];
            b[i]=.5*a[i]+w[i]*sum;
        }
        a.swap(b);
    }
    shore_distance::Tree tree;
    for(int i=0;i<N;i++)a[i]-=.5;
    for(int i=0;i<N;i++)if(a[i]<0.)for(int e=p[i];e<p[i+1];e++){
        int j=nb[e];
        if(a[j]<0)continue;
        double t=a[i]/(a[i]-a[j]);
        tree.points.push_back({xy[2*i]+t*(xy[2*j]-xy[2*i]),xy[2*i+1]+t*(xy[2*j+1]-xy[2*i+1])});
    }
    int n=tree.points.size();
    if(n==0)return 0;
    tree.limits.resize(n);tree.build(0,n,0);
    for(int i=0;i<N;i++)if(zone[i]){
        double R=a[i]<0.?1500.:60.;
        double d=std::sqrt(tree.query(0,n,0,xy[2*i],xy[2*i+1],R*R));
        pot[i]=a[i]<0.?.11*std::pow(d,2./3.):-0.05*d;
    }
    return n;
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
