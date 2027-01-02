// Offline TIN observer. Linear fields integrated on fixed north-up rectangular bins.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
#include "../../../engine/project.cpp"

namespace shelf {
using Pt = ::V;
struct Vertex { double x,y,a,b; };

double side(const Vertex& p,int k,double bound) {
    double d=(k<2?p.x:p.y)-bound;
    return k%2?-d:d;
}
int clip(const Vertex* p,int m,Vertex* out,int k,double bound) {
    int n=0;
    for(int j=0;j<m;j++){
        const Vertex& a=p[j];
        const Vertex& b=p[(j+1)%m];
        double u=side(a,k,bound),v=side(b,k,bound);
        if(u>=0.)out[n++]=a;
        if((u<0. && v>0.)||(u>0. && v<0.)){
            double w=u/(u-v);
            out[n++]={a.x+w*(b.x-a.x),a.y+w*(b.y-a.y),
                      a.a+w*(b.a-a.a),a.b+w*(b.b-a.b)};
        }
    }
    return n;
}
int cell(double u,int n,double pitch){
    return std::clamp(int(std::floor(u/pitch)),0,n-1);
}
template<class U> double cross(U p,U a,U b){
    return (a.x-p.x)*(b.y-p.y)-(a.y-p.y)*(b.x-p.x);
}

// The input domain is [0, n pitch]². Values returned are area and field integrals.
extern "C" int integrate(int n,double pitch,int nt,const Pt* p,const int* t,
                         int fields,const double** z,double* v) {
    const int size=n*n;
    for(int j=0;j<nt;j++){
        const int* r=t+3*j;
        const Pt a=p[r[0]],b=p[r[1]],c=p[r[2]];
        if(cross(a,b,c)<=0.)return -1;
        const int xl=cell(std::min({a.x,b.x,c.x}),n,pitch);
        const int xh=cell(std::max({a.x,b.x,c.x}),n,pitch);
        const int yl=cell(std::min({a.y,b.y,c.y}),n,pitch);
        const int yh=cell(std::max({a.y,b.y,c.y}),n,pitch);
        for(int y=yl;y<=yh;y++)for(int x=xl;x<=xh;x++){
            Vertex q[12]={{a.x,a.y,1,0},{b.x,b.y,0,1},{c.x,c.y,0,0}},w[12];
            int m=clip(q,3,w,0,x*pitch);
            m=clip(w,m,q,1,(x+1)*pitch);
            m=clip(q,m,w,2,y*pitch);
            m=clip(w,m,q,3,(y+1)*pitch);
            if(m<3)continue;
            double A=0.,l=0.,h=0.;
            for(int k=1;k+1<m;k++){
                const double area=.5*std::abs(cross(q[0],q[k],q[k+1]));
                A+=area;
                l+=area*(q[0].a+q[k].a+q[k+1].a)/3.;
                h+=area*(q[0].b+q[k].b+q[k+1].b)/3.;
            }
            const int ix=(n-y-1)*n+x;
            v[ix]+=A;
            for(int f=0;f<fields;f++)
                v[(f+1)*size+ix]+=z[f][r[0]]*l+z[f][r[1]]*h+z[f][r[2]]*(A-l-h);
        }
    }
    return 0;
}

// Find points in old triangles. Check all points including boundary vertices.
extern "C" int locate(double width,int nt,const Pt* p,const int* t,int n,const Pt* q,
                      int nf,const double** z,double** out,double* uncertainty) {
    int m=std::max(10,int(std::sqrt(nt/4.)));
    double dx=width/m;
    std::vector<std::vector<int>> index(m*m);
    std::vector<char> seen(n,0);
    for(int k=0;k<n;k++)index[cell(q[k].x,m,dx)+m*cell(q[k].y,m,dx)].push_back(k);
    // When supplied, compare the strict result to every plausible near-edge choice
    // from the original 1e-6 locator tolerance on these archived triangles.
    double eps=uncertainty?1.0001e-6:2.e-10;
    double pad=3.*eps*width;
    int hits=0;
    for(int j=0;j<nt;j++){
        const int* r=t+3*j;
        const Pt a=p[r[0]],b=p[r[1]],c=p[r[2]];
        double det=cross(a,b,c);
        if(det<=0.)return -1;
        int x0=cell(std::min({a.x,b.x,c.x})-pad,m,dx);
        int x1=cell(std::max({a.x,b.x,c.x})+pad,m,dx);
        int y0=cell(std::min({a.y,b.y,c.y})-pad,m,dx);
        int y1=cell(std::max({a.y,b.y,c.y})+pad,m,dx);
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            for(int k:index[y*m+x]){
                if(!uncertainty && seen[k])continue;
                double u=cross(a,q[k],c)/det,v=cross(a,b,q[k])/det,w=1.-u-v;
                if(std::min({w,u,v})<-eps)continue;
                if(std::abs(a.x*w+b.x*u+c.x*v-q[k].x)>1.e-6||
                   std::abs(a.y*w+b.y*u+c.y*v-q[k].y)>1.e-6)return -2;
                for(int f=0;f<nf;f++) {
                    double value=z[f][r[0]]*w+z[f][r[1]]*u+z[f][r[2]]*v;
                    if(uncertainty)uncertainty[f]=std::max(uncertainty[f],std::abs(value-out[f][k]));
                    else out[f][k]=value;
                }
                if(!seen[k]){seen[k]=1;hits++;}
            }
        }
    }
    return hits;
}

