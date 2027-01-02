// Waves on points closer than 20 m (private test). With every m[i]=1, or with all switches off, coast_open gives what the engine's coast13 gives.
#include <cmath>
#include <cstdint>
#include <queue>
#include <vector>
#include <algorithm>
typedef int32_t I;typedef double D;using namespace std;
#define X extern "C"
// The engine's wave solve, kept apart by direction, for a few raster cells: S[cell][direction] sums to its exposure.
X void shares(I n,D dx,const uint8_t*wet,const D*depth,I dirs,const D*wt,const D*ang,D ref,I nc,const I*cell,D*S){
#pragma omp parallel for schedule(dynamic,8)
  for(I c=0;c<nc;c++){I i=cell[c]/n,j=cell[c]%n;for(I d=0;d<dirs;d++){D x=j+.5,y=i+.5,cx=cos(ang[d]),sy=sin(ang[d]);D r=0,pass=1;while(true){x+=cx;y+=sy;r+=dx;I a=(I)floor(y),b=(I)floor(x);if(a<0||b<0||a>=n||b>=n){r=1e9;break;}if(!wet[a*n+b])break;
        if(depth&&r>=2*dx){D q=.6*(depth[a*n+b]+1.5)/5.;pass=min(pass,q*q);} if(r>ref*6||pass<1e-3)break;}
      S[c*dirs+d]=wt[d]*(1-exp(-r/ref))*pass;}}
}
// Share of those waves that still reach a point when only directions with open water for R metres count.
X void view(I ns,const I*sel,const D*xy,const I*cellof,const D*S,I dirs,const D*ang,I nx,I ny,D x0,D y0,D df,const uint8_t*water,D from,D R,D*V){
#pragma omp parallel for schedule(static,512)
  for(I s=0;s<ns;s++){I i=sel[s];const D*w=S+(size_t)cellof[s]*dirs;D all=0,see=0;for(I d=0;d<dirs;d++){if(w[d]<=0)continue;all+=w[d];D cx=cos(ang[d]),sy=sin(ang[d]);bool ok=true;
      for(D r=from;r<=R;r+=df){I b=(I)floor((xy[2*i]+r*cx-x0)/df),a=(I)floor((xy[2*i+1]+r*sy-y0)/df);if(a<0||b<0||a>=ny||b>=nx)break;if(!water[(size_t)a*nx+b]){ok=false;break;}}
      if(ok)see+=w[d];}
    V[i]=all>0?see/all:1.;}
}
// Bare rock between low and high tide that touches the sea lies awash at high tide: waves run over it to whatever stands behind.
X I awash(I N,const I*p,const I*nb,const I*m,const D*bed,const D*sed,D sea,D tide,const uint8_t*ocean,uint8_t*out){
  vector<I> st;I n=0;for(I i=0;i<N;i++){out[i]=0;if(ocean[i])st.push_back(i);}
  while(!st.empty()){I i=st.back();st.pop_back();for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(ocean[j]||out[j]||m[j]<2||sed[j]>=.2||bed[j]>sea+tide)continue;out[j]=1;n++;st.push_back(j);}}
  return n;
}
// The engine's coast13 with three switches for finer points. view: each sea point's share of the waves. all: a point is cut from every side that is open to the sea, not from one. tide: waves cut rock
// down to high tide, where the foot of a cliff lies, and the ledge that is left goes on wearing down by the engine's own rule for rock under water; the engine drops it to 0.6 m below the sea at once.
static D SIDES=.766; // with this share a straight cliff goes back as fast as in the engine, within 2% at 5 and 2 m and for two directions of the shore (sides.py)
X void sides(D c){SIDES=c;}
X D coast_open(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const I*m,uint8_t*ocean,D*expo,D*see,const D*rate,D sea,D dt,D tide,I all,D*notch,D*bed,D*sed,D*load,D*wear,D*book){
  typedef pair<D,pair<I,I>> E;priority_queue<E,vector<E>,greater<E>> heap;
  vector<D> start(N,-1.),last(N,0.),vel(N,0.),done(N,0.);vector<I> parent(N,-1),ver(N,0),front;D tot=0.;
  auto act=[&](I i,D t){
    if(ocean[i]||bed[i]<=sea-.6)return;
    bool fine=m[i]>1;if(start[i]>=0.&&!(fine&&all))return;
    I o=-1;D best=0.,sum=0.;
    for(I k=p[i];k<p[i+1];++k){I j=nb[k];if(!ocean[j])continue;D e=fine?expo[j]*see[j]:expo[j];D v=e/L[k];if(fine&&all)sum+=SIDES*e*fw[k]/A[i];if(v>best){best=v;o=j;}}
    if(o<0)return;
    if(fine&&tide>0.&&sed[i]<.2&&bed[i]<=sea+tide){if(start[i]<0.){start[i]=t;parent[i]=o;heap.push({t,{i,-1}});}return;}
    D ht=max(1.,bed[i]-sea),cover=min(1.,max(0.,sed[i]/max(1.,bed[i]-sea+1.)));
    D er=(1.-cover)*rate[i]+.25*cover,f=(fine&&all?sum:best)*er*min(1.,25./ht+.25);
    if(f<=0.)return;
    if(start[i]<0.){start[i]=t;front.push_back(i);}else{done[i]+=vel[i]*(t-last[i]);if(f<=vel[i])f=vel[i];}
    last[i]=t;vel[i]=f;parent[i]=o;ver[i]++;
    D t1=t+max(0.,1.-notch[i]-done[i])/f;if(t1<=dt)heap.push({t1,{i,ver[i]}});
  };
  for(I i=0;i<N;++i)if(!ocean[i])act(i,0.);
  for(;!heap.empty();){
    auto e=heap.top();heap.pop();I i=e.second.first,q=e.second.second,j=parent[i];if(ocean[i]||(q>=0&&q!=ver[i]))continue;
    if(q>=0){D z=sea-.6;if(m[i]>1&&tide>0.){z=min(bed[i],max(z,min(bed[i]-sed[i],sea+tide)));if(z>sea-.6){book[0]+=1;book[1]+=(z-(sea-.6))*A[i];}}
      D cut=bed[i]-z,V=cut*A[i];wear[i]+=cut;sed[i]=max(0.,sed[i]-cut);bed[i]=z;load[j]+=V;tot+=V;book[2]+=1;}
    start[i]=e.first;ocean[i]=1;expo[i]=expo[j];see[i]=see[j];notch[i]=0.;
    for(I k=p[i];k<p[i+1];++k)act(nb[k],e.first);
  }
  for(I i:front)if(!ocean[i]){if(done[i]==0.)notch[i]+=vel[i]*(dt-last[i]);else notch[i]+=done[i]+vel[i]*(dt-last[i]);}
  for(I i=0;i<N;++i)if(ocean[i]&&sed[i]<.2){
    D h=sea-bed[i];
    if(h<8.){D years=parent[i]<0?dt:max(0.,dt-start[i]);bool fine=m[i]>1;
      D cut=min(max(0.,8.-h),expo[i]*(fine?see[i]:1.)*rate[i]*.06*years*std::exp(-(fine?max(0.,h):h)/3.5));
      bed[i]-=cut;wear[i]+=cut;tot+=cut*A[i];load[i]+=cut*A[i];}
  }
  return tot;
}
