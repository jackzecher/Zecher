// Test operators for the G13 stage 5 recurrence experiment only.
// Requires G13 D=double, I=int, X=extern "C".
#include <limits>
namespace geom {
// A marked clock is defined on *geologic time*, independent of calls to advance.
// The source process is Poisson with a constant upper intensity (hazard bound).
// The mark thins that intensity to the pre-existing local model hazard.
// Each non-overlapping calendar bin starts a fresh independent stream.
// Unsigned mixing constants follow the SplitMix64 finalizer (Steele et al.).
inline uint64_t mix(uint64_t x){
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;
    return x^(x>>31);
}
constexpr D never=std::numeric_limits<D>::infinity();
inline D first(uint64_t stream, I node, D start, D end, D lambda_max, D rate){
    if(!(rate>0.0) || !(end>start)) return never;
    // The bin width only affects the random stream. Its expected count is 1.
    // Use calendar years scaled by the maximum rate to avoid moving boundaries.
    const uint64_t key=mix(stream)^mix(uint64_t(node)+0x2383c0cced564399ULL);
    const D a=start*lambda_max, b=end*lambda_max;
    const D accept=rate/lambda_max;
    for(int64_t i=int64_t(std::floor(a)); D(i)<b; ++i){
        uint64_t x=mix(key^mix(uint64_t(i)));
        auto draw=[&](){ x+=0x9e3779b97f4a7c15ULL; return ((mix(x)>>12)+0.5)*0x1p-52; };
        for(D t=D(i)-std::log(draw()); t<i+1.0 && t<b; t-=std::log(draw())){
            D mark=draw();
            if(t>=a && mark<accept) return t/lambda_max;
        }
    }
    return never;
}
}
X void clock_test(I n,uint64_t stream,D start,D end,D bound,D rate,D*result){
    for(I i=0;i<n;i++) result[i]=geom::first(stream,i,start,end,bound,rate);
}

// First-order finite-volume upwinding of debris thickness on the ice surface.
// At each donor, v_ij is resolved speed projected onto the outward edge normal.
// q_ij = max(v_ij,0) * dual width, in square metres per year.
// Only descending ice-surface links are admissible, giving a triangular system.
// Backward Euler is solved directly, including arrivals from higher nodes.
// Stagnant cells store material. Off-ice cells trap the delivered material until
// the immediate dry-friction projection and transfer into the loose layer.
X int ride(I n,const I*p,const I*nb,const D*L,const D*width,const D*xy,const D*A,
           const D*bed,const D*H,const uint8_t*iced,const D*vx,const D*vy,
           D dt,D*stock,D*book){
    vector<I> order;
    vector<D> z(n);
    for(I i=0;i<n;++i){
        if(!std::isfinite(stock[i])||stock[i]<0.||!(A[i]>0.))return -1;
        z[i]=bed[i]+H[i]; if(iced[i]) order.push_back(i);
    }
    std::sort(order.begin(),order.end(),[&](I i,I j){
        return z[i]>z[j]||(z[i]==z[j]&&i<j);
    });
    D moved=0.,work=0.,max_c=0.,landed=0.;
    vector<D> flux;
    for(I i:order){
        if(stock[i]==0) continue;
        flux.assign(p[i+1]-p[i],0.);
        D total=0.;
        for(I k=p[i]; k<p[i+1]; ++k){
            I j=nb[k];
            if(z[i]<=z[j]) continue;
            D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];
            D proj=(dx*vx[i]+dy*vy[i])/L[k];
            D q=width[k]*std::max(0.,proj);
            flux[k-p[i]]=q; total+=q;
        }
        if(!(total>0.))continue;
        D c=dt*total/A[i];
        max_c=std::max(max_c,c);
        stock[i]/=1.+c;
        for(I k=p[i]; k<p[i+1]; ++k){
            I j=nb[k]; D v=dt*stock[i]*flux[k-p[i]];
            stock[j]+=v/A[j]; moved+=v; work+=v*(z[i]-z[j]);
            if(!iced[j])landed+=v;
        }
    }
    book[0]=moved; book[1]=work; book[2]=max_c; book[3]=landed;
    return 0;
}