// Existing conservative transfer, divided into strips to limit the size of each sparse matrix.
// All old triangles touching any new triangle in a strip remain in that projection.
extern "C" int strips(double width,int count,const Pt* p,const int* t,int nt,
                      const Pt* q,const int* u,int nu,int n,int nf,
                      const double** z,double** dest) {
    int total=0;
    constexpr int bands=14;
    std::vector<int> lookup(n,-1);
    for(int band=0;band<bands;band++){
        std::vector<Pt> local;
        std::vector<int> back,tri,old;
        double lo=width,hi=0.;
        for(int j=0;j<nu;j++){
            auto r=u+3*j;
            if(cell((q[r[0]].y+q[r[1]].y+q[r[2]].y)/3.,bands,width/bands)!=band)continue;
            total++;
            for(int k=0;k<3;k++){
                int i=r[k];
                if(lookup[i]<0){
                    lookup[i]=(int)local.size();local.push_back(q[i]);back.push_back(i);
                    lo=std::min(lo,q[i].y);hi=std::max(hi,q[i].y);
                }
                tri.push_back(lookup[i]);
            }
        }
        if(!tri.size())continue;
        for(int j=0;j<nt;j++){
            auto r=t+3*j;
            if(std::max({p[r[0]].y,p[r[1]].y,p[r[2]].y})<lo||
               std::min({p[r[0]].y,p[r[1]].y,p[r[2]].y})>hi)continue;
            old.insert(old.end(),r,r+3);
        }
        std::vector<std::vector<double>> v(nf,std::vector<double>(local.size()));
        std::vector<double*> out(nf);
        for(int k=0;k<nf;k++)out[k]=v[k].data();
        const int bins=std::max(30,int(std::sqrt(count)));
        project(bins,width/bins,old.size()/3,p,old.data(),tri.size()/3,local.data(),tri.data(),
                local.size(),nf,z,out.data());
        for(int k=0;k<(int)back.size();k++){
            lookup[back[k]]=-1;
            for(int f=0;f<nf;f++)dest[f][back[k]]+=out[f][k];
        }
    }
    return total;
}

extern "C" void defect(const Pt* p,const int* t,int nt,const double* z,double* r) {
    for(int j=0;j<nt;j++){
        auto u=t+3*j;
        double a=cross(p[u[0]],p[u[1]],p[u[2]])/24.;
        double sum=z[u[0]]+z[u[1]]+z[u[2]];
        for(int k=0;k<3;k++)r[u[k]]-=(sum+z[u[k]])*a;
    }
}
}
