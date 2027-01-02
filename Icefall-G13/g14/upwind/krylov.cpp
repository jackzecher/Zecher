// C2 reference acceleration. Solve the same Newton correction using a
// column-preserving incomplete LU and right-preconditioned restarted GMRES.
#include <vector>
#include <cmath>
#include <algorithm>

namespace {
using std::vector;
using V=vector<double>;
struct Edge {int j; double out,in;};
struct Graph {
    int n;
    const int *a,*b;
    const double *out,*in,*area;
    int m;
    vector<int> p;
    vector<Edge> e;
    V diag;
    // Store each pair once in increasing index order. With negative
    // off-diagonals, out is -J[j,i] and in is -J[i,j].
    Graph(int n_,int m_,const int*i,const int*j,const double*u,const double*v,const double*A):
        n(n_),a(i),b(j),out(u),in(v),area(A),m(m_),p(n+1),e(m),diag(area,area+n) {
        for(int k=0;k<m;k++){
            p[a[k]+1]++;diag[a[k]]+=out[k];diag[b[k]]+=in[k];
        }
        for(int i=0;i<n;i++)p[i+1]+=p[i];
        auto cursor=p;
        for(int k=0;k<m;k++)e[cursor[a[k]]++]={b[k],out[k],in[k]};
    }
    bool factor(){
        for(int i=0;i<n;i++){
            if(!(diag[i]>0))return false;
            const double inv=1./diag[i];
            for(int q=p[i];q<p[i+1];q++){
                auto &f=e[q];
                const int j=f.j;
                const double o=inv*f.out,u=inv*f.in;
                diag[j]-=o*f.in;
                for(int y=q+1;y<p[i+1];y++){
                    const auto &h=e[y];
                    const int k=h.j,lo=std::min(j,k),hi=std::max(j,k);
                    const double jk=u*h.out, kj=o*h.in;
                    int r=p[lo];
                    while(r<p[lo+1]&&e[r].j!=hi)r++;
                    if(r==p[lo+1]){diag[j]-=jk;diag[k]-=kj;}
                    else if(j<k){e[r].out+=jk;e[r].in+=kj;}
                    else{e[r].in+=jk;e[r].out+=kj;}
                }
                f.out=o;f.in=u;
            }
            diag[i]=inv;
        }
        return true;
    }
    void prec(V&x)const{
        for(int i=0;i<n;i++){
            for(int k=p[i];k<p[i+1];k++)x[e[k].j]+=x[i]*e[k].out;
            x[i]*=diag[i];
        }
        for(int i=n-1;i>=0;i--)
            for(int k=p[i];k<p[i+1];k++)x[i]+=x[e[k].j]*e[k].in;
    }
    void mul(const V&x,V&y)const{
        for(int i=0;i<n;i++)y[i]=area[i]*x[i];
        for(int k=0;k<m;k++){
            double f=out[k]*x[a[k]]-in[k]*x[b[k]];
            y[a[k]]+=f;y[b[k]]-=f;
        }
    }
    double dot(const V&x,const V&y)const{
        double v=0;
        for(int j=0;j<n;j++)v+=x[j]*y[j];
        return v;
    }
    int solve(const double*r,double*answer,double tol){
        constexpr int K=28;
        V x(n),z(n),w(n);
        vector<V> Q(1,V(n));
        double scale=0;
        int its=0;
        for(int reset=0;reset<=18;reset++){
            mul(x,w);
            for(int i=0;i<n;i++)Q[0][i]=r[i]-w[i];
            double beta=std::sqrt(dot(Q[0],Q[0]));
            if(reset==0)scale=beta;
            if(beta<=tol*scale){
                std::copy(x.begin(),x.end(),answer);
                return its;
            }
            if(reset==18||!std::isfinite(beta))return -3;
            double H[K+1][K]={},c[K],s[K],t[K+1]={};
            t[0]=beta;
            for(double& f:Q[0])f/=beta;
            int used=0;
            for(int k=0;k<K;k++){
                its++;
                z=Q[k];prec(z);mul(z,w);
                for(int l=0;l<=k;l++){
                    double h=dot(w,Q[l]);H[l][k]=h;
                    for(int i=0;i<n;i++)w[i]-=h*Q[l][i];
                }
                double norm=std::sqrt(dot(w,w));
                H[k+1][k]=norm;
                for(int l=0;l<k;l++){
                    double y=H[l][k],v=H[l+1][k];
                    H[l][k]=c[l]*y+s[l]*v;
                    H[l+1][k]=c[l]*v-s[l]*y;
                }
                double h=std::hypot(H[k][k],norm);
                if(!(h>0))return -4;
                c[k]=H[k][k]/h;s[k]=norm/h;
                H[k][k]=h;
                t[k+1]=-s[k]*t[k];t[k]*=c[k];used++;
                if(std::abs(t[k+1])<=tol*scale||norm==0||k==K-1)break;
                if((int)Q.size()<=k+1)Q.emplace_back(n);
                for(int i=0;i<n;i++)Q[k+1][i]=w[i]/norm;
            }
            std::fill(z.begin(),z.end(),0.);
            for(int k=used-1;k>=0;k--){
                for(int j=k+1;j<used;j++)t[k]-=H[k][j]*t[j];
                t[k]/=H[k][k];
                for(int i=0;i<n;i++)z[i]+=Q[k][i]*t[k];
            }
            prec(z);for(int i=0;i<n;i++)x[i]+=z[i];
        }
        return -2;
    }
};
}
extern "C" int correction(int n,int m,const int*i,const int*j,const double*u,const double*v,
                           const double*A,const double*r,double*dx,double tol){
    for(int k=0;k<m;k++)if(i[k]<0||i[k]>=j[k]||j[k]>=n||u[k]<0||v[k]<0)return -5;
    Graph f(n,m,i,j,u,v,A);
    if(!f.factor())return -1;
    return f.solve(r,dx,tol);
}
