// The sand-spreading system (area on the diagonal plus symmetric links) solved by conjugate gradients with a multigrid preconditioner.
// Points are grouped by their strongest links, about four to a group, again and again until few are left. Each pass smooths on every level.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <queue>
typedef int I;typedef double D;
using std::vector;using std::max;using std::min;
typedef float F;
struct Level{I n;vector<I> q,J;vector<D> C,d;vector<I> g;      // links C>0 stand for -C off the diagonal; g = group of each point on the next level
             vector<D> x,b,r;vector<F> c,i,X,B;};
struct Grid{
  vector<Level> L;vector<D> low;I m=0;                            // dense factor of the last level
  static void pair(const Level&a,vector<I>&g,I&n){                // join each point to its strongest free neighbour, smallest diagonal first come
    g.assign(a.n,-1);n=0;
    for(I i=0;i<a.n;i++){if(g[i]>=0)continue;I b=-1;D s=0;D all=0;for(I k=a.q[i];k<a.q[i+1];k++){D c=a.C[k];all=max(all,c);if(g[a.J[k]]<0&&a.J[k]!=i&&c>s){s=c;b=a.J[k];}}
      if(b>=0&&s>=.25*all&&s>1e-3*a.d[i]){g[i]=g[b]=n++;}else if(all>1e-3*a.d[i]){                                                     // no free partner: join the strongest neighbour's group
        D t=0;I h=-1;for(I k=a.q[i];k<a.q[i+1];k++)if(g[a.J[k]]>=0&&a.C[k]>t){t=a.C[k];h=g[a.J[k]];}g[i]=h>=0?h:n++;}
      else g[i]=n++;}
  }
  static Level merge(const Level&a,const vector<I>&g,I n){
    Level o;o.n=n;o.q.assign(n+1,0);o.d.assign(n,0);vector<I> s(n+1,0),e(a.n);for(I i=0;i<a.n;i++)s[g[i]+1]++;for(I i=0;i<n;i++)s[i+1]+=s[i];{vector<I> t(s);for(I i=0;i<a.n;i++)e[t[g[i]]++]=i;}
    vector<I> at(n,-1);o.J.reserve(a.J.size()/2);o.C.reserve(a.J.size()/2);
    for(I c=0;c<n;c++){I z=o.J.size();D in=0;for(I t=s[c];t<s[c+1];t++){I i=e[t];o.d[c]+=a.d[i];for(I k=a.q[i];k<a.q[i+1];k++){I h=g[a.J[k]];if(h==c){in+=a.C[k];continue;}if(at[h]<z){at[h]=o.J.size();o.J.push_back(h);o.C.push_back(a.C[k]);}else o.C[at[h]]+=a.C[k];}}
      o.d[c]-=in;o.q[c+1]=o.J.size();}
    return o;
  }
  Grid(I n,const vector<I>&q,const vector<I>&J,const vector<D>&C,const vector<D>&d){
    L.push_back({n,q,J,C,d,{},{},{},{}});
    while(L.back().n>300&&L.size()<14){vector<I> g,h;I a,b;pair(L.back(),g,a);Level t=merge(L.back(),g,a);pair(t,h,b);if(b>.8*L.back().n)break;L.back().g.resize(L.back().n);for(I i=0;i<L.back().n;i++)L.back().g[i]=h[g[i]];L.push_back(merge(t,h,b));}
    for(auto&a:L){a.c.assign(a.C.begin(),a.C.end());a.i.resize(a.n);for(I i=0;i<a.n;i++)a.i[i]=1./a.d[i];a.X.assign(a.n,0);a.B.assign(a.n,0);}
    Level&a=L.back();m=a.n;if(m<=1500){low.assign((size_t)m*m,0);for(I i=0;i<m;i++){low[(size_t)i*m+i]=a.d[i];for(I k=a.q[i];k<a.q[i+1];k++)low[(size_t)i*m+a.J[k]]-=a.C[k];}
      for(I j=0;j<m;j++){D s=low[(size_t)j*m+j];for(I k=0;k<j;k++)s-=low[(size_t)j*m+k]*low[(size_t)j*m+k];s=sqrt(s);low[(size_t)j*m+j]=s;for(I i=j+1;i<m;i++){D t=low[(size_t)i*m+j];for(I k=0;k<j;k++)t-=low[(size_t)i*m+k]*low[(size_t)j*m+k];low[(size_t)i*m+j]=t/s;}}}
    else m=0;
  }
  float push=1.5f;int once=1;
  void cycle(size_t l,int w){
    Level&a=L[l];const I n=a.n;const I*q=a.q.data(),*J=a.J.data();const F*c=a.c.data(),*v=a.i.data();F*x=a.X.data();const F*b=a.B.data();
    if(l+1==L.size()){
      if(m){vector<D> y(m);for(I i=0;i<m;i++){D t=b[i];for(I k=0;k<i;k++)t-=low[(size_t)i*m+k]*y[k];y[i]=t/low[(size_t)i*m+i];}for(I i=m-1;i>=0;i--){D t=y[i];for(I k=i+1;k<m;k++)t-=low[(size_t)k*m+i]*y[k];y[i]=t/low[(size_t)i*m+i];}for(I i=0;i<m;i++)x[i]=y[i];}
      else{std::fill(x,x+n,0.f);for(int s=0;s<20;s++){for(I i=0;i<n;i++)sweep(i,q,J,c,v,x,b);for(I i=n-1;i>=0;i--)sweep(i,q,J,c,v,x,b);}}
      return;}
    // first sweep from zero, going up in number: only earlier points matter
    for(I i=0;i<n;i++){F t=b[i];for(I k=q[i];k<q[i+1];k++)if(J[k]<i)t+=c[k]*x[J[k]];x[i]=t*v[i];}
    Level&o=L[l+1];const I*g=a.g.data();const int visits=l==0?once:w;
    for(int t=0;t<visits;t++){
      std::fill(o.B.begin(),o.B.end(),0.f);
      for(I i=0;i<n;i++){F s=b[i]-x[i]*F(a.d[i]);for(I k=q[i];k<q[i+1];k++)s+=c[k]*x[J[k]];o.B[g[i]]+=s;}
      cycle(l+1,w);
      for(I i=0;i<n;i++)x[i]+=push*o.X[g[i]];
      if(t+1<visits){for(I i=n-1;i>=0;i--)sweep(i,q,J,c,v,x,b);for(I i=0;i<n;i++)sweep(i,q,J,c,v,x,b);}
    }
    for(I i=n-1;i>=0;i--)sweep(i,q,J,c,v,x,b);
  }
  static inline void sweep(I i,const I*q,const I*J,const F*c,const F*v,F*x,const F*b){F t=b[i];for(I k=q[i];k<q[i+1];k++)t+=c[k]*x[J[k]];x[i]=t*v[i];}
  void solve(const vector<D>&r,vector<D>&z,int w){Level&a=L[0];for(I i=0;i<a.n;i++)a.B[i]=r[i];cycle(0,w);for(I i=0;i<a.n;i++)z[i]=a.X[i];}
};
