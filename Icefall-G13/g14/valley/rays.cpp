// Flow over *faces* of a continuous triangular surface. All coordinates are SI.
// The second half of this file observes sections. No bank data enter the walk.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <stdexcept>
#include <vector>
using std::vector;
using std::max;
using std::min;
struct P {double x,y;};
P operator+(P a,P b) {return {a.x+b.x,a.y+b.y};}
P operator-(P a,P b) {return {a.x-b.x,a.y-b.y};}
P operator*(double s,P a) {return {s*a.x,s*a.y};}
double dot(P a,P b){return a.x*b.x+a.y*b.y;}
double det(P a,P b){return a.x*b.y-a.y*b.x;}
double norm(P a){return std::sqrt(dot(a,a));}
int next(int e){return e%3==2?e-2:e+1;}
int prev(int e){return e%3==0?e+2:e-1;}
void check(bool ok,const char *why){if(!ok)throw std::runtime_error(why);}

struct Map {
    int n,m;
    const P *x;
    const double *z;
    const int *tri,*rec;
    const uint8_t *bare;
    vector<int> off,fan,twin;
    vector<P> down;
    vector<uint8_t> land;
    Map(int n,int m,const P*x,const double*z,const int*tri,const int*rec,const uint8_t*bare):
        n(n),m(m),x(x),z(z),tri(tri),rec(rec),bare(bare),off(n+1),fan(3*m),twin(3*m,-1),
        down(m),land(m) {
        for(int i=0; i<n; ++i) check(rec[i]>=0&&rec[i]<n,"receiver");
        for(int e=0;e<3*m;e++) {
            check(tri[e]>=0&&tri[e]<n,"triangle bounds");
            off[tri[e]+1]++;
        }
        for(int i=0;i<n;i++)off[i+1]+=off[i];
        auto cur=off;
        for(int e=0;e<3*m;e++)fan[cur[tri[e]]++]=e;
        for(int t=0;t<m;t++){
            int a=tri[3*t],b=tri[3*t+1],c=tri[3*t+2];
            P u=x[b]-x[a],v=x[c]-x[a];
            double d=det(u,v);
            check(d>0.,"triangle winding");
            double l=z[a]-z[b],r=z[a]-z[c];
            down[t]={(l*v.y-r*u.y)/d,(r*u.x-l*v.x)/d};
            land[t]=bare[a]&&bare[b]&&bare[c];
        }
        for(int e=0;e<3*m;e++) {
            int a=tri[e],b=tri[next(e)];
            for(int h=off[b];h<off[b+1];h++) {
                int k=fan[h];
                if(tri[next(k)]==a) {
                    check(twin[e]<0,"nonmanifold");
                    twin[e]=k;
                }
            }
        }
        for(int e=0;e<3*m;e++) if(twin[e]>=0)check(twin[twin[e]]==e,"asymmetric edge");
    }
    int edge(int i,int j)const{
        for(int q=off[i];q<off[i+1];q++){
            int e=fan[q];
            if(tri[next(e)]==j)return e;
            if(tri[prev(e)]==j)return prev(e);
        }
        throw std::runtime_error("missing receiver edge");
    }
    double height(int t,P p)const{
        int i=tri[3*t];
        return z[i]-dot(down[t],p-x[i]);
    }
    // First outgoing intersection with the incident triangle. Vectors are unit.
    int exit(int t,P p,P d,double &along,double &frac)const{
        int hit=-1;
        along=1.e100;
        for(int e=3*t;e<3*t+3;e++) {
            P a=x[tri[e]],v=x[tri[next(e)]]-a;
            double den=det(d,v);
            if(den<=1e-14*norm(v))continue;
            double l=det(v,p-a)/den;
            if(l<along){hit=e;along=l;frac=det(d,p-a)/den;}
        }
        check(hit>=0 && along>=-1.e-6 && frac>=-1.e-6 && frac<=1.+1.e-6,"no triangle exit");
        return hit;
    }
};
struct Leg {P start,end; int t; bool facet;};
struct Walk {
    int j,a,b,kind;
    double wa;
    vector<Leg> legs;
    // 0 retained interface, 1 downhill edge, 2 planes to a fold,
    // 3 planes to a boundary edge, 4 vertex hit, 5 degenerate flat stop.
    void trace(const Map &M,int i,bool use_planes){
        const auto x=M.x; const auto z=M.z; const auto tri=M.tri;
        legs.clear();
        int r=M.rec[i];
        j=a=b=r;wa=1.;kind=0;
        if(i==r)return;
        int f=M.edge(i,r);
        auto old=[&](){legs.clear();legs.push_back({x[i],x[r],f/3,false});};
        if(!use_planes||!M.bare[i]||!M.bare[r]||z[i]<=z[r]){old();return;}
        kind=1;
        int t=-1;
        double best=(z[i]-z[r])/norm(x[i]-x[r]);
        for(int h=M.off[i];h<M.off[i+1];h++){
            int e=M.fan[h],k=e/3;
            if(!M.land[k])continue;
            P d=M.down[k],u=x[tri[next(e)]]-x[i],v=x[tri[prev(e)]]-x[i];
            double slope=norm(d);
            if(slope>best*(1.+1.e-13)&&det(u,d)>1.e-12*slope*norm(u)&&
               det(d,v)>1.e-12*slope*norm(v)){best=slope;t=k;}
        }
        if(t<0){old();return;}
        P p=x[i];
        for(int count=0;count<M.m;count++){
            P d=(1./norm(M.down[t]))*M.down[t];
            double len=0.,u=0.;
            int e=M.exit(t,p,d,len,u);
            int l=tri[e],h=tri[next(e)];
            P v=x[h]-x[l];
            if(count==0 && z[l]<z[i] && z[h]<z[i] && u>0. && u<1.){
                a=l;b=h;wa=1.-u;
            }
            if(u<=1.e-11||u>=1.-1.e-11){
                j=u<.5?l:h;
                legs.push_back({p,x[j],t,true});kind=4;
                check(z[j]<z[i],"uphill vertex");
                return;
            }
            P end=x[l]+u*v;
            check(len>0.,"zero ray");
            legs.push_back({p,end,t,true});
            int other=M.twin[e];
            bool mobile=(other>=0&&M.land[other/3]);
            // A negative outward derivative admits transfer across this edge.
            if(mobile && det(v,M.down[other/3])< -1.e-13*norm(v)*norm(M.down[other/3])){
                p=end;t=other/3;continue;
            }
            if(z[l]==z[h]){old();j=r;kind=5;return;}
            j=z[l]<z[h]?l:h;
            check(z[j]<z[i],"uphill fold");
            legs.push_back({end,x[j],t,false});kind=mobile?2:3;
            return;
        }
        throw std::runtime_error("triangle cycle");
    }
    double length()const{double l=0.;for(auto e:legs)l+=norm(e.end-e.start);return l;}
};
struct Ray {double end,high,slope,breaks;};
Ray profile(const Map &M,int t,P p,P d,double length){
    double initial=M.height(t,p),high=initial,slope=0.;
    int n=0;
    double left=length;
    for(int it=0;it<M.m;it++){
        double dist=0.,u=0.;
        int e=M.exit(t,p,d,dist,u);
        if(n==0&&dist>1e-9)slope=-dot(M.down[t],d);
        if(dist>=left-1.e-9){
            double z=M.height(t,p+left*d);
            return {z,max(high,z),slope,double(n)};
        }
        int h=M.twin[e];
        check(h>=0,"profile crosses mesh boundary");
        p=p+dist*d;
        high=max(high,M.height(t,p));
        if(dist>1e-9)++n;
        left-=dist;t=h/3;
    }
    throw std::runtime_error("profile cycle");
}
static char last_error[512];
#define TRY try
#define CATCH catch(const std::exception &e){std::snprintf(last_error,sizeof(last_error),"%s",e.what());return -1;}
extern "C" {
const char *ray_error(){return last_error;}
int make_map(int n,int m,const P*x,const double*z,const int*t,const int*r,const uint8_t*b,Map**out)TRY{
    *out=new Map(n,m,x,z,t,r,b);return 0;
}CATCH
void release_map(Map* M){delete M;}
int graph(const Map *M,int *idx,double *values)TRY{
    Walk w{};
    for(int i=0;i<M->n;i++){
        w.trace(*M,i,true);
        double L=0.,F=0.;
        for(auto l:w.legs){
            L+=norm(l.end-l.start);
            if(l.facet)F+=norm(l.end-l.start);
        }
        *idx++=w.j;*idx++=w.a;*idx++=w.b;*idx++=w.kind;*idx++=int(w.legs.size());
        *values++=w.wa;*values++=L;*values++=F;
    }
    return 0;
}CATCH
int path(const Map *M,int i,int use,int size,double *out)TRY{
    check(i>=0&&i<M->n,"path index");
    Walk w{};
    w.trace(*M,i,use);
    if(size<int(w.legs.size()))return int(w.legs.size());
    for(auto l:w.legs){
        *out++=l.start.x; *out++=l.start.y; *out++=M->height(l.t,l.start);
        *out++=l.end.x; *out++=l.end.y; *out++=M->height(l.t,l.end);
        *out++=l.t; *out++=l.facet;
    }
    return int(w.legs.size());
}CATCH
int sections(const Map*M,int n,int use,const int*i,const double*f,const double*radius,int k,
             double *pos,Ray*out)TRY{
    Walk w{};
    for(int a=0;a<n;a++){
        check(i[a]>=0&&i[a]<M->n&&f[a]>0.&&f[a]<1.,"section index");
        w.trace(*M,i[a],use);
        double left=f[a]*w.length();
        bool found=false;
        for(auto l:w.legs){
            P v=l.end-l.start;
            double len=norm(v);
            if(left>len){left-=len;continue;}
            check(len>0.,"zero chord");
            P p=l.start+(left/len)*v;
            *pos++=p.x;*pos++=p.y;*pos++=M->height(l.t,p);*pos++=l.facet;
            P d={-v.y/len,v.x/len};
            for(int b=0;b<k;b++){
                check(*radius>0.,"section radius");
                *out++=profile(*M,l.t,p,(-1.)*d,*radius);
                *out++=profile(*M,l.t,p,d,*radius++);
            }
            found=true;break;
        }
        check(found,"missing station");
    }
    return 0;
}CATCH
// Independent forward routing and reverse ownership. order[] starts at the sea.
int accumulate(int n,const int *order,const int *a,const int*b,const double*wa,
               const uint8_t*sea,const double*local,double*flow,int*basin)TRY{
    vector<int> pos(n,-1);
    for(int k=0;k<n;k++){
        int i=order[k];
        check(i>=0&&i<n&&pos[i]<0,"invalid order");
        int u=a[i],v=b[i];
        check(u>=0&&v>=0&&u<n&&v<n&&wa[i]>=0.&&wa[i]<=1.,"graph edge");
        if(sea[i]){check(u==i&&v==i,"sea receiver");basin[i]=i;}
        else{
            check(pos[u]>=0&&pos[v]>=0,"order violation");
            basin[i]=basin[u]==basin[v]?basin[u]:-1;
        }
        pos[i]=k;
        flow[2*i]=local[2*i];flow[2*i+1]=local[2*i+1];
    }
    for(int k=n-1;k>=0;k--){
        int i=order[k];
        if(sea[i])continue;
        for(int h=0;h<2;h++){
            double q=flow[2*i+h];
            flow[2*a[i]+h]+=q*wa[i];
            if(wa[i]<1.)flow[2*b[i]+h]+=q*(1.-wa[i]);
        }
    }
    return 0;
}CATCH
}
// Keep the complete destination distribution for split sources. The fast path
// for a unique owner needs no allocation. Report source fidelity separately
// from the net change in totals at the mouths.
extern "C" int fidelity(int n,const int*order,const int*a,const int*b,const double*wa,
                const int*old,const int*owner,double *home,int *count)TRY{
    struct Pair {int k; double p;};
    vector<vector<Pair>> labels(n);
    size_t used=0;
    for(int t=0;t<n;t++){
        int i=order[t];
        if(owner[i]>=0){home[i]=double(old[i]==owner[i]);count[i]=1;continue;}
        auto &v=labels[i];
        auto add=[&](int j,double w){
            if(owner[j]>=0)v.push_back({owner[j],w});
            else for(auto m:labels[j])v.push_back({m.k,m.p*w});
        };
        add(a[i],wa[i]);add(b[i],1.-wa[i]);
        std::sort(v.begin(),v.end(),[](Pair a,Pair b){return a.k<b.k;});
        size_t k=0;
        for(auto m:v) {
            if(k&&v[k-1].k==m.k)v[k-1].p+=m.p;
            else v[k++]=m;
        }
        v.resize(k);
        used+=v.capacity();
        check(used<8000000,"label memory limit");
        count[i]=int(k);home[i]=0.;
        double total=0.;
        for(auto m:v){
            if(m.k==old[i])home[i]=m.p;
            check(m.p>0.,"label underflow");
            total+=m.p;
        }
        check(std::abs(total-1.)<1.e-11,"ownership");
    }
    return 0;
}CATCH
