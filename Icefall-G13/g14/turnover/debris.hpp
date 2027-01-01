#pragma once
// T12. Include after shore.hpp and bar.hpp. The first 15 arguments
// are coast13. Then band (m), retained fraction [0,1], 18 doubles.
// 0..9 as in T6, also counting newly queued bars. For a new bar there
// was no previous notch delay. 10..17 record collapses, gross volume,
// retained volume, emergent piles, removed from those piles, partial
// piles, waiting area x time, and gross rock turned into debris.
X D coast_debris(I N,const I*p,const I*nb,const D*L,const D*A,uint8_t*ocean,
          D*expo,const D*rate,D sea,D dt,D*notch,D*bed,D*sed,D*load,D*wear,
          D band,D retained,D*diag) {
    using namespace g13coast;
    Queue heap;
    D tot=0.;
    std::fill(diag,diag+18,0.);
    if(retained==0.)return coast_bar(N,p,nb,L,A,ocean,expo,rate,sea,dt,
                                   notch,bed,sed,load,wear,band,diag);
    vector<D> fetch(N,0.);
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
        fetch[i]=speed;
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
        if(bar[i]==2){
            diag[14]+=V;
            diag[15]+=!complete;
            diag[16]+=years*A[i];
        }
    };
    for(I i=0;i<N;++i)if(!ocean[i])activate(i,0.);
    while(!heap.empty()) {
        auto e=heap.top();heap.pop(); I i=e.second,j=parent[i];
        if(bar[i]) strip(i,e.first-start[i],true);
        else {
            D z=sea-.6,cut=bed[i]-z,V=cut*A[i];
            const D rock=bed[i]-sed[i];
            if(rock>=sea && bed[i]>sea){
                // Rock becomes loose stock first. Only the portion actually
                // taken away from this column enters the mobile inventory.
                const D depth=retained*cut;
                const D gone=cut-depth, plume=gone*A[i];
                diag[10]+=1.;diag[11]+=V;diag[12]+=depth*A[i];
                diag[17]+=(rock-z)*A[i];
                bed[i]-=gone;sed[i]=depth;notch[i]=0.;
                wear[i]+=gone;tot+=plume;load[j]+=plume;
                if(bed[i]>sea){
                    const D h=bed[i]-sea;
                    // The point is already in front. Never append it twice.
                    bar[i]=2;start[i]=e.first;velocity[i]=.25*fetch[i]*band;
                    diag[0]+=1.;diag[1]+=A[i];diag[2]+=h*A[i];
                    diag[7]+=(h<=.01);diag[13]+=1.;
                    D t1=e.first+h/velocity[i];
                    if(t1<=dt)heap.push({t1,i});
                    continue;
                }
            }else{
                wear[i]+=cut;sed[i]=max(0.,sed[i]-cut);bed[i]=z;
                load[j]+=V;tot+=V;notch[i]=0.;
            }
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
