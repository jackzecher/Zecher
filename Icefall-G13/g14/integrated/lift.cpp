// A sparse, conforming triangular lattice for one-year soil displacement.
// A node is an interior, a shared edge point or an original vertex.
#include <array>
#include <deque>
#include <vector>
#include <map>
#include <set>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <exception>
#include <stdexcept>
#include <limits>
#include <cstdlib>

namespace root {
using ID = int64_t;
using W = std::array<int,3>;
using Line = std::array<double,13>;
constexpr int side=129;
constexpr double tol=1.e-8;
struct Chart {int f; W w;};
struct Node {
    double x=0,y=0,bed=0,loose=0,area=0,delta=0,move=0;
    double lifted=0,landed=0;
    bool wet=false,queued=false;
    int last=-1;
    std::vector<Chart> faces;
    std::vector<ID> links;
    double h() const {return bed+delta;}
};
static void require(bool ok,const char *msg) {if(!ok)throw std::runtime_error(msg);}
struct Lattice {
    int n,F,N;
    const double *xy,*z,*s;
    const int *tri;
    const uint8_t *wet;
    std::vector<double> areas;
    std::vector<int> start,incident;
    std::map<ID,Node> nodes;
    Lattice(int n,int F,int N,const double* xy,const int *tri,const double *z,const double *s,const uint8_t *wet):
        n(n),F(F),N(N),xy(xy),z(z),s(s),tri(tri),wet(wet),areas(F),start(N+1,0),incident(3*F) {
        require(n>0&&n<side&&N>0&&F>0,"lattice size");
        for (int f=0;f<F;f++){
            auto t=tri+3*f;
            for(int j=0;j<3;j++){
                require(t[j]>=0&&t[j]<N,"face range");
                start[t[j]+1]++;
            }
            double ax=xy[2*t[0]],ay=xy[2*t[0]+1];
            double det=(xy[2*t[1]]-ax)*(xy[2*t[2]+1]-ay)-(xy[2*t[2]]-ax)*(xy[2*t[1]+1]-ay);
            require(det>0,"folded face");areas[f]=det*.5;
        }
        for(int j=1;j<=N;j++)start[j]+=start[j-1];
        auto next=start;
        for(int i=0;i<3*F;i++)incident[next[tri[i]]++]=i/3;
    }
    ID key(Chart p)const {
        const int *t=tri+p.f*3;
        for(int j=0;j<3;j++)if(p.w[j]==n)return t[j];
        for(int j=0;j<3;j++)if(!p.w[j]){
            int a=(j+1)%3,b=(j+2)%3;
            if(t[a]>t[b])std::swap(a,b);
            return -1-((ID(t[a])*N+t[b])*side+p.w[b]);
        }
        return N+(ID(p.f)*side+p.w[1])*side+p.w[2];
    }
    // Enumerate every incident parent exactly once at edges and corners.
    ID insert(Chart p) {
        require(p.f>=0&&p.f<F&&p.w[0]+p.w[1]+p.w[2]==n&&*std::min_element(p.w.begin(),p.w.end())>=0,"invalid chart");
        ID id=key(p);
        auto result=nodes.try_emplace(id);
        if(!result.second)return id;
        auto &v=result.first->second;
        const int *t=tri+3*p.f;
        int anchor=-1;
        for(int j=0;j<3;j++)if(p.w[j]){
            int i=t[j];
            if(anchor<0||i<anchor)anchor=i;
            v.x+=xy[2*i]*p.w[j];v.y+=xy[2*i+1]*p.w[j];
            v.bed+=z[i]*p.w[j];v.loose+=s[i]*p.w[j];
        }
        v.x/=n;v.y/=n;v.bed/=n;v.loose/=n;
        for(int pos=start[anchor];pos<start[anchor+1];pos++){
            int f=incident[pos];
            W w={0,0,0};
            for(int i=0;i<3;i++)for(int j=0;j<3;j++)if(tri[3*f+i]==t[j])w[i]=p.w[j];
            if(w[0]+w[1]+w[2]!=n)continue;
            v.faces.push_back({f,w});
            int zeros=(w[0]==0)+(w[1]==0)+(w[2]==0);
            int cells=zeros==2?1:(zeros==1?3:6);
            v.area+=cells*areas[f]/(3.*n*n);
            for(int k=0;k<3;k++)if(wet[tri[3*f+k]])v.wet=true;
        }
        require(v.area>0&&v.loose>=-1.e-10,"no cell support");
        return id;
    }
    const std::vector<ID>& links(ID i){
        auto &v=nodes.at(i);
        if(v.links.empty()){
            for(auto pose:v.faces)for(int a=0;a<3;a++)if(pose.w[a])
                for(int b=0;b<3;b++)if(b!=a){
                    Chart p=pose;p.w[a]--;p.w[b]++;
                    v.links.push_back(insert(p));
                }
            std::sort(v.links.begin(),v.links.end());
            v.links.erase(std::unique(v.links.begin(),v.links.end()),v.links.end());
        }
        return v.links;
    }
    std::vector<int> neighborhood(int face,double x,double y,double r)const{
        // All parent faces touching the box. No radius limit on gravity.
        std::set<int> seen;
        std::vector<int> near,stack{face};
        while(!stack.empty()){
            int f=stack.back();stack.pop_back();
            if(!seen.insert(f).second)continue;
            const int *t=tri+3*f;
            if(f!=face){
                double a=xy[2*t[0]],b=a,c=xy[2*t[0]+1],d=c;
                for(int j=1;j<3;j++){
                    double u=xy[2*t[j]],v=xy[2*t[j]+1];
                    a=std::min(a,u);b=std::max(b,u);c=std::min(c,v);d=std::max(d,v);
                }
                if(a>x+r||b<x-r||c>y+r||d<y-r)continue;
            }
            near.push_back(f);
            for(int j=0;j<3;j++)for(int k=start[t[j]];k<start[t[j]+1];k++)stack.push_back(incident[k]);
        }
        std::sort(near.begin(),near.end());
        return near;
    }
    std::set<ID> source(const std::vector<int> &near,double x,double y,double r){
        std::set<ID> selected;
        for(int f:near){
            const int *t=tri+3*f;
            for(int b=0;b<=n;b++)for(int c=0;c<=n-b;c++){
                int a=n-b-c;
                double dx=(a*xy[2*t[0]]+b*xy[2*t[1]]+c*xy[2*t[2]])/n-x;
                double dy=(a*xy[2*t[0]+1]+b*xy[2*t[1]+1]+c*xy[2*t[2]+1])/n-y;
                if(dx*dx+dy*dy<r*r)selected.insert(insert({f,{a,b,c}}));
            }
        }
        return selected;
    }
    // Barycentric deposition matches the transformed horizontal centroid.
    std::vector<std::pair<ID,double>> drop(const std::vector<int> &near,double x,double y){
        for(int f:near){
            const int *t=tri+3*f;
            double px=xy[2*t[0]],py=xy[2*t[0]+1];
            double u=xy[2*t[1]]-px,v=xy[2*t[1]+1]-py;
            double q=xy[2*t[2]]-px,w=xy[2*t[2]+1]-py;
            double b=((x-px)*w-(y-py)*q)*n/(2*areas[f]);
            double c=((y-py)*u-(x-px)*v)*n/(2*areas[f]);
            if(std::min({b,c,n-b-c})< -1.e-8)continue;
            b=std::max(0.,std::min(double(n),b));
            c=std::max(0.,std::min(n-b,c));
            int j=int(b),k=int(c);
            double a=b-j,d=c-k;
            std::vector<std::pair<ID,double>> result;
            auto add=[&](int p,int q,double wt){
                if(wt>0&&p+q<=n)result.push_back({insert({f,{n-p-q,p,q}}),wt});
            };
            if(a+d<=1.){
                add(j,k,1.-a-d);add(j+1,k,a);add(j,k+1,d);
            }else{
                add(j+1,k+1,a+d-1.);add(j+1,k,1.-d);add(j,k+1,1.-a);
            }
            double sum=0.,dx=0.,dy=0.;
            for(auto [id,wt]:result){
                const auto &node=nodes.at(id);
                sum+=wt;dx+=wt*(node.x-x);dy+=wt*(node.y-y);
            }
            require(std::abs(sum-1.)<1.e-10&&std::hypot(dx,dy)<1.e-7,"landing moment");
            return result;
        }
        throw std::runtime_error("unlocated landing");
    }
    void apply(const double *event,double *stats,double tangent,bool gravity){
        const int label=int(event[0]);
        const int f0=int(event[2]);
        const double x=event[4],y=event[5],theta=event[6]*(std::acos(-1.)/180.),volume=event[7];
        const double ux=std::cos(theta),uy=std::sin(theta);
        require(f0>=0&&f0<F&&std::isfinite(theta)&&std::isfinite(volume)&&tangent>0,"event input");
        if(volume<=0)return;
        double r=std::cbrt(3.*volume/std::acos(-1.));
        auto near=neighborhood(f0,x,y,2.*r);
        auto request=source(near,x,y,r);
        std::deque<ID> queue;
        std::set<ID> moved;
        std::map<ID,double> landed;
        double gross=0.,sink=0.,travel=0.,loss=0.,work=0.;
        double requested=0.,boundary=0.,missing=0.,deep=0.,peak=0.,vmax=0.,down=0.,radius=0.;
        double first_x=0.,first_y=0.,second_x=0.,second_y=0.;
        for(ID i:request){
            auto &v=nodes.at(i);
            double dx=v.x-x,dy=v.y-y;
            double d=.5*std::sqrt(std::max(0.,r*r-dx*dx-dy*dy));
            requested+=v.area*d;
            if(v.wet){boundary+=v.area*d;continue;}
            double cut=std::min(d,std::max(0.,v.loose+v.delta));
            missing+=(d-cut)*v.area;
            if(!cut)continue;
            double mass=cut*v.area,h=v.h()-.5*cut;
            gross+=mass;work-=mass*h;
            v.delta-=cut;v.lifted+=mass;v.last=label;
            deep=std::max(deep,cut);
            require(v.loose+v.delta>=-1.e-9,"rock cut");
            first_x+=mass*dx;first_y+=mass*dy;
            // Quarter turn in coordinates relative to the tangent ground.
            // The centre of a vertical column is half the cut below the top.
            double shift=r-.5*cut-(dx*ux+dy*uy);
            for(auto [j,wt]:drop(near,v.x+shift*ux,v.y+shift*uy))landed[j]+=mass*wt;
        }
        auto push=[&](ID id){
            auto &v=nodes.at(id);
            if(!v.queued&&v.move>0.){queue.push_back(id);v.queued=true;}
        };
        for(auto [j,mass]:landed){
            auto &v=nodes.at(j);
            work+=mass*v.h();
            if(v.wet){
                sink+=mass;second_x+=mass*(v.x-x);second_y+=mass*(v.y-y);
                continue;
            }
            double rise=mass/v.area;
            work+=.5*mass*rise;
            v.delta+=rise;v.move+=mass;moved.insert(j);
            v.last=label;peak=std::max(peak,rise);push(j);
        }
        size_t passes=0;
        while(gravity&&!queue.empty()){
            require(++passes<10000000,"gravity convergence");
            ID i=queue.front();queue.pop_front();
            auto &a=nodes.at(i);a.queued=false;
            if(a.move<=0.)continue;
            double best=0.,dist=0.,drop=0.;
            ID j=i;
            for(ID k:links(i)){
                const auto &b=nodes.at(k);
                double length=std::hypot(b.x-a.x,b.y-a.y);
                double e=a.h()-b.h()-tangent*length;
                if(e>best){best=e;dist=length;drop=a.h()-b.h();j=k;}
            }
            if(best<=tol)continue;
            auto &b=nodes.at(j);
            double rate=1./a.area+(b.wet?0.:1./b.area);
            double mass=std::min(a.move,best/rate);
            double fall=drop-.5*mass*rate;
            require(fall>0.&&mass>0.,"uphill transfer");
            travel+=mass*dist;loss+=mass*fall;
            a.move-=mass;a.delta-=mass/a.area;
            if(b.wet){
                sink+=mass;second_x+=mass*(b.x-x);second_y+=mass*(b.y-y);
            }else{
                b.move+=mass;b.delta+=mass/b.area;b.last=label;
                moved.insert(j);push(j);
            }
            // A falling source can destabilize any previously settled neighbor.
            for(ID k:links(i))push(k);
            push(i);
        }
        double deposit=0.;
        for(ID i:moved){
            auto &a=nodes.at(i);
            require(a.move>=0.&&a.loose+a.delta>=-1.e-9&&!a.wet,"deposit support");
            if(a.move>0.){
                if(gravity)for(ID j:links(i)){
                    auto &b=nodes.at(j);
                    double e=a.h()-b.h()-tangent*std::hypot(b.x-a.x,b.y-a.y);
                    vmax=std::max(vmax,e);
                }
                deposit+=a.move;a.landed+=a.move;
                second_x+=a.move*(a.x-x);second_y+=a.move*(a.y-y);
                radius=std::max(radius,std::hypot(a.x-x,a.y-y));
                down=std::max(down,a.move/a.area);
            }
            a.move=0.;a.queued=false;
        }
        require(vmax<=tol*1.001,"unstable deposit");
        require(std::abs(requested-boundary-missing-gross)<1.e-8,"root account");
        require(std::abs(gross-deposit-sink)<=std::max(1.e-8,1.e-10*gross),"transfer volume");
        std::array<double,19> result={r,requested,boundary,missing,gross,deposit,sink,work,loss,travel,
            second_x-first_x,second_y-first_y,deep,peak,down,radius,vmax,double(passes),double(request.size())};
        std::copy(result.begin(),result.end(),stats);
    }
    std::vector<Line> export_data(){
        // Include a complete zero ring for exact, camera-independent retriangulation.
        std::set<ID> active,halo;
        for(const auto &t:nodes)if(t.second.landed||t.second.lifted)active.insert(t.first);
        halo=active;
        for(ID i:active)for(ID j:links(i))halo.insert(j);
        std::vector<Line> result;
        for(ID id:halo){
            auto &a=nodes.at(id);
            require(std::abs(a.area*a.delta-(a.landed-a.lifted))<1.e-8,"lattice volume");
            require(std::abs(double(id))<9.e15,"index precision");
            for(auto pose:a.faces)result.push_back({double(id),double(pose.f),double(pose.w[1]),double(pose.w[2]),
                a.x,a.y,a.bed,a.loose,a.area,a.delta,a.lifted,a.landed,double(a.last)});
        }
        return result;
    }
};
}

extern "C" int64_t run_throws(int n,int F,int N,const double *xy,const int *tri,const double *z,
        const double *stock,const uint8_t *wet,int count,const double *event,double *stats,
        double tangent,int gravity,double **out,char *error){
    try{
        root::Lattice m(n,F,N,xy,tri,z,stock,wet);
        for(int j=0;j<count;j++)m.apply(event+10*j,stats+19*j,tangent,gravity!=0);
        auto rows=m.export_data();
        if(!rows.empty()){
            *out=static_cast<double*>(std::malloc(rows.size()*sizeof(root::Line)));
            if(!*out)throw std::bad_alloc();
            std::memcpy(*out,rows.data(),rows.size()*sizeof(root::Line));
        }
        return rows.size();
    }catch(const std::exception &e){
        std::strncpy(error,e.what(),254);error[254]=0;return -1;
    }
}
extern "C" void free_throws(double *out){std::free(out);}
