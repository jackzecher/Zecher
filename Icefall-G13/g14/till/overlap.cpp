// Exact-by-geometry projection of cell averages onto lumped linear triangle nodes.
// Coordinates inside a clipped polygon retain the three original barycentric
// basis values. Integrating each basis needs just area and the first moments.
#include <algorithm>
#include <cmath>
#include <vector>
using std::max;
using std::min;

namespace {
struct Point {double v[5];};
int clip(const Point* poly, int n, Point* next, int axis, double coordinate, int keep){
    int count=0;
    for(int j=0;j<n;j++){
        const Point &a=poly[j],&b=poly[(j+1)%n];
        const double da=keep*(a.v[axis]-coordinate),db=keep*(b.v[axis]-coordinate);
        if(da>=0.)next[count++]=a;
        if((da>0. && db<0.) || (da<0. && db>0.)){
            double t=da/(da-db);
            for(int k=0;k<5;k++)next[count].v[k]=a.v[k]+t*(b.v[k]-a.v[k]);
            next[count++].v[axis]=coordinate;
        }
    }
    return count;
}
}

extern "C" int cell_to_vertex(int m,double dx,int fields,const double *raster,
        int n,int count,const double *xy,const int *tri,const double *area,
        double *dest,double *receipt){
    if(m<=0||dx<=0.||fields<=0||n<=0||count<=0)return -1;
    std::vector<double> received(n,0.),sent(m*m,0.);
    std::fill(dest,dest+n*fields,0.);
    for(int t=0;t<count;t++){
        const int *idx=tri+3*t;
        Point corners[3]={};
        int lo[2]={m,m},hi[2]={0,0};
        for(int j=0;j<3;j++){
            if(idx[j]<0||idx[j]>=n)return -2;
            corners[j].v[2+j]=1.;
            for(int a=0;a<2;a++){
                double x=corners[j].v[a]=xy[2*idx[j]+a];
                int p=min(m-1,max(0,int(std::floor(x/dx))));
                lo[a]=min(lo[a],p);
                hi[a]=max(hi[a],p);
            }
        }
        for(int y=lo[1];y<=hi[1];y++)for(int x=lo[0];x<=hi[0];x++){
            // Intersecting one convex polygon with four half planes adds
            // at most four vertices. Strict crossings avoid duplicate corners.
            Point a[12],b[12];
            int r=clip(corners,3,a,0,x*dx,1);
            r=clip(a,r,b,0,(x+1)*dx,-1);
            r=clip(b,r,a,1,y*dx,1);
            r=clip(a,r,b,1,(y+1)*dx,-1);
            const int cell=y*m+x;
            for(int h=1;h+1<r;h++){
                auto &p=b[0].v,&q=b[h].v,&z=b[h+1].v;
                double u=std::abs((q[0]-p[0])*(z[1]-p[1])-(z[0]-p[0])*(q[1]-p[1]))/6.;
                for(int j=0;j<3;j++){
                    double w=u*(p[2+j]+q[2+j]+z[2+j]);
                    if(w==0.)continue;
                    if(w<0.||!std::isfinite(w))return -3;
                    int i=idx[j];
                    received[i]+=w;
                    sent[cell]+=w;
                    for(int k=0;k<fields;k++)dest[k*n+i]+=w*raster[k*m*m+cell];
                }
            }
        }
    }
    receipt[0]=receipt[1]=0.;
    for(int j=0;j<m*m;j++)
        receipt[0]=max(receipt[0],std::abs(sent[j]/(dx*dx)-1.));
    for(int i=0;i<n;i++){
        if(area[i]<=0.||received[i]<=0.)return -4;
        receipt[1]=max(receipt[1],std::abs(received[i]/area[i]-1.));
        for(int k=0;k<fields;k++)dest[k*n+i]/=area[i];
    }
    return 0;
}
