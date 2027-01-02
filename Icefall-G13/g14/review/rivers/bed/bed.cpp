// A river bed worked by floods, on the same irregular points as the land. Shallow water (finite volumes, HLL fluxes, hydrostatic reconstruction after Audusse and others 2004) and gravel moved by it.
// Nothing here knows what a bar, a pool or an island is. SI metres and seconds.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using std::vector;using std::max;using std::min;typedef double D;typedef int32_t I;
#define X extern "C"
const D G=9.81;
struct Par{D n,dry,cfl,d50,poro,slope,repose,factor,spiral,shields;};
// state: z ground, s loose thickness, h water depth, hu, hv flow. src: water brought in per point, m3/s. edge: 1 where water may leave freely, with its bed slope in so
X I run(I N,I E,const I*a,const I*b,const D*L,const D*w,const D*nx,const D*ny,const D*A,const uint8_t*edge,const D*so,const uint8_t*fix,const D*src,const D*par,D T,I most,I every,D*z,D*s,D*h,D*hu,D*hv,D*book,D*dur){
  Par P;D*pp=(D*)&P;for(int k=0;k<10;k++)pp[k]=par[k];
  vector<D> dh(N),dm(N),dn(N),dz(N),qx(N),qy(N),acc(N);vector<I> act,cel;vector<uint8_t> on(N);
  vector<D> edgew(N,0.);for(I i=0;i<N;i++)if(edge[i])edgew[i]=std::sqrt(A[i]);
  D t=0,in=0,out=0,sin=0,sout=0,wait=0;I n=0;
  vector<uint8_t> nx_(N);
  auto pick=[&]{ // wet points and five rings of dry ones around them, so that water cannot outrun the list before it is made again
    for(I i=0;i<N;i++)on[i]=h[i]>P.dry||src[i]>0;
    for(int ring=0;ring<5;ring++){nx_=on;for(I e=0;e<E;e++){I i=a[e],j=b[e];if(on[i]!=on[j])nx_[i]=nx_[j]=1;}on.swap(nx_);}
    act.clear();cel.clear();for(I e=0;e<E;e++)if(on[a[e]]&&on[b[e]])act.push_back(e);for(I i=0;i<N;i++)if(on[i])cel.push_back(i);};
  pick();D dt=.02,fast=0,top=5;for(I i=0;i<N;i++)if(src[i]>0)top=min(top,.05*A[i]/src[i]);
  while(t<T&&n<most){
    dt=min(min(top,1.2*dt),P.cfl/max(fast*1.05,1e-3));fast=0; // step length from the fastest wave of the last step
    if(n%8==7)pick();
    D d=min(dt,T-t);
    for(I i:cel){dh[i]=dm[i]=dn[i]=0;}
    for(I e:act){I i=a[e],j=b[e];D hi=h[i],hj=h[j];if(hi<=P.dry&&hj<=P.dry)continue;
      D zm=max(z[i],z[j]),l=max(0.,hi+z[i]-zm),r=max(0.,hj+z[j]-zm);if(l<=P.dry&&r<=P.dry){D f=.5*G;dm[i]-=w[e]*f*hi*hi*nx[e];dn[i]-=w[e]*f*hi*hi*ny[e];dm[j]+=w[e]*f*hj*hj*nx[e];dn[j]+=w[e]*f*hj*hj*ny[e];
        dm[i]+=w[e]*f*hi*hi*nx[e];dn[i]+=w[e]*f*hi*hi*ny[e];dm[j]-=w[e]*f*hj*hj*nx[e];dn[j]-=w[e]*f*hj*hj*ny[e];continue;}
      D ui=0,vi=0,uj=0,vj=0;if(hi>P.dry){ui=(hu[i]*nx[e]+hv[i]*ny[e])/hi;vi=(-hu[i]*ny[e]+hv[i]*nx[e])/hi;}if(hj>P.dry){uj=(hu[j]*nx[e]+hv[j]*ny[e])/hj;vj=(-hu[j]*ny[e]+hv[j]*nx[e])/hj;}
      D cl=std::sqrt(G*l),cr=std::sqrt(G*r);if(l>P.dry)fast=max(fast,(std::sqrt(ui*ui+vi*vi)+cl)/L[e]);if(r>P.dry)fast=max(fast,(std::sqrt(uj*uj+vj*vj)+cr)/L[e]);D sl=min(l>0?ui-cl:uj-2*cr,r>0?uj-cr:ui-cl),sr=max(r>0?uj+cr:ui+2*cl,l>0?ui+cl:uj+cr),F,M;
      D f0=l*ui,f1=r*uj,m0=l*ui*ui+.5*G*l*l,m1=r*uj*uj+.5*G*r*r;
      if(sl>=0){F=f0;M=m0;}else if(sr<=0){F=f1;M=m1;}else{D q=1/(sr-sl);F=(sr*f0-sl*f1+sl*sr*(r-l))*q;M=(sr*m0-sl*m1+sl*sr*(f1-f0))*q;}
      D Tt=F*(F>=0?vi:vj);
      D Mi=M-.5*G*l*l,Mj=M-.5*G*r*r; // the still-water part cancels against the slope of the ground
      dh[i]-=w[e]*F;dh[j]+=w[e]*F;
      dm[i]-=w[e]*(Mi*nx[e]-Tt*ny[e]);dn[i]-=w[e]*(Mi*ny[e]+Tt*nx[e]);
      dm[j]+=w[e]*(Mj*nx[e]-Tt*ny[e]);dn[j]+=w[e]*(Mj*ny[e]+Tt*nx[e]);}
    for(I i:cel){
      D g=d/A[i],H=h[i]+dh[i]*g+src[i]*g;in+=src[i]*d;
      if(edge[i]&&H>P.dry){D q=min(H*std::sqrt(max(so[i],1e-4))*std::pow(H,2./3.)/P.n,H*std::sqrt(G*H))*edgew[i]*g;q=min(q,H);D keep=(H-q)/H;out+=q*A[i];H-=q;hu[i]*=keep;hv[i]*=keep;}
      if(H<0){in-=H*A[i];H=0;}
      D x=hu[i]+dm[i]*g,y=hv[i]+dn[i]*g;
      if(H<=P.dry){x=y=0;}else{D v=std::sqrt(x*x+y*y)/H,fr=1/(1+G*P.n*P.n*v*d/std::pow(H,4./3.));x*=fr;y*=fr;}
      h[i]=H;hu[i]=x;hv[i]=y;}
    t+=d;n++;wait+=d;
    if(P.factor>0&&n%every==0){
      // gravel: Meyer-Peter and Mueller (1948) with the corrected threshold of Wong and Parker (2006), on the grain part of the drag; turned by the spiral flow in bends and by the side slope
      D ng=P.d50>0?std::pow(P.d50,1./6.)/21.1:P.n,scale=std::sqrt(1.65*G*P.d50*P.d50*P.d50);
      for(I i:cel){qx[i]=qy[i]=0;dz[i]=0;acc[i]=0;if(h[i]<=.02)continue;D u=hu[i]/h[i],v=hv[i]/h[i],V=std::sqrt(u*u+v*v);if(V<.05)continue;
        D th=ng*ng*V*V/(1.65*P.d50*std::cbrt(h[i]))*std::sqrt(P.n/ng);D ex=th-P.shields;if(ex<=0)continue;D q=3.97*ex*std::sqrt(ex)*scale;qx[i]=q*u/V;qy[i]=q*v/V;acc[i]=th;}
      if(P.spiral>0){ // curvature of the flow lines from the velocity field
        static vector<D> gx,gy,hx,hy;gx.assign(N,0);gy.assign(N,0);hx.assign(N,0);hy.assign(N,0);
        for(I e:act){I i=a[e],j=b[e];if(h[i]<=.02||h[j]<=.02)continue;D u=.5*(hu[i]/h[i]+hu[j]/h[j]),v=.5*(hv[i]/h[i]+hv[j]/h[j]);D u0=hu[i]/h[i],v0=hv[i]/h[i],u1=hu[j]/h[j],v1=hv[j]/h[j];
          gx[i]+=w[e]*(u-u0)*nx[e];gy[i]+=w[e]*(u-u0)*ny[e];hx[i]+=w[e]*(v-v0)*nx[e];hy[i]+=w[e]*(v-v0)*ny[e];
          gx[j]-=w[e]*(u-u1)*nx[e];gy[j]-=w[e]*(u-u1)*ny[e];hx[j]-=w[e]*(v-v1)*nx[e];hy[j]-=w[e]*(v-v1)*ny[e];}
        for(I i:cel){if(acc[i]<=0)continue;D u=hu[i]/h[i],v=hv[i]/h[i],V=std::sqrt(u*u+v*v);D k=(u*u*hx[i]+u*v*(hy[i]-gx[i])-v*v*gy[i])/(A[i]*V*V*V);D tn=max(-.5,min(.5,-P.spiral*h[i]*k)),c=1/std::sqrt(1+tn*tn),sn=tn*c,x=qx[i],y=qy[i];qx[i]=x*c-y*sn;qy[i]=x*sn+y*c;}}
      D f=P.factor*wait/(1-P.poro);wait=0;
      for(I e:act){I i=a[e],j=b[e];D qi=std::hypot(qx[i],qy[i]),qj=std::hypot(qx[j],qy[j]);if(qi+qj<=0||h[i]<=.02||h[j]<=.02){
          // a wet bed point with moving gravel undercuts a dry bank beside it: handled by the slope limit below
          continue;}
        D c=.5*((qx[i]+qx[j])*nx[e]+(qy[i]+qy[j])*ny[e]),q=c>=0?qx[i]*nx[e]+qy[i]*ny[e]:qx[j]*nx[e]+qy[j]*ny[e];if(q*c<0)q=0;
        D th=.5*(acc[i]+acc[j]),hm=.5*(h[i]+h[j]),ft=9*std::pow(P.d50/hm,.3)*std::sqrt(max(th,1e-6));q-=P.slope*.5*(qi+qj)/max(ft,.2)*(z[j]-z[i])/L[e];
        D V=q*w[e]*f;I u=V>0?i:j;D can=max(0.,s[u])*A[u]*.2;V=max(-can,min(can,V));dz[i]-=V/A[i];dz[j]+=V/A[j];}
      for(I i:cel){if(dz[i]==0)continue;if(fix[i]){(dz[i]<0?sin:sout)+=std::fabs(dz[i])*A[i];continue;} // the first and last points keep their height: what leaves them is the supply from upstream
        D q=max(dz[i],-s[i]);z[i]+=q;s[i]+=q;}
      // loose ground steeper than it can stand slides into the water
      for(I e:act){I i=a[e],j=b[e];if(z[i]<z[j])std::swap(i,j);if(h[j]<=.02)continue;D ex=z[i]-z[j]-P.repose*L[e];if(ex<=0||s[i]<=0||fix[i]||fix[j])continue;D V=min(ex*.25*min(A[i],A[j]),s[i]*A[i]);z[i]-=V/A[i];s[i]-=V/A[i];z[j]+=V/A[j];s[j]+=V/A[j];}
    }
  }
  book[0]=in;book[1]=out;book[2]=sin;book[3]=sout;book[4]=n;*dur=t;return n;
}
