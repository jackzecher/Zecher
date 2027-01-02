#pragma once
// T6. Include after shore.hpp. Ice-free attacks only. Use a zero band for
// an exact coast13 control. Keep event ordering and the platform law intact.
// diag: attempts, area m², initial m³, complete, incomplete, removed m³,
// area-weighted elapsed years m² yr, attempts no higher than a centimetre,
// area-weighted legacy time actually available up to opening m² yr, wet at t=0.
X D coast_bar(I N,const I*p,const I*nb,const D*L,const D*A,uint8_t*ocean,
          D*expo,const D*rate,D sea,D dt,D*notch,D*bed,D*sed,D*load,D*wear,
          D band,D*diag) {
    using namespace g13coast;
    Queue heap;
    D tot=0.;
    std::fill(diag,diag+10,0.);
    vector<D> start(N,-1.),velocity(N,0.);
    vector<I> parent(N,-1),front;
    vector<uint8_t> bar(N,0);
    auto activate=[&](I i,D t) {
        if(ocean[i]||start[i]>=0.||bed[i]<=sea-.6)return;
        I o=-1; D speed=0.;
        for(I k=p[i];k<p[i+1];++k) {
            I j=nb[k];if(!ocean[j])continue;
            D v=expo[j]/L[k];
            if(v>speed){speed=v;o=j;}
        }
        if(o<0)return;
        D ht=max(1.,bed[i]-sea),cover=min(1.,max(0.,sed[i]/max(1.,bed[i]-sea+1.)));
        D er=(1.-cover)*rate[i]+.25*cover;
        D f=speed*er*min(1.,25./ht+.25);
        const bool loose=bed[i]>=sea && bed[i]-sed[i]<sea;
        if(f<=0. && !(loose && band>0.))return;
        start[i]=t;velocity[i]=f;parent[i]=o;front.push_back(i);
        D wait=f>0.?max(0.,1.-notch[i])/f:std::numeric_limits<D>::infinity();
        if(loose){
            const D h=bed[i]-sea;
            diag[0]+=1.; diag[1]+=A[i]; diag[2]+=A[i]*h;
            diag[7]+=(h<=.01); diag[8]+=A[i]*min(dt-t,wait);
            diag[9]+=(h==0.);
            if(band>0.){
                bar[i]=1;
                velocity[i]=.25*speed*band;  // metres of loose material per year
                wait=h/velocity[i];
            }
        }
        D t1=t+wait;
        if(t1<=dt)heap.push({t1,i});
    };
    auto strip=[&](I i,D years,bool complete) {
        const D h=max(0.,bed[i]-sea);
        const D cut=complete?h:min(h,velocity[i]*years);
        const D V=cut*A[i];
        // Leave previously accumulated bedrock damage in place.
        sed[i]=max(0.,sed[i]-cut);
        bed[i]=complete?sea:bed[i]-cut;
        wear[i]+=cut; load[parent[i]]+=V; tot+=V;
        diag[complete?3:4]+=1.; diag[5]+=V; diag[6]+=years*A[i];
    };
    for(I i=0;i<N;++i)if(!ocean[i])activate(i,0.);
    while(!heap.empty()) {
        auto e=heap.top();heap.pop(); I i=e.second,j=parent[i];
        if(bar[i]) strip(i,e.first-start[i],true);
        else {
            D z=sea-.6,cut=bed[i]-z,V=cut*A[i];
            wear[i]+=cut;sed[i]=max(0.,sed[i]-cut);bed[i]=z;
            load[j]+=V;tot+=V;notch[i]=0.;
        }
        start[i]=e.first;ocean[i]=1;expo[i]=expo[j];
        for(I k=p[i];k<p[i+1];++k)activate(nb[k],e.first);
    }
    for(I i:front)if(!ocean[i]){
        if(bar[i]) strip(i,dt-start[i],false);
        else {
#if defined(__FMA__) && !defined(ICE_NO_FMA)
            // Reproduce contraction of the original native notch update.
            notch[i]=std::fma(velocity[i],dt-start[i],notch[i]);
#else
            notch[i]+=velocity[i]*(dt-start[i]);
#endif
        }
    }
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
