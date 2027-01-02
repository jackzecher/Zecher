#include "quota.hpp"
// Hydraulic proposals use one common starting surface. No donor consumes
// another donor's lateral capacity during the proposal sweep.
struct JointSpill: Spillage {
    using Spillage::Spillage;
    struct Path {I at; D distance,loss;};
    struct Bid {
        I source,sink;
        int event;
        D capacity,ask,kernel,water=0,capSolid=0;
    };
    struct Pulse {
        D h=0,available=0,reserved=0,weight=0,water=0,settling=0;
        vector<size_t> bids;
    };
    vector<Bid> bids;
    vector<Pulse> pulse;
    vector<vector<size_t>> receivers;
    vector<vector<Path>> paths;
    vector<Path> queue;
    vector<I> reached;
    vector<long double> reserved;
    long double violation=0, leftover=0, congestion=0, stacked=0;
    // Audit fields are exported only for the experimental ABI.
    void propose(I i,int ev,D slope,D length){
        D mean=q[i]/3.156e7,quick=fast[i]/3.156e7;
        if(mean<.008||quick<=0||slope>.15||ocean[i]||mode[i])return;
        D duty=ev?.004:.04,peak=quick*(ev?21.:7.), base=mean-quick;
        D width=3.8*sqrt(mean+quick*3.);
        D h=std::pow(.043*(peak+base)/(width*sqrt(max(slope,.00025))),.6);
        D stage=bed[i]+h;
        if(h<.09)return;
        Pulse& s=pulse[2*i+ev];
        s.available=min(peak*3600.,max(0.,double(peak*duty*3.156e7-reserved[2*i+ev])));
        if(s.available<=0.)return;
        s.h=h;
        D push=min(.60,sqrt(9.81*h)*.18),reach=push*1800.;
        s.settling=.42*(ev?.29:.71)*(-std::expm1(-.0018*length/(push*h)));
        queue.clear();reached.clear();
        queue.push_back({i,0,0});
        for(size_t n=0;n<queue.size();++n){
            Path here=queue[n];
            I a=here.at;
            D friction=.065*.065*push*push/std::pow(max(.065,stage-bed[a]-here.loss),4./3.);
            for(I k=p[a];k<p[a+1];++k){
                I j=nb[k];
                if(j==i||ocean[j]||mode[j]||q[j]>.49*q[i]||bed[j]<bed[i]-.25*h) continue;
                D d=here.distance+L[k],e=here.loss+L[k]*friction;
                if(d>reach||stage-bed[j]-e<=.015)continue;
                auto &v=paths[j];
                if(std::any_of(v.begin(),v.end(),[&](Path r){return r.distance<=d&&r.loss<=e;}))continue;
                if(v.empty())reached.push_back(j);
                v.erase(std::remove_if(v.begin(),v.end(),[&](Path r){
                    return d<=r.distance&&e<=r.loss;
                }),v.end());
                v.push_back({j,d,e});
                queue.push_back(v.back());
            }
        }
        long double room=0;
        for(I j:reached){
            auto &v=paths[j];
            auto best=*std::min_element(v.begin(),v.end(),[](Path a,Path b){
                return a.loss<b.loss||(a.loss==b.loss&&a.distance<b.distance);
            });
            D c=A[j]*(stage-bed[j]-best.loss);
            s.bids.push_back(bids.size());
            receivers[j].push_back(bids.size());
            bids.push_back({i,j,ev,c,0.,std::exp(-best.distance/(.4*reach))});
            room+=c;
            v.clear();
        }
        if(room==0)return;
        s.reserved=min(double(room),s.available);
        for(size_t k:s.bids)bids[k].ask=double(s.reserved*bids[k].capacity/room);
        reserved[2*i+ev]+=s.reserved;
    }
    void allocate(I j,int round){
        vector<D> limits,request,ok;
        vector<size_t> ix;
        for(size_t k:receivers[j]){
            auto &b=bids[k];
            if(round<2&&round!=b.event)continue;
            ix.push_back(k);
            limits.push_back(b.capacity);
            request.push_back(round==2 ? b.water : b.ask);
        }
        if(ix.empty())return;
        ok.resize(ix.size());
        quota(int(ix.size()),limits.data(),request.data(),ok.data());
        // Inspect every distinct ceiling after the joint allocation.
        for(D c:limits){
            long double sum=0;
            for(size_t k=0;k<ix.size();++k)if(limits[k]<=c)sum+=ok[k];
            violation=std::max(violation,sum-c);
        }
        for(size_t k=0;k<ix.size();k++){
            auto &b=bids[ix[k]];
            if(round==2){
                b.capSolid=.38*ok[k];
                stacked+=b.water-ok[k];
            }else{
                b.water=ok[k];
                congestion+=b.ask-b.water;
                Pulse& s=pulse[2*b.source+b.event];
                D duty=b.event?.004:.04;
                rate[j]=max(rate[j],duty*(b.water/b.capacity)*min(1.,b.capacity/(s.h*A[j])));
            }
        }
    }
    void plan(I n,const I *ord,const I *rec,const D *len,const D *w){
        pulse.resize(2*n);paths.resize(n);reserved.resize(2*n);receivers.resize(n);
        if(!p)return;
        for(I u=n-1;u>=0;--u){
            I i=ord[u];
            for(int ev=0;ev<2;++ev){
                if(!ocean[i]){
                    propose(i,ev,max(0.,(w[i]-w[rec[i]])/len[i]),len[i]);
                    reserved[2*rec[i]+ev]+=reserved[2*i+ev];
                }
                D duty=ev?.004:.04, scale=ev?21.:7.;
                violation=std::max(violation,reserved[2*i+ev]-duty*scale*fast[i]);
            }
        }
        for(I j=0;j<n;++j)if(!receivers[j].empty()){
            for(int ev=0;ev<3;ev++)allocate(j,ev);
        }
        for(auto &s:pulse){
            long double water=0,weight=0;
            for(auto k:s.bids){
                water+=bids[k].water;weight+=bids[k].water*bids[k].kernel;
            }
            s.water=double(water);s.weight=double(weight);
            leftover+=s.reserved-water;
            violation=std::max(violation,water-s.reserved);
        }
    }
    D spill(I i,D,D,D flux){
        for(int ev=0;ev<2;ev++){
            auto &s=pulse[2*i+ev];
            if(s.water<=0)continue;
            D offer=flux*dt*s.settling*s.water/s.available;
            long double total=0;
            for(auto k:s.bids){
                auto &b=bids[k];
                D v=min(offer*b.water*b.kernel/s.weight,b.capSolid);
                dh[b.sink]+=v/A[b.sink];
                total+=v;
            }
            book[0]+=double(total);book[1]+=s.water;book[3]+=offer;
            diverted[ev][i]+=s.water;
            flux=max(0.,flux-double(total)/dt);
        }
        return flux;
    }
    void finish(I n){
        for(I i=0;i<n;i++){
            hist[i]+=dh[i];
            if(dh[i]>.05) age[i]=0;
        }
        book[4]=double(violation);
        book[5]=double(leftover);
        if(jointStats){
            jointStats[0]=double(congestion);jointStats[1]=double(stacked);
            jointStats[2]=double(bids.size());
            jointStats[3]=jointStats[4]=0;
            for(I i=0;i<n;i++){
                if(receivers[i].size()>1)jointStats[3]++;
                if(ocean[i])for(int e=0;e<2;e++)jointStats[4]+=diverted[e][i];
            }
        }
        Spillage::finish(n);
    }
};
