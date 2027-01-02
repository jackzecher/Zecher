// Mixed ice-column and supraglacial transport on the native unstructured
// mesh. SI lengths and years. Each directed face transmits one volume, used
// on both sides. For frozen rates and constant input the storage update of an
// individual reservoir is exact. Neighbouring inputs use interval means.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <vector>

namespace boxes {
using I = int;
using D = double;
struct Loss {
    D pulse, stream, melt, calve, drift;
    Loss(D dt,D travel,D thaw,D cliff){
        D rate=travel+thaw+cliff;
        D x=rate*dt;
        pulse=-std::expm1(-x);
        // 1 - (1 - exp(-x))/x near zero, including stationary ice.
        stream=x<1.e-4 ? x*(.5+x*(-1./6+x*(1./24-x/120))) : 1.-pulse/x;
        D denom=rate>0.?rate:1.;
        melt=thaw/denom;
        calve=cliff/denom;
        drift=travel/denom;
    }
    D advance(D &stored,D input)const{
        D sent=stored*pulse+input*stream;
        stored=stored*(1.-pulse)+input*(1.-stream);
        return sent;
    }
};
struct Edge {I node,receiver; D fraction,metres,drop,request;};
struct Reservoir {
    I node,first,last;
    D carried,surface,source,in_c=0.,in_s=0.;
    Loss internal,cover;
    Reservoir(I i,I a,I b,D c,D s,D r,Loss u,Loss v):
        node(i),first(a),last(b),carried(c),surface(s),source(r),internal(u),cover(v){}
};
} // namespace boxes

