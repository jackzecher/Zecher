// Passive surface advection coupled to available receiving space.
// Uses the same ABI and backward-Euler unconstrained demand as physics.hpp.
// The second output is now the drop in *bulk* gravitational potential per
// unit specific weight, including the change in sediment column thickness.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using I=int;
using D=double;

extern "C" int ride(I n,const I*p,const I*nb,const D*L,const D*width,
                    const D*xy,const D*A,const D*bed,const D*H,
                    const uint8_t*iced,const D*vx,const D*vy,
                    D dt,D*stock,D*book){
    std::vector<I> order;
    std::vector<D> z(n);
    for(I i=0;i<n;++i){
        if(!std::isfinite(stock[i]) || stock[i]<0. || !(A[i]>0.))return -1;
        z[i]=bed[i]+H[i];
        if(iced[i])order.push_back(i);
    }
    std::sort(order.begin(),order.end(),[&](I i,I j){
        return z[i]>z[j] || (z[i]==z[j] && i<j);
    });
    D moved=0.,work=0.,max_c=0.,landed=0.;
    struct Demand { I j; D amount; D dz; };
    std::vector<Demand> demand;
    for(I i:order){
        if(stock[i]==0.)continue;
        demand.clear();
        D total=0.;
        for(I k=p[i];k<p[i+1];++k){
            I j=nb[k];
            if(z[i]<=z[j])continue;
            D dx=xy[2*j]-xy[2*i], dy=xy[2*j+1]-xy[2*i+1];
            D proj=(dx*vx[i]+dy*vy[i])/L[k];
            if(proj<=0.)continue;
            D q=width[k]*proj;
            D dz=(z[i]+stock[i])-(z[j]+stock[j]);
            demand.push_back({j,q,dz});
            total+=q;
        }
        if(total<=0.)continue;
        D c=dt*total/A[i];
        max_c=std::max(max_c,c);
        D available=stock[i]*A[i];
        D requested=0.;
        for(auto& e:demand){
            e.amount*=dt*stock[i]/(1.+c);
            requested+=e.amount;
        }

        // Coupled bound. The donor cannot end lower than any receiver that
        // got positive volume from it. Solve all face constraints at once.
        auto accept=[&](const Demand& e,D X){
            return std::min(e.amount,A[e.j]*std::max(0.,e.dz-X/A[i]));
        };
        D hi=requested,lo=0.;
        for(int k=0;k<52 && hi>lo;++k){
            D X=k==0 ? hi : lo+.5*(hi-lo);
            D value=0.;
            for(const auto& e:demand)value+=accept(e,X);
            if(k==0 && value==hi)break;
            if(value<=X)hi=X;
            else lo=X;
        }
        D sent=0.;
        for(const auto& e:demand)sent+=accept(e,hi);
        if(sent<=0.)continue;
        D scale=std::min(1.,available/sent);
        D drop=0.;
        for(const auto& e:demand){
            D amount=accept(e,hi)*scale;
            if(amount<=0.)continue;
            D final_dz=e.dz-(sent*scale/A[i]+amount/A[e.j]);
            if(final_dz < -1.e-9)return -2;
            drop+=.5*amount*(e.dz+final_dz);
            stock[e.j]+=amount/A[e.j];
            if(!iced[e.j])landed+=amount;
        }
        stock[i]=(sent>=available) ? 0. : (available-sent)/A[i];
        moved+=sent*scale;
        work+=drop;
    }
    book[0]=moved;
    book[1]=work;
    book[2]=max_c;
    book[3]=landed;
    return 0;
}
