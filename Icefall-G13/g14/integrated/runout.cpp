// Use the same sparse conforming vertex support as the wind transfer.
#include "lift.cpp"
namespace slide {
using namespace root;
using Receipt=std::array<double,5>;
using Touch=std::array<double,6>;
struct Problem {
    Lattice &m;
    const double *deficit;
    double depth,ratio,dry;
    std::map<ID,double> pending;
    std::map<ID,double> mu;
    long double gross=0.,pinned=0.,lost=0.,traffic=0.,horizontal=0.,potential=0.,resisted=0.;
    std::vector<Receipt> records;
    std::vector<Touch> changed;
    Problem(Lattice& m,const double *deficit,double d,double ratio,double dry):
          m(m),deficit(deficit),depth(d),ratio(ratio),dry(dry){
        require(depth>0.&&ratio>=0.&&ratio<1.&&dry>0.,"invalid coefficient");
    }
    double friction(ID id){
        auto test=mu.try_emplace(id);
        if(test.second){
            auto chart=m.nodes.at(id).faces[0];
            double d=0.;
            for(int j=0;j<3;j++)d+=deficit[m.tri[3*chart.f+j]]*chart.w[j];
            double h=std::max(0.,depth-d/m.n);
            require(h<=depth,"negative deficit");
            test.first->second=dry*(1.-ratio*h/depth);
        }
        return test.first->second;
    }
    void take(int f,int b,int c,double v,int label){
        ID i=m.insert({f,{m.n-b-c,b,c}});
        Node &p=m.nodes.at(i);
        gross+=v;
        if(p.wet){pinned+=v;return;}
        p.move+=v;
        p.last=label;
        require(p.move<=p.loose*p.area+1.e-8,"release exceeds stock");
    }
    void select(const double *row){
        int f=int(row[0]),b=int(row[1]),c=int(row[2]),d=int(row[3]),label=int(row[4]);
        require(f>=0&&f<m.F&&(d==0||d==1)&&b>=0&&c>=0&&b+c+d<m.n,"triangle");
        double v=depth*m.areas[f]/(m.n*m.n*3.);
        require(std::abs(3.*v-row[5]*depth)<1.e-8,"source area");
        take(f,b+d,c+d,v,label);take(f,b+1,c,v,label);take(f,b,c+1,v,label);
    }
    void settle(double *stats,int mode){
        bool gravity=mode!=0;
        std::deque<ID> queue;
        auto push=[&](ID i){
            auto &p=m.nodes.at(i);
            if(!p.queued&&p.move>0.){p.queued=true;queue.push_back(i);}
        };
        for(auto &q:m.nodes)push(q.first);
        if(mode<0)std::reverse(queue.begin(),queue.end());
        size_t steps=0;
        while(gravity&&!queue.empty()){
            require(++steps<100000000,"arrival convergence");
            ID i=queue.front();queue.pop_front();
            auto &a=m.nodes.at(i);a.queued=false;
            if(a.move<=0.)continue;
            double mu=friction(i);
            double best=0.,dist=0.,drop=0.;
            ID j=i;
            for(ID v:m.links(i)){
                const auto &b=m.nodes.at(v);
                double L=std::hypot(b.x-a.x,b.y-a.y);
                double e=a.h()-b.h()-mu*L;
                if(e>best){best=e;dist=L;drop=a.h()-b.h();j=v;}
            }
            if(best<=tol)continue;
            auto &b=m.nodes.at(j);
            double rate=1./a.area+(b.wet?0.:1./b.area);
            double mass=std::min(a.move,best/rate);
            double fall=drop-.5*rate*mass;
            require(mass>0.&&fall>=mu*dist,"invalid dissipation");
            a.move-=mass;a.lifted+=mass;a.delta=(a.landed-a.lifted)/a.area;
            lost+=mass*fall;traffic+=mass;horizontal+=mass*dist;resisted+=mass*mu*dist;
            if(b.wet){
                pending[j]+=mass;
            }else{
                b.move+=mass;b.landed+=mass;b.delta=(b.landed-b.lifted)/b.area;
                push(j);
            }
            for(auto v:m.links(i))push(v);
            push(i);
        }
        long double remain=0.,sink=0.,cut=0.,deposit=0.;
        double worst=0.,left=0.,up=0.,down=0.;
        for(auto &q:pending){
            auto &b=m.nodes.at(q.first);
            require(b.wet&&b.delta==0.,"boundary");
            potential+=q.second*b.bed;
            records.push_back({double(q.first),b.x,b.y,b.bed,q.second});
            sink+=q.second;
        }
        for(auto &q:m.nodes){
            auto &a=q.second;
            require(a.move>=0.&&a.loose+a.delta>=-1.e-9,"nonnegative");
            remain+=a.move;
            double net=a.landed-a.lifted;
            potential+=net*(a.bed+.5*a.delta);
            cut+=std::max(0.,-net);
            deposit+=std::max(0.,net);
            down=std::max(down,-a.delta);
            up=std::max(up,a.delta);
            if(a.move>0.&&gravity){
                double mu=friction(q.first);
                for(ID j:m.links(q.first)){
                    auto &b=m.nodes.at(j);
                    worst=std::max(worst,a.h()-b.h()-mu*std::hypot(a.x-b.x,a.y-b.y));
                }
            }
            if(a.move>0.||a.landed>0||a.lifted>0){
                double initial=a.move-net;
                left=std::max(left,std::max(-initial,initial-a.loose*a.area));
                changed.push_back({double(q.first),initial,a.move,a.area,a.bed,a.delta});
            }
        }
        double mass=double(std::max(std::abs(gross-pinned-remain-sink),std::abs(cut-deposit-sink)));
        double err=double(std::abs(potential+lost));
        require(mass<=std::max(1.e-5,1.e-10*double(gross)),"volume drift");
        require(err<=std::max(1.e-5,1.e-9*double(lost)),"potential drift");
        require(worst<=tol*1.001&&left<=1.e-7,"residual");
        std::array<double,18> values={double(gross),double(pinned),double(remain),double(sink),double(cut),
          double(deposit),double(traffic),double(horizontal),double(lost),double(resisted),double(potential),
          double(steps),up,down,worst,mass,err,left};
        std::copy(values.begin(),values.end(),stats);
    }
};
}
extern "C" int settle_slabs(int n,int faces,int nodes,const double *xy,const int *tri,const double *z,
        const double *stock,const uint8_t *wet,const double *deficit,double depth,double ratio,double dry,
        int count,const double *slabs,int mode,int output,double *stats,int *sizes,double **out,char *error){
    try{
        root::Lattice m(n,faces,nodes,xy,tri,z,stock,wet);
        slide::Problem problem(m,deficit,depth,ratio,dry);
        for(int i=0;i<count;i++)problem.select(slabs+10*i);
        problem.settle(stats,mode);
        if(output){
            auto rows=m.export_data();
            auto& sinks=problem.records;
            auto& log=problem.changed;
            sizes[0]=int(rows.size());sizes[1]=int(sinks.size());sizes[2]=int(log.size());
            size_t a=13*rows.size(),b=5*sinks.size(),c=6*log.size();
            if(a+b+c){
                *out=static_cast<double*>(std::malloc(sizeof(double)*(a+b+c)));
                if(!*out)throw std::bad_alloc();
                if(a)std::memcpy(*out,rows.data(),sizeof(double)*a);
                if(b)std::memcpy(*out+a,sinks.data(),sizeof(double)*b);
                if(c)std::memcpy(*out+a+b,log.data(),sizeof(double)*c);
            }
        }
        return 0;
    }catch(const std::exception &e){
        std::strncpy(error,e.what(),254);error[254]=0;return -1;
    }
}