extern "C" int ice_transport(
    int n,const int*p,const int*nb,const double*L,const double*fw,
    const double*xy,const double*A,const double*bed,const double*H,const uint8_t*active,
    const double*vx,const double*vy,const double*surface_ratio,
    const double*melt,const double*calve,double years,double interval,int passive,
    const double*source,double*carried,double*surface,double*landed,double*calved,double*book){
    using namespace boxes;
    if(!(years>0.)||!(interval>0.)||!std::isfinite(years/interval)||years/interval>1.e7)return -1;
    const I count=std::max(1,int(std::ceil(years/interval)));
    D dt=years/count;
    std::fill(book,book+24,0.);
    // Independent node-local volume accounts. Keep receipts and dispatches
    // separate from the in_c and in_s rates used to advance the state.
    std::vector<D> initial(n),arrived(n,0.),departed(n,0.);
    std::vector<I> order,id(n,-1);
    auto height=[&](I i){return bed[i]+(active[i]?H[i]:0.);};
    for(I i=0;i<n;++i){
        if(!(A[i]>0.)||!(carried[i]>=0.)||!(surface[i]>=0.)||!(source[i]>=0.)
            ||!(melt[i]>=0.)||!(calve[i]>=0.)||!(surface_ratio[i]>=0.)
            ||!std::isfinite(height(i)+vx[i]+vy[i]+surface_ratio[i]+carried[i]+surface[i]
                               +A[i]+melt[i]+calve[i]+source[i]))return -2;
        initial[i]=A[i]*(carried[i]+surface[i]+source[i]);
        if(active[i]){
            if(!(H[i]>0.))return -3;
            order.push_back(i);
        }
    }
    std::sort(order.begin(),order.end(),[&](I i,I j){
        D a=height(i),b=height(j);
        return a>b||(a==b&&i<j);
    });
    for(I a=0;a<(I)order.size();a++)id[order[a]]=a;
    std::vector<Reservoir> rows;
    rows.reserve(order.size());
    std::vector<Edge> edges;
    edges.reserve(order.size()*4);
    for(I i:order){
        I first=edges.size();
        D flux=0.,z=height(i);
        for(I k=p[i];k<p[i+1];k++){
            I j=nb[k];
            if(z<=height(j))continue;
            if(!(L[k]>0.) || !(fw[k]>=0.))return -4;
            D u=((xy[2*j]-xy[2*i])*vx[i]+(xy[2*j+1]-xy[2*i+1])*vy[i])/L[k];
            if(!(u>0.)||fw[k]==0.)continue;
            D q=u*fw[k];
            flux+=q;
            edges.push_back({j,id[j],q,L[k],0.,0.});
        }
        if(!std::isfinite(flux))return -5;
        I last=edges.size();
        for(I e=first;e<last;e++)edges[e].fraction/=flux;
        D k=flux/A[i];
        if(first==last && (vx[i]!=0.||vy[i]!=0.))book[10]++;
        book[11]=std::max(book[11],k*dt*std::max(1.,surface_ratio[i]));
        rows.emplace_back(i,first,last,carried[i]*A[i],surface[i]*A[i],source[i]*A[i]/count,
                         Loss(dt,k,melt[i],calve[i]),Loss(dt,k*surface_ratio[i],0.,calve[i]));
    }
    book[0]=order.size();
    book[1]=edges.size();
    book[13]=count;
    for(I i=0;i<n;i++){
        landed[i]=0.;calved[i]=0.;
        if(!active[i]){
            landed[i]=(carried[i]+surface[i]+source[i])*A[i];
            book[6]+=landed[i];
            carried[i]=0.; surface[i]=0.;
        }
    }
    for(I t=0;t<count;t++){
        D excess=0.;
        for(auto &r:rows){
            I i=r.node;
            D ci=r.carried,si=r.surface;
            D released=r.internal.advance(r.carried,r.in_c+r.source);
            D emerged=released*r.internal.melt;
            D mobile=r.cover.advance(r.surface,r.in_s+emerged);
            D basal_out=released*r.internal.drift;
            D cover_out=mobile*r.cover.drift;
            D to_sea=mobile*r.cover.calve+released*r.internal.calve;
            calved[i]+=to_sea;
            book[2]+=basal_out;
            book[4]+=emerged; book[5]+=to_sea;
            book[8]=std::max(book[8],r.carried/(H[i]*A[i]));
            book[9]=std::max(book[9],r.surface/A[i]);
            excess+=std::max(0.,r.carried-H[i]*A[i]);
            book[15]+=ci*dt; book[16]+=si*dt;
            r.in_c=0.;r.in_s=0.;
            if(basal_out<=0.&&cover_out<=0.)continue;
            // Surface material is external to the moving ice and lies on
            // its top. In the passive end member a donor cannot compress it
            // uphill. Internal cargo still moves with the ice. Bare receivers
            // include the simultaneous internal deposition on their support.
            D sent=0.;
            D proposed=r.surface+cover_out;
            bool constrained=false;
            if(cover_out>0.){
                D top=height(i)+proposed/A[i];
                for(I e=r.first;e<r.last;e++){
                    auto &q=edges[e]; I j=q.node;
                    D low=q.receiver<0 ? landed[j]+basal_out*q.fraction :
                        rows[q.receiver].surface+rows[q.receiver].in_s;
                    q.request=cover_out*q.fraction;
                    q.drop=top-height(j)-low/A[j];
                    if(q.request>0. && q.drop<cover_out/A[i]+q.request/A[j])constrained=true;
                }
            }
            auto capacity=[&](const Edge& link,D out){
                return std::min(link.request,A[link.node]*std::max(0.,link.drop-out/A[i]));
            };
            D bound=cover_out;
            if(constrained&&passive){
                // Solve X = sum min(request_j, A_j * positive(drop_j - X/A_i)).
                D lo=0.;
                for(I m=0;m<48;m++){
                    D x=lo+.5*(bound-lo), total=0.;
                    for(I e=r.first;e<r.last;e++)total+=capacity(edges[e],x);
                    if(total<=x)bound=x; else lo=x;
                }
            }
            for(I e=r.first;e<r.last;e++){
                auto &link=edges[e];
                D dc=basal_out*link.fraction,ds=cover_out*link.fraction;
                if(constrained&&passive)ds=capacity(link,bound);
                if(ds>0.){
                    D loss=ds*(link.drop-sent/A[i]-.5*ds*(1./A[i]+1./A[link.node]));
                    book[17]+=std::max(loss,0.);
                    book[18]+=std::max(-loss,0.);
                    if(passive&&loss < -1.e-10*std::max(ds,1.))return -8;
                    sent+=ds;
                }
                arrived[link.node]+=dc+ds;
                departed[i]+=dc+ds;
                book[12]+=(dc+ds)*link.metres;
                if(link.receiver<0){
                    landed[link.node]+=dc+ds;
                    book[7]+=dc+ds;
                }else{
                    auto &next=rows[link.receiver];
                    next.in_c+=dc;next.in_s+=ds;
                }
            }
            if(constrained&&passive){
                r.surface+=std::max(0.,cover_out-sent);
                book[19]+=std::max(0.,cover_out-sent);
            }
            book[3]+=sent;
            book[9]=std::max(book[9],r.surface/A[i]);
        }
        book[14]=std::max(book[14],excess);
    }
    for(auto &r:rows){
        I i=r.node;
        if(r.in_c!=0.||r.in_s!=0.)return -6;
        carried[i]=r.carried/A[i];
        surface[i]=r.surface/A[i];
    }
    for(I i=0;i<n;i++){
        landed[i]/=A[i];calved[i]/=A[i];
        if(!std::isfinite(carried[i]+surface[i]+landed[i]+calved[i]))return -7;
        D supplied=initial[i]+arrived[i];
        D used=(carried[i]+surface[i]+landed[i]+calved[i])*A[i]+departed[i];
        D residual=std::abs(supplied-used),scale=std::max(supplied,used);
        if(!std::isfinite(scale)||residual>1.e-8+1.e-10*scale)return -9;
        if(scale>0.){
            book[20]=std::max(book[20],residual);
            book[21]=std::max(book[21],residual/scale);
            book[22]+=residual;
            book[23]++;
        }
    }
    return 0;
}
