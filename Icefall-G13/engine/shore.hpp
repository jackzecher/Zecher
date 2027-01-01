#pragma once
// G13 shoreline operators. Include in land.cpp after X, I and D.
// SI lengths and integrated sediment volumes. Hydraulic routing is frozen
// during a landscape interval. The transport direction is the preferential
// ebb direction; the model does not resolve the oscillating tide.
#include <functional>
#include <limits>

namespace g13coast {
struct Cell {
    D time;                         // cumulative resistance distance to an open boundary
    D sand, mud, jx, jy;            // integrated m3, and their directional first moments
    D speed;                        // advected river discharge component, m3/s
    Cell():time(1.e100),sand(0.),mud(0.),jx(0.),jy(0.),speed(0.){}
};
using Event = std::pair<D,I>;
using Queue = std::priority_queue<Event,vector<Event>,std::greater<Event>>;
}

// Budget: offshore export, coarse settled, fine settled, input, initially
// isolated load, coarse export, fine export, remainder (in - settled - out).
X void mouths13(I N,const I*p,const I*nb,const D*xy,const D*L,const D*fw,const D*A,
                const uint8_t*ocean,const uint8_t*rim,const D*H,const I*rec,
                const D*q,const D*expo,const D*load,D coarse,D sea,D*bed,D*sed,D*book) {
    using namespace g13coast;
    std::fill(book,book+8,0.);
    vector<I> sources;
    for(I i=0;i<N;++i) if(load[i]>0.){ sources.push_back(i); book[3]+=load[i]; }
    if(sources.empty())return;
    coarse=max(0.,min(coarse,1.));
    // Representative productive tide, half of the G12 one-metre spring amplitude.
    const D eta=sea+.5;
    // Only cells wet at this tide can transmit. Grounded ice blocks the path.
    // Store large work arrays for wet cells only.
    vector<I> id(N,-1),cells;
    vector<D> drag;
    for(I i=0;i<N;++i) {
        D h=eta-bed[i];
        if(h<=0. || H[i]>=1.12*h) continue;
        id[i]=(I)cells.size(); cells.push_back(i);
        // Manning travel time scales as h^(-2/3). At shelf depth a capped
        // signal speed represents horizontal mixing in the upper water column.
        D depth=max(.03,min(30.,h));
        drag.push_back(1./std::cbrt(depth*depth));
    }
    vector<Cell> a(cells.size());
    vector<I> order;
    order.reserve(cells.size());
    Queue heap;
    for(I i:cells) if(rim[i]&&ocean[i]){a[id[i]].time=0.;heap.push({0.,i});}
    while(!heap.empty()) {
        auto e=heap.top(); heap.pop(); I i=e.second,b=id[i];
        if(e.first>a[b].time) continue;
        order.push_back(i);
        for(I k=p[i];k<p[i+1];++k) {
            I j=nb[k],c=id[j]; if(c<0 || a[c].time<=e.first)continue;
            D t=e.first+.5*L[k]*(drag[b]+drag[c]);
            if(t<a[c].time){a[c].time=t; heap.push({t,j});}
        }
    }
    // Initialize incoming jet direction using only actual water donors.
    // A disconnected load (e.g. post-slide infill) remains in the basin.
    for(I i:sources) {
        D V=load[i];
        if(id[i]<0||a[id[i]].time>=1.e99) {
            bed[i]+=V/A[i]; sed[i]+=V/A[i];
            book[4]+=V; book[1]+=V*coarse;book[2]+=V*(1.-coarse);
            continue;
        }
        Cell &r=a[id[i]]; r.sand=V*coarse; r.mud=V-r.sand;
        D xx=0.,yy=0.,qq=0.;
        for(I k=p[i];k<p[i+1];++k) {
            I j=nb[k]; if(rec[j]!=i||q[j]<=0.||ocean[j])continue;
            D weight=q[j]/L[k]; xx+=(xy[2*i]-xy[2*j])*weight;
            yy+=(xy[2*i+1]-xy[2*j+1])*weight;qq+=q[j];
        }
        if(qq>0.){r.jx=V*xx/qq; r.jy=V*yy/qq; r.speed=qq/3.156e7;}
    }
    // One downstream pass. Every receiver has smaller hydraulic distance,
    // including through a sill. Incoming volumes mix before capacity limits.
    vector<std::pair<I,D>> links;
    for(auto it=order.rbegin();it!=order.rend();++it) {
        I i=*it,b=id[i]; Cell&r=a[b];
        const D mass=r.sand+r.mud;
        if(mass<=0.)continue;
        if(rim[i]){book[5]+=r.sand; book[6]+=r.mud; continue;}
        D h=eta-bed[i],aLen=std::sqrt(A[i]),E=min(1.,max(0.,expo[i]));
        // Effective settling length u*h/ws, suppressed near an agitated bed.
        // Depth-integrated upper plume thickness saturates at 30 metres.
        D hs=min(30.,max(.08,h)),u=.13+.35*E+min(1.8,r.speed/(aLen*hs));
        D stir=E*std::exp(-h/8.);
        D travel=aLen/(u*hs);
        D sc=r.sand*(-std::expm1(-.027*travel/(1.+2.*stir)));
        D sf=r.mud*(-std::expm1(-.00036*travel/(1.+35.*stir)));
        D avail=h*A[i],frac=(sc+sf>avail)?avail/(sc+sf):1.;
        sc=min(r.sand,sc*frac);sf=min(r.mud,sf*frac);
        D thickness=(sc+sf)/A[i];
        bed[i]+=thickness; sed[i]+=thickness;
        book[1]+=sc; book[2]+=sf; r.sand-=sc;r.mud-=sf;
        if(r.sand+r.mud<=0.)continue;
        // Water follows depth and effective surface gradient. Finite momentum
        // biases the sediment flux. Each interface carries non-negative shares.
        D sum=0.,mx=r.jx/mass,my=r.jy/mass;
        links.clear();
        for(I k=p[i];k<p[i+1];++k) {
            I j=nb[k],c=id[j];if(c<0||a[c].time>=r.time)continue;
            D dh=(r.time-a[c].time)/L[k];
            D heading=((xy[2*j]-xy[2*i])*mx+(xy[2*j+1]-xy[2*i+1])*my)/L[k];
            D throat=min(h,eta-bed[j]);
            D conductance=fw[k]*throat*.5*(1./drag[c]+1./drag[b])*std::sqrt(dh);
            D weight=conductance*std::exp(2.25*max(-1.,min(1.,heading)));
            sum+=weight; links.push_back({k,weight});
        }
        if(sum<=0.) {
            // Degenerate geometry only. Preserve the local deposit explicitly.
            D hold=r.sand+r.mud;book[4]+=hold;book[1]+=r.sand;book[2]+=r.mud;
            bed[i]+=hold/A[i];sed[i]+=hold/A[i]; continue;
        }
        D retain=std::exp(-aLen/(40.+70.*u));
        for(auto e:links) {
            I k=e.first,j=nb[k]; Cell&s=a[id[j]];D f=e.second/sum;
            D vol=f*(r.sand+r.mud);
            s.sand+=f*r.sand;s.mud+=f*r.mud;
            s.jx+=vol*(.45*mx+.55*(xy[2*j]-xy[2*i])/L[k])*retain;
            s.jy+=vol*(.45*my+.55*(xy[2*j+1]-xy[2*i+1])/L[k])*retain;
            s.speed+=r.speed*f*retain;
        }
    }
    book[0]=book[5]+book[6];book[7]=book[3]-book[1]-book[2]-book[0];
}

