// Intersection quadrature of two P1 triangulations on the same square domain.
// Integrate old basis x new basis exactly over a polygon's triangle fan.
// Each new vertex touches a small, variable stencil of old vertices.
#include <vector>
#include <algorithm>
#include <cmath>
using namespace std;
struct V{double x,y;
 V operator-(V b)const{return {x-b.x,y-b.y};}
 V operator+(V b)const{return {x+b.x,y+b.y};}
 V operator*(double a)const{return {x*a,y*a};}
};
double cross(V a,V b){return a.x*b.y-a.y*b.x;}
struct T{
 V p[3];double l,h,b,t,det;int x0,x1,y0,y1;
 T(const V*z,const int*q,double dx,int n){
  for(int a=0;a<3;a++)p[a]=z[q[a]];
  l=min({p[0].x,p[1].x,p[2].x});h=max({p[0].x,p[1].x,p[2].x});
  b=min({p[0].y,p[1].y,p[2].y});t=max({p[0].y,p[1].y,p[2].y});
  det=cross(p[1]-p[0],p[2]-p[0]);
  x0=min(n-1,int(l/dx));x1=min(n-1,int(h/dx));y0=min(n-1,int(b/dx));y1=min(n-1,int(t/dx));
 }
 void bary(V a,double*w)const{
  w[1]=cross(a-p[0],p[2]-p[0])/det;w[2]=cross(p[1]-p[0],a-p[0])/det;w[0]=1-w[1]-w[2];
 }
};
extern "C" void project(int n,double dx,int no,const V*old,const int*ot,int nn,const V*next,const int*nt,int count,int fields,const double**src,double**dst){
 vector<vector<int>> hash(n*n);vector<T> cells;cells.reserve(no);
 for(int j=0;j<no;j++){
  cells.emplace_back(old,ot+3*j,dx,n);auto &c=cells.back();
  for(int y=c.y0;y<=c.y1;y++)for(int x=c.x0;x<=c.x1;x++)hash[y*n+x].push_back(j);
 }
 vector<vector<pair<int,double>>> rows(count);
 for(int t=0;t<nn;t++){
  T a(next,nt+3*t,dx,n);
  for(int y=a.y0;y<=a.y1;y++)for(int x=a.x0;x<=a.x1;x++)
   for(int j:hash[y*n+x]){
    const T&b=cells[j];
    if(b.l>=a.h||a.l>=b.h||b.b>=a.t||a.b>=b.t||x!=max(a.x0,b.x0)||y!=max(a.y0,b.y0))continue;
    V v[2][12];int m=3;
    for(int k=0;k<3;k++)v[0][k]=a.p[k];
    for(int k=0;k<3&&m>=3;k++){
      V start=b.p[k],e=b.p[(k+1)%3]-start;
      V*in=v[k%2],*out=v[1-k%2]; int z=0;
      for(int i=0;i<m;i++){
       V u=in[i],w=in[(i+1)%m];double d0=cross(e,u-start),d1=cross(e,w-start);
       if(d0>=0.)out[z++]=u;
       if((d0>0.&&d1<0.)||(d0<0.&&d1>0.))out[z++]=u+(w-u)*(d0/(d0-d1));
      }
      m=z;
    }
    if(m<3)continue;
    double W[3][3]={};
    for(int k=1;k+1<m;k++){
      V p[3]={v[1][0],v[1][k],v[1][k+1]};
      double scale=std::abs(cross(p[1]-p[0],p[2]-p[0]))/24.;
      double A[3][3],B[3][3];
      for(int r=0;r<3;r++){a.bary(p[r],A[r]);b.bary(p[r],B[r]);}
      for(int r=0;r<3;r++)for(int s=0;s<3;s++){
       double val=(A[0][r]+A[1][r]+A[2][r])*(B[0][s]+B[1][s]+B[2][s]);
       for(int q=0;q<3;q++)val+=A[q][r]*B[q][s];
       W[r][s]+=scale*val;
      }
    }
    for(int r=0;r<3;r++){
     auto &row=rows[nt[3*t+r]];
     for(int s=0;s<3;s++){
      int idx=ot[3*j+s];bool found=false;
      for(auto &pair:row)if(pair.first==idx){pair.second+=W[r][s];found=true;break;}
      if(!found)row.emplace_back(idx,W[r][s]);
     }
    }
   }
 }
 for(int i=0;i<count;i++)for(int f=0;f<fields;f++){
   double val=0;for(auto &entry:rows[i])val+=max(0.,entry.second)*src[f][entry.first];dst[f][i]=val;
 }
}
