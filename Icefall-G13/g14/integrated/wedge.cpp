// Solve the binary virtual-work screen on a conforming refinement.
// lift.cpp supplies vertex identities and the parent triangle geometry only.
#include "lift.cpp"
#include <numeric>
#include <tuple>
using root::require;
namespace wedge {
constexpr double tiny=1.e-12;
struct Arc {int previous,to;double capacity;};
struct Cut {
    int n,s,t;
    std::vector<int> head,current,level,order;
    std::vector<Arc> arcs;
    explicit Cut(int nodes):n(nodes),s(n),t(n+1),head(n+2,-1),current(n+2),
        level(n+2),order(n+2){arcs.reserve(size_t(n)*5);}
    void edge(int i,int j,double flow,double back=0.){
        require(i!=j&&i>=0&&i<=t&&j>=0&&j<=t&&flow>=0&&back>=0,"invalid edge");
        int k=static_cast<int>(arcs.size());
        arcs.push_back({head[i],j,flow});arcs.push_back({head[j],i,back});
        head[i]=k;head[j]=k+1;
    }
    bool layers(){
        std::fill(level.begin(),level.end(),-1);
        int end=1;order[0]=s;level[s]=0;
        for(int i=0;i<end;i++){
            int u=order[i];
            for(int k=head[u];k>=0;k=arcs[k].previous){
                const Arc &e=arcs[k];
                if(e.capacity>tiny&&level[e.to]<0){
                    level[e.to]=level[u]+1;
                    order[end++]=e.to;
                }
            }
        }
        return level[t]>=0;
    }
    double send(int u,double available){
        if(u==t)return available;
        for(int &k=current[u];k>=0;k=arcs[k].previous){
            Arc &e=arcs[k];
            if(e.capacity>tiny&&level[e.to]==level[u]+1){
                double f=send(e.to,std::min(available,e.capacity));
                if(f>tiny){e.capacity-=f;arcs[k^1].capacity+=f;return f;}
            }
        }
        return 0.;
    }
    double optimize(const std::vector<double>& unary){
        long double objective=0;
        for(int i=0;i<n;i++){
            double q=unary[i];
            if(q>0.){edge(s,i,q);objective+=q;}
            else if(q<0.)edge(i,t,-q);
        }
        while(layers()){
            require(level[t]<24000,"flow path too long");
            current=head;
            for(;;){
                double delta=send(s,std::numeric_limits<double>::max());
                if(delta<=tiny)break;
                objective-=delta;
            }
        }
        return double(objective);
    }
    bool active(int i) const{return level[i]>=0;}
};
struct Unit {double x,y,z;};
struct Cell {
    int f,b,c,down;
    Unit velocity;
    double force,area,thick,forest;
};
struct Boundary {
    root::ID a,b;
    int cell;
    double base,friction;
    bool operator<(const Boundary& z)const{
        return std::tie(a,b,cell)<std::tie(z.a,z.b,z.cell);
    }
    bool same(const Boundary &z)const{return a==z.a&&b==z.b;}
};
struct Link {int i,j;double force,norm;};
using Line=std::array<double,10>;
struct Model {
    root::Lattice &m;
    const double *deficit,*forest;
    double depth,weight,water,c,friction,root0,decay;
    double lateral,below,integral;
    std::vector<Cell> cells;
    std::vector<Boundary> edges;
    std::vector<Link> links;
    std::vector<double> solo;
    long double exposed=0.,eligible=0.,positive=0.;
    long long tested=0;
    Model(root::Lattice& mesh,const double *d,const double *r,const double *x):
        m(mesh),deficit(d),forest(r),depth(x[0]),weight(x[1]),water(x[2]),c(x[3]),
        friction(std::tan(x[4])),root0(x[5]),decay(x[6]),
        lateral(1-std::sin(x[4])),below(root0*std::exp(-decay*depth)),
        integral(-root0*std::expm1(-decay*depth)/decay){
        require(depth>0&&weight>=water&&water>=0.&&c>=0.&&x[4]>=0&&x[4]<1.56&&root0>=0&&decay>0,"material");
    }
    struct Sample {root::ID id;double loose,d,r;};
    void survey(int f){
        int n=m.n;
        auto t=m.tri+3*f;
        for(int i=0;i<3;i++)if(m.wet[t[i]])return;
        exposed+=m.areas[f];
        if(std::max({m.s[t[0]],m.s[t[1]],m.s[t[2]]})<depth)return;
        auto xy=m.xy,z=m.z;
        double dx=xy[2*t[1]]-xy[2*t[0]],dy=xy[2*t[1]+1]-xy[2*t[0]+1];
        double ex=xy[2*t[2]]-xy[2*t[0]],ey=xy[2*t[2]+1]-xy[2*t[0]+1];
        double h=z[t[1]]-z[t[0]],k=z[t[2]]-z[t[0]];
        double gx=(h*ey-k*dy)/(2*m.areas[f]),gy=(k*dx-h*ex)/(2*m.areas[f]);
        double slope=std::hypot(gx,gy);
        double cs=1/std::hypot(1.,slope),sn=cs*slope;
        double A=m.areas[f]/(n*n);
        const double length[3]={std::hypot(dx-ex,dy-ey)/n,std::hypot(ex,ey)/n,std::hypot(dx,dy)/n};
        // A uniform stock sufficient everywhere lets us discard an
        // unconditionally stable face without sampling its children.
        if((weight*depth*sn-(weight-water)*depth*cs*friction-c/cs)<=0.&&
            std::min({m.s[t[0]],m.s[t[1]],m.s[t[2]]})>=depth){
            eligible+=m.areas[f];tested+=n*n;return;
        }
        auto point=[&](int b,int u){
            auto blend=[&](const double *p){return ((n-b-u)*p[t[0]]+b*p[t[1]]+u*p[t[2]])/n;};
            return Sample{m.key({f,{n-b-u,b,u}}),blend(m.s),blend(deficit),blend(forest)};
        };
        auto child=[&](int b,int u,int down,const Sample& v0,const Sample& v1,const Sample& v2){
            if(std::min({v0.loose,v1.loose,v2.loose})<depth)return;
            eligible+=A;tested++;
            double H=std::max(0.,depth-(v0.d+v1.d+v2.d)/3.);
            double F=(v0.r+v1.r+v2.r)/3.;
            double excess=A*(weight*depth*sn-(weight*depth-water*H)*cs*friction-(c+below*F)/cs);
            if(excess<=0.)return;
            int id=int(cells.size());
            positive+=A;
            cells.push_back({f,b,u,down,{-cs*gx/slope,-cs*gy/slope,-sn},excess,A,H,F});
            auto side=[&](const Sample& a,const Sample& p,int j){
                double h=std::max(0.,depth-(a.d+p.d)*.5);
                double root=(a.r+p.r)*.5;
                double normal=.5*lateral*(weight*depth*depth-water*h*h)*cs*cs;
                edges.push_back({std::min(a.id,p.id),std::max(a.id,p.id),id,
                    length[j]*(c*depth+integral*root),length[j]*friction*normal});
            };
            // Downward triangle vertex order is the half-turn of an
            // upward child. The same local opposite-edge indices apply.
            side(v1,v2,0);side(v0,v2,1);side(v0,v1,2);
        };
        for(int u=0;u<n;u++)for(int b=0;b+u<n;b++){
            Sample i=point(b,u),j=point(b+1,u),k=point(b,u+1);
            child(b,u,0,i,j,k);
            if(b+u+1<n)child(b,u,1,point(b+1,u+1),k,j);
        }
    }
    void couple(){
        solo.resize(cells.size(),0.);
        std::sort(edges.begin(),edges.end());
        for(size_t k=0;k<edges.size();){
            const auto &e=edges[k++];
            if(k==edges.size()||!e.same(edges[k])){
                solo[e.cell]+=e.base+e.friction;
                continue;
            }
            const auto& g=edges[k++];
            require(e.cell!=g.cell&&(k==edges.size()||!e.same(edges[k])),"mesh incidence");
            require(std::abs(e.base-g.base)<1.e-8,"shared material");
            auto a=cells[e.cell].velocity,b=cells[g.cell].velocity;
            double d=std::hypot(a.x-b.x,a.y-b.y,a.z-b.z);
            double strength=(e.base+g.base+e.friction+g.friction)*.5;
            links.push_back({e.cell,g.cell,strength,std::min(2.,d)});
        }
        std::vector<Boundary>().swap(edges);
    }
    std::vector<Line> evaluate(double *stats){
        for(int f=0;f<m.F;f++)survey(f);
        couple();
        int n=int(cells.size());
        std::vector<double> unary(n);
        std::vector<int> parent(n);
        Cut network(n);
        for(int i=0;i<n;i++)unary[i]=cells[i].force-solo[i];
        for(auto e:links){
            double part=.5*e.norm*e.force;
            unary[e.i]-=part;unary[e.j]-=part;
            double cost=e.force-part;
            if(cost>0.)network.edge(e.i,e.j,cost,cost);
        }
        double dual=network.optimize(unary);
        std::iota(parent.begin(),parent.end(),0);
        auto find=[&](int i){
            while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}
            return i;
        };
        long double release=0.,drive=0.,barrier=0.,internal=0.;
        for(auto e:links){
            bool first=network.active(e.i),second=network.active(e.j);
            if(first&&second){
                int p=find(e.i),q=find(e.j);
                parent[std::max(p,q)]=std::min(p,q);
                internal+=e.force*e.norm;
            }else if(first||second)barrier+=e.force;
        }
        std::vector<Line> out;
        int groups=0;
        for(int i=0;i<n;i++)if(network.active(i)){
            const auto& a=cells[i];
            int p=find(i);
            if(i==p)groups++;
            release+=a.area;drive+=a.force;barrier+=solo[i];
            out.push_back({double(a.f),double(a.b),double(a.c),double(a.down),double(p),a.area,
                           a.force,a.thick,a.forest,solo[i]});
        }
        double diff=std::abs(dual-double(drive-barrier-internal));
        require(diff<=std::max(1.e-7,1.e-9*dual)&&dual>=-1.e-7,"cut residual");
        std::array<double,15> report={double(exposed),double(eligible),double(tested),double(positive),
            double(n),double(links.size()),double(release),double(out.size()),double(groups),
            double(drive),double(barrier),double(internal),dual,diff,double(release*depth)};
        std::copy(report.begin(),report.end(),stats);
        return out;
    }
};
}
extern "C" int64_t wedge_survey(int n,int faces,int nodes,const double *xy,const int *tri,
        const double *z,const double *stock,const uint8_t *wet,const double *depth,
        const double *forest,const double *param,double *stats,double **rows,char *error){
    try{
        root::Lattice mesh(n,faces,nodes,xy,tri,z,stock,wet);
        wedge::Model test(mesh,depth,forest,param);
        auto data=test.evaluate(stats);
        if(!data.empty()){
            *rows=static_cast<double*>(std::malloc(data.size()*sizeof(wedge::Line)));
            if(!*rows)throw std::bad_alloc();
            std::memcpy(*rows,data.data(),data.size()*sizeof(wedge::Line));
        }
        return data.size();
    }catch(const std::exception &e){
        std::strncpy(error,e.what(),254);error[254]=0;return -1;
    }
}
extern "C" double wedge_cut(int n,int pairs,const double *unary,const int *links,const double *cost,
        uint8_t *mask){
    wedge::Cut net(n);
    for(int k=0;k<pairs;k++)net.edge(links[2*k],links[2*k+1],cost[k],cost[k]);
    double result=net.optimize(std::vector<double>(unary,unary+n));
    for(int i=0;i<n;i++)mask[i]=net.active(i);
    return result;
}