// Time-of-arrival rather than single-front erosion. A node begins retreat as
// soon as its first sea face opens. Each event spends only the time required
// for that face. Residual time can erode newly exposed neighbours in this call.
X D coast13(I N,const I*p,const I*nb,const D*L,const D*A,uint8_t*ocean,
          D*expo,const D*rate,D sea,D dt,D*notch,D*bed,D*sed,D*load,D*wear) {
    using namespace g13coast;
    Queue heap;
    D tot=0.;
    vector<D> start(N,-1.),velocity(N,0.);
    vector<I> parent(N,-1),front;
    auto activate=[&](I i,D t) {
        if(ocean[i]||start[i]>=0.||bed[i]<=sea-.6)return;
        I o=-1; D speed=0.;
        for(I k=p[i];k<p[i+1];++k) {
            I j=nb[k];if(!ocean[j])continue;
            // Wave attenuation is part of expo. Do not apply another depth
            // factor at each newly cut platform; this created a time-step bias.
            D v=expo[j]/L[k];
            if(v>speed){speed=v;o=j;}
        }
        if(o<0)return;
        D ht=max(1.,bed[i]-sea),cover=min(1.,max(0.,sed[i]/max(1.,bed[i]-sea+1.)));
        D er=(1.-cover)*rate[i]+.25*cover;
        D f=speed*er*min(1.,25./ht+.25);
        if(f<=0.)return;
        start[i]=t;velocity[i]=f;parent[i]=o;front.push_back(i);
        D t1=t+max(0.,1.-notch[i])/f;
        if(t1<=dt)heap.push({t1,i});
    };
    for(I i=0;i<N;++i)if(!ocean[i])activate(i,0.);
    for(;!heap.empty();) {
        auto e=heap.top();heap.pop(); I i=e.second,j=parent[i];
        D z=sea-.6,cut=bed[i]-z,V=cut*A[i];
        wear[i]+=cut;sed[i]=max(0.,sed[i]-cut);bed[i]=z;
        start[i]=e.first;load[j]+=V;tot+=V;ocean[i]=1;expo[i]=expo[j];notch[i]=0.;
        for(I k=p[i];k<p[i+1];++k)activate(nb[k],e.first);
    }
    for(I i:front)if(!ocean[i])notch[i]+=velocity[i]*(dt-start[i]);
    for(I i=0;i<N;++i)if(ocean[i]&&sed[i]<.2){
        D h=sea-bed[i];
        if(h<8.) {
            D years=parent[i]<0?dt:max(0.,dt-start[i]);
            D cut=min(max(0.,8.-h),expo[i]*rate[i]*.06*years*std::exp(-h/3.5));
            bed[i]-=cut; wear[i]+=cut;tot+=cut*A[i];load[i]+=cut*A[i];
        }
    }
    return tot;
}
