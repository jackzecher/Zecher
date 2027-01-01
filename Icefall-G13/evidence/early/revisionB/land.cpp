// Island formation kernel. SI metres, years. Edge-based finite volumes on an irregular triangulation.
// Every routine moves material between nodes or a named ledger account. None knows about features, scores or cameras.
#include <vector>
#include <queue>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <random>
#include <omp.h>
using std::vector; using std::max; using std::min;
typedef double D; typedef int I;
#define X extern "C"
#include "watershed.hpp"
#include "shore.hpp"
struct G{I N;const I*p;const I*nb;const D*L;const D*w;const D*A;}; // CSR neighbours, edge length, face width, area
// ---- drainage: priority flood on the current bed (+ice). Pop order is a topological order, outlet first.
X int route(I N,const I*p,const I*nb,const D*L,const D*bed,const D*ice,const uint8_t*rim,D sea,
            uint8_t*ocean,D*w,I*rec,D*len,I*ord){
  vector<I> st; for(I i=0;i<N;i++)ocean[i]=0;
  for(I i=0;i<N;i++) if(rim[i]){ocean[i]=1;st.push_back(i);}
  while(!st.empty()){I i=st.back();st.pop_back();for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!ocean[j]&&bed[j]<sea&&ice[j]<1.12*(sea-bed[j])){ocean[j]=1;st.push_back(j);}}}
  typedef std::pair<D,I> P; std::priority_queue<P,vector<P>,std::greater<P>> pq; vector<I> pit; size_t ph=0;
  vector<uint8_t> seen(N,0); I n=0;
  for(I i=0;i<N;i++){if(ocean[i]){seen[i]=2;w[i]=sea;rec[i]=i;len[i]=1;ord[n++]=i;}}
  auto s=[&](I i){return bed[i]+ice[i];};
  for(I i=0;i<N;i++)if(ocean[i])for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!seen[j]){seen[j]=1;w[j]=max(s(j),sea);rec[j]=i;len[j]=L[k];pq.push({w[j],j});}}
  while(!pq.empty()||ph<pit.size()){
    I i; if(ph<pit.size()){i=pit[ph++];if(ph==pit.size()){pit.clear();ph=0;}} else {i=pq.top().second;pq.pop();}
    seen[i]=2; ord[n++]=i;
    // steepest strictly lower settled neighbour; otherwise flood parent
    if(s(i)>=w[i]){D best=0;I b=-1;D bl=1;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(seen[j]==2&&w[j]<w[i]){D g=(w[i]-w[j])/L[k];if(g>best){best=g;b=j;bl=L[k];}}}if(b>=0){rec[i]=b;len[i]=bl;}}
    for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!seen[j]){seen[j]=1;rec[j]=i;len[j]=L[k];if(s(j)<=w[i]){w[j]=w[i];pit.push_back(j);}else{w[j]=s(j);pq.push({w[j],j});}}}
  }
  return n;
}
X void accum(I N,const I*rec,const I*ord,const D*src,D*q){
  for(I i=0;i<N;i++)q[i]=src[i];
  for(I a=N-1;a>=0;a--){I i=ord[a];if(rec[i]!=i)q[rec[i]]+=q[i];}
}
// ---- shared stream power, linear in slope: E/Kd + Qs/(Kt q) = f q^m S. Direct tree solution (after Hergarten 2020; equivalent to Davy & Lague / Yuan et al.)
// mode: 0 river, 1 under ice (prescribed cut gl), 2 lake. Loose cover s first, then rock.
X int fluvial13(I N,const I*rec,const D*len,const I*ord,const D*A,const uint8_t*ocean,const uint8_t*mode,const D*w,const D*q,
     const D*Kr,const D*Ks,D Kt,const D*qc,D m,D dt,const D*gl,const D*extra,D trap,D*bed,D*sed,D*out,D*book,const I*p,const I*nb,const D*L,const D*fast,D*hist,D*age,D*freq,D*floodlog){
  // All submerged columns sharing the same outlet and stage are one settling pool.
  // The overflow parameter is a velocity (m/yr) rather than a per-node probability.
  vector<I> outlet(N,-1); vector<D> room(N),area(N),retained(N);
  for(I k=0;k<N;++k){
    I i=ord[k]; if(mode[i]!=2||ocean[i])continue;
    I r=rec[i];I b=outlet[i]=(outlet[r]>=0&&std::abs(w[r]-w[i])<1.e-6)?outlet[r]:i;
    area[b]+=A[i];room[b]+=max(0.,w[i]-.05-bed[i])*A[i];}
  auto settle=[&](I i,D fl){return min(max(0.,fl)*(-std::expm1(-trap*area[i]/max(q[i],1.e-8))),room[i]/dt);};
  vector<D> a(N,0),b(N,0),c0(N),c1(N),kd(N),h1(N); vector<uint8_t> rock(N,0);
  D v0=0; for(I i=0;i<N;i++)v0+=bed[i]*A[i];
  vector<D> P(N); 
#pragma omp parallel for
  for(I i=0;i<N;i++){D x=q[i]/max(1.e-6,qc[i]); P[i]=(q[i]<=.001?0.:pow(q[i],m)*(1-exp(-x))/len[i]);}
  int pass,chg=0; vector<D> Q(N);
  for(pass=0;pass<12;pass++){
    std::fill(a.begin(),a.end(),0);std::fill(b.begin(),b.end(),0);
    for(I n=N-1;n>=0;n--){I i=ord[n]; if(ocean[i])continue; I r=rec[i];
      D sa=a[i]+extra[i],sb=b[i],h0=bed[i];
      if(mode[i]==1){ // ice carries everything through; bed prescribed
        D h=h0-gl[i]; c0[i]=h;c1[i]=0; if(!ocean[r]){a[r]+=sa+sb*h+A[i]*gl[i]/dt;} else Q[i]=0; continue;}
      if(mode[i]==2){ // still water: bed held here, settling handled after the sweep
        c0[i]=h0;c1[i]=0; D f=sa+sb*w[i];
        if(outlet[i]!=i)a[outlet[i]]+=f;
        else if(!ocean[r])a[r]+=f-settle(i,f);
        continue;}
      D pre=rock[i]?min(sed[i],1e9):0.; D K=rock[i]?Kr[i]:Ks[i];
      // (h0-pre-h)/(dt K) + [sa+sb h + A (h0-h)/dt]/(Kt q) = P (h - hb)
      D iK=1/(dt*K), it=1/(Kt*q[i]);
      D rh=(h0-pre)*iK+(sa+A[i]*h0/dt)*it, lh=P[i]+iK+(A[i]/dt-sb)*it;
      c0[i]=rh/lh;c1[i]=P[i]/lh;
      if(!ocean[r]){D f0=sa+A[i]*h0/dt,f1=sb-A[i]/dt; a[r]+=f0+f1*c0[i]; b[r]+=f1*c1[i];}
    }
    chg=0;
    for(I n=0;n<N;n++){I i=ord[n]; if(ocean[i]){h1[i]=bed[i];continue;} I r=rec[i];
      D hb=mode[r]==2?w[r]:(ocean[r]?w[r]:h1[r]); if(mode[r]==1)hb=h1[r];
      h1[i]=c0[i]+c1[i]*hb;
      if(mode[i]==0){D cut=bed[i]-h1[i];
        if(!rock[i]&&cut>sed[i]*(1+1e-12)+1e-12){rock[i]=1;chg++;}
        else if(rock[i]&&cut<sed[i]){ if(pass<6){rock[i]=0;chg++;} }}
    }
    if(!chg)break;
  }
  Spillage event(N,p,nb,L,A,fast,q,ocean,mode,bed,sed,hist,age,freq,floodlog,dt);
  // exact flux from committed heights. A node receiving nothing cannot deposit: clip and pass on.
  std::fill(Q.begin(),Q.end(),0); D clip=0,trapv=0,outv=0; vector<D> hold(N,0);
  for(I n=N-1;n>=0;n--){I i=ord[n]; if(ocean[i]){event.route(i,i);out[i]=Q[i]*dt;outv+=out[i];continue;}
    D in=Q[i]+extra[i];
    if(mode[i]==2){
      event.route(i,rec[i]);if(outlet[i]!=i)Q[outlet[i]]+=in;
      else { D dep=settle(i,in);retained[i]=dep*dt;trapv+=dep*dt;Q[rec[i]]+=in-dep;}
      continue;
    }
    D dh=h1[i]-bed[i]; 
    if(mode[i]==0&&dh>0&&dh*A[i]>in*dt){clip+=dh*A[i]-in*dt;dh=in*dt/A[i];}
    if(dh<0){D t=min(sed[i],-dh);sed[i]-=t;} else sed[i]+=dh;
    bed[i]+=dh;
    D flux=max(0.,in-dh*A[i]/dt);
    if(p&&mode[i]==0)flux=event.spill(i,len[i],max(0.,(w[i]-w[rec[i]])/len[i]),flux);
    event.route(i,rec[i]);Q[rec[i]]+=flux;
  }
  for(I i=0;i<N;i++)if(outlet[i]>=0){
    I b=outlet[i];D dep=retained[b]*max(0.,w[i]-.05-bed[i])/max(room[b],1.e-16);
    sed[i]+=dep;bed[i]+=dep;
  }
  event.finish(N);
  D v1=0; D ex=0; for(I i=0;i<N;i++){v1+=bed[i]*A[i];ex+=extra[i]*dt;}
  book[0]=v1-v0;book[1]=outv;book[2]=ex;book[3]=trapv;book[4]=clip;book[5]=chg;
  // consistency: share of solid transfer that finishes the step on an adverse slope
  D rev=0,tot=0;for(I i=0;i<N;i++)if(!ocean[i]&&mode[i]==0&&rec[i]!=i&&!ocean[rec[i]]&&mode[rec[i]]==0){D f=Q[i];tot+=q[i];if(bed[i]<bed[rec[i]]-.08)rev+=q[i];}
  book[6]=rev/max(tot,1e-30);
  return pass;
}
// G12 test ABI. Same solver, no lateral exchange without a mesh.
X int fluvial(I N,const I*rec,const D*len,const I*ord,const D*A,const uint8_t*ocean,const uint8_t*mode,const D*w,const D*q,
     const D*Kr,const D*Ks,D Kt,const D*qc,D m,D dt,const D*gl,const D*extra,D trap,D*bed,D*sed,D*out,D*book){
   vector<D> none(N);D ledger[8]={};
   return fluvial13(N,rec,len,ord,A,ocean,mode,w,q,Kr,Ks,Kt,qc,m,dt,gl,extra,1200.,bed,sed,out,book,nullptr,nullptr,nullptr,none.data(),none.data(),none.data(),none.data(),ledger);
}
// ---- debris flows in steep valley heads: E = k S^6 (A/2e4)^0.15 (McGuire et al. 2023, Struble et al. 2023: slope power about 6, nearly linear in depth,
// and depth grows weakly with area). Solved implicitly from the valley up. Debris runs down the flow path and stops where it flattens below 0.12, building a fan there.
X D chutes(I N,const I*rec,const D*len,const I*ord,const D*A,const D*up,const uint8_t*ocean,const uint8_t*mode,const D*k,D dt,D*bed,D*sed,D*pend,D*cutm,D head,D ref,D pw){ // head: ground a hollow needs above it to fill and run
  vector<D> go(N,0);D tot=0;
  for(I n=0;n<N;n++){I i=ord[n],r=rec[i];if(ocean[i]||r==i||mode[i]!=0)continue;D h0=bed[i],hb=bed[r];D s0=(h0-hb)/len[i];if(s0<.2)continue;
    D c=dt*k[i]*pow(up[i]/ref,pw)*(1-exp(-(up[i]-A[i])*(up[i]-A[i])/(head*head))); if(c<=0)continue; // monitored debris-flow basins drain about 0.01 to 0.06 km2
    // cut to where the bed would come to rest at rate cc; loose debris goes fifteen times faster than rock, and rock only with the time left. Fitted to channels no steeper than about 45 degrees;
    // steeper rock holds no debris to scour with, so the rate stops rising there
    auto solve=[&](D top,D cc){D lo=hb,hi=top;for(int t=0;t<40&&hi-lo>1e-5;t++){D h=.5*(lo+hi),s=min(1.,(h-hb)/len[i]),e=cc*s*s*s*s*s*s;if(h-top+e>0)hi=h;else lo=h;}return top-.5*(lo+hi);};
    D cut;if(sed[i]>.02){cut=solve(h0,15*c);if(cut>sed[i]){D left=1-sed[i]/cut;cut=sed[i]+solve(h0-sed[i],c*left);}}else cut=solve(h0,c);
    if(cut<1e-6)continue;bed[i]=h0-cut;sed[i]-=min(sed[i],cut);cutm[i]+=cut;go[i]=cut*A[i];tot+=go[i];}
  for(I n=N-1;n>=0;n--){I i=ord[n];if(go[i]<=0)continue;I r=rec[i];D s=(bed[i]-bed[r])/len[i];
    if(ocean[i]||r==i||mode[i]!=0||s<.12){pend[i]+=go[i];}else go[r]+=go[i];go[i]=0;}
  return tot;
}
// ---- bank attack on the outside of bends (after Langston & Tucker 2018). Sub-spacing retreat accumulates until the bank node joins the floor.
X D lateral(I N,const I*p,const I*nb,const D*xy,const D*L,const D*A,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*Kr,const D*Ks,D m,D qmin,D Cl,D dt,uint64_t seed,D*acc,D*bed,D*sed,D*pend){
  vector<I> don(N,-1);for(I i=0;i<N;i++){I r=rec[i];if(r!=i&&!ocean[i]&&(don[r]<0||q[i]>q[don[r]]))don[r]=i;}
  std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(-1,1);D tot=0;
  for(I i=0;i<N;i++){D rn=U(g);if(ocean[i]||mode[i]!=0||q[i]<qmin)continue;I d=don[i],r=rec[i];if(d<0||r==i)continue;
    D ax=xy[2*i]-xy[2*d],ay=xy[2*i+1]-xy[2*d+1],bx=xy[2*r]-xy[2*i],by=xy[2*r+1]-xy[2*i+1];D la=hypot(ax,ay),lb=hypot(bx,by);D cx=ax/la-bx/lb,cy=ay/la-by/lb;D tx=ax/la+bx/lb,ty=ay/la+by/lb;D tl=hypot(tx,ty)+1e-9;cx+=-ty/tl*rn*.35;cy+=tx/tl*rn*.35;
    I j=-1;D best=.1;D lj=1;for(I k=p[i];k<p[i+1];k++){I c=nb[k];if(c==d||c==r||ocean[c]||mode[c]!=0||q[c]>.5*q[i])continue;D s=((xy[2*c]-xy[2*i])*cx+(xy[2*c+1]-xy[2*i+1])*cy)/L[k];if(s>best){best=s;j=c;lj=L[k];}}
    if(j<0)continue;D H=bed[j]-bed[i];if(H<.4)continue;D S=max(5e-4,(bed[i]-bed[r])/len[i]);D al=min(1.,sed[j]/H);D K=al*Ks[j]+(1-al)*Kr[j];
    D bend=min(1.5,hypot(cx,cy)+.15);acc[j]+=Cl*K*pow(q[i],m)*pow(S,.7)*bend*dt/lj*(12./(12.+H)); if(acc[j]<1)continue;acc[j]=0;
    D v=(H-.1)*A[j];pend[i]+=v;tot+=v;sed[j]=max(0.,sed[j]-(H-.1));bed[j]=bed[i]+.1;}
  return tot;}
// ---- soil production and creep (explicit, substepped), Roering-type nonlinear with upwind supply limit
X void creep(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*prod,const D*Dc,D Sc,D dt,int sub,D*bed,D*sed){
  vector<D> dh(N); D h=dt/sub;
#pragma omp parallel for
  for(I i=0;i<N;i++)if(!skip[i])sed[i]+=0.45*log1p(prod[i]*dt*exp(-sed[i]/0.45)/0.45);
  for(int t=0;t<sub;t++){
    vector<D> outf(N,0);
#pragma omp parallel for schedule(static,4096)
    for(I i=0;i<N;i++){ if(skip[i])continue; for(I k=p[i];k<p[i+1];k++){I j=nb[k];D g=(bed[i]-bed[j])/L[k];if(g>0){D r=min(g/Sc,.97);outf[i]+=Dc[i]*g/(1-r*r)*fw[k]*h;}}}
#pragma omp parallel for schedule(static,4096)
    for(I i=0;i<N;i++){D s=0; for(I k=p[i];k<p[i+1];k++){I j=nb[k];I d=bed[i]>bed[j]?i:j;if(skip[d])continue;D g=fabs(bed[i]-bed[j])/L[k];D r=min(g/Sc,.97);D f=Dc[d]*g/(1-r*r)*fw[k]*h;
        D have=sed[d]*A[d]*.5; if(outf[d]>have)f*=have/outf[d]; s+=(d==i)?-f:f;} dh[i]=s/A[i];}
#pragma omp parallel for
    for(I i=0;i<N;i++){bed[i]+=dh[i];sed[i]=max(0.,sed[i]+dh[i]);}
  }
}
// ---- loose material above repose slides down edges, high to low; conservative
X D repose(I N,const I*p,const I*nb,const D*L,const D*A,D sea,D tdry,D twet,int sweeps,D*bed,D*sed,const D*root){
  auto lim=[&](I i){return bed[i]<sea?twet:tdry+(root?root[i]*exp(-sed[i]/1.5):0.);}; // roots hold thin soil steeper than loose rubble
  D moved=0; vector<I> act,nx; vector<uint8_t> in(N,0);
  {vector<uint8_t> go(N,0); // start from the nodes that are actually too steep
#pragma omp parallel for schedule(static,4096)
   for(I i=0;i<N;i++)if(sed[i]>.02){D t=lim(i),deep=bed[i]<sea-150?1.:0.;for(I k=p[i];k<p[i+1];k++)if(bed[i]-bed[nb[k]]-t*L[k]>.02+.002*L[k]+deep*(.5+.01*L[k])){go[i]=1;break;}}
   for(I i=0;i<N;i++)if(go[i])act.push_back(i);}
  for(int s=0;s<sweeps&&!act.empty();s++){
    std::sort(act.begin(),act.end(),[&](I a,I b){return bed[a]>bed[b]||(bed[a]==bed[b]&&a<b);}); nx.clear();
    for(I i:act){ in[i]=0; if(sed[i]<=.02)continue; D t=lim(i); D worst=0;I b=-1;D bl=1;
      for(I k=p[i];k<p[i+1];k++){I j=nb[k];D e=(bed[i]-bed[j])-t*L[k];if(e/L[k]>worst){worst=e/L[k];b=j;bl=L[k];}}
      if(b<0||worst*bl<.02+.002*bl+(bed[i]<sea-150?.5+.01*bl:0.))continue; // tolerance: 6 cm at 20 m spacing, 0.7 m on the deep sea floor
      D v=min(sed[i],worst*bl*A[b]/(A[i]+A[b])*1.0); bed[i]-=v;sed[i]-=v;D g=v*A[i]/A[b];bed[b]+=g;sed[b]+=g;moved+=v*A[i];
      if(!in[b]){in[b]=1;nx.push_back(b);} if(!in[i]){in[i]=1;nx.push_back(i);}
      for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(sed[j]>.02&&bed[j]>bed[i]&&!in[j]){in[j]=1;nx.push_back(j);}}
    } act.swap(nx);
  }
  return moved;
}
// ---- finite-slope Culmann rock failure (Densmore 1998, Campforts 2020). coh in Pa. Release follows the plane; debris is routed down multiple receivers.
X int slides(I N,const I*p,const I*nb,const D*xy,const D*L,const D*A,const D*coh,const D*tph,D fx,D fy,D rhog,D dt,D trec,D Sdep,uint64_t seed,D sea,const D*ice,D*onice,const D*up,
     D*bed,D*sed,D*slid,D*scar,D*book,D maxv,D Aref,D fnear,D cnear,D hdeep){
  // Rock near the surface is cracked and weathered, so strength grows with the height of slope that is tested: friction and cohesion rise from a near-surface share (fnear, cnear) to the full
  // rock-mass value over hdeep metres. Landslides in the Longmen Shan give 70 to 107 kPa with 30 degrees (Gallen and others 2015), and six other events 10 to 35 kPa (Jeandet and others 2019).
  auto grow=[&](D h){return 1-exp(-h/hdeep);};
  std::mt19937_64 rng(seed); std::uniform_real_distribution<D> U(0,1); int ev=0; D tot=0,big=0,rockv=0;
  // a glacier against the foot of a slope props it by its own weight, ice density over rock density; a thin cap does nothing
  vector<D> e(N);for(I i=0;i<N;i++)e[i]=bed[i]+.34*ice[i];
  vector<uint8_t> hot(N,0); vector<I> cand;
#pragma omp parallel for schedule(static,4096)
  for(I i=0;i<N;i++){ if(bed[i]<sea-40)continue; D g=0;for(I k=p[i];k<p[i+1];k++)g=max(g,(e[nb[k]]-e[i])/L[k]); if(g>tph[i]*.72*fnear)hot[i]=1;}
  for(I i=0;i<N;i++)if(hot[i])cand.push_back(i);
  std::shuffle(cand.begin(),cand.end(),rng);
  vector<I> stamp(N,-1),mark(N,-1); vector<I> zs(N,-1); vector<D> ztry(N,0); vector<I> body; vector<D> flux(N,0); 
  // Screening looks at every steep face at once on the surface as the step begins; each face has its own random number. Only the few that fail are then released in turn.
  auto rnd=[&](I i){uint64_t z=seed*0x9E3779B97F4A7C15ull+(uint64_t)i*0xBF58476D1CE4E5B9ull;z^=z>>30;z*=0xBF58476D1CE4E5B9ull;z^=z>>27;z*=0x94D049BB133111EBull;z^=z>>31;return (z>>11)*0x1p-53;};
  auto fails=[&](I i,D&be,D&phi,D&sc)->bool{
    // toe geometry over a finite window: steepest chord to the crest within reach
    D g=0;I u=-1;for(I k=p[i];k<p[i+1];k++){D s=(e[nb[k]]-e[i])/L[k];if(s>g){g=s;u=nb[k];}}
    if(u<0)return false;
    // kinematic control: faces that dip with the foliation release early, faces cut across or against it stand steeper
    D tanphi;{D dx=xy[2*i]-xy[2*u],dy=xy[2*i+1]-xy[2*u+1],l=hypot(dx,dy);D a=(dx*fx+dy*fy)/l;tanphi=tph[i]*(1-.20*max(0.,a)+.24*max(0.,-a));} phi=atan(tanphi);sc=1;
    if(g<=tanphi*fnear)return false;
    // climb steepest ascent while the chord stays steep
    I c=u;D H=0;be=0; I best=u; D ux=0,uy=0;
    // uphill direction of the face; a path along links wanders a little off it, which understates the angle, more so on a coarse grid
    {D sxx=0,sxy=0,syy=0,sx=0,sy=0;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(e[j]<e[i]-1e-9)continue;D X_=xy[2*j]-xy[2*i],Y_=xy[2*j+1]-xy[2*i+1],w=1/(L[k]*L[k]),h=e[j]-e[i];sxx+=w*X_*X_;sxy+=w*X_*Y_;syy+=w*Y_*Y_;sx+=w*X_*h;sy+=w*Y_*h;}
     D dt_=sxx*syy-sxy*sxy;if(dt_>.02*sxx*syy){ux=(syy*sx-sxy*sy)/dt_;uy=(sxx*sy-sxy*sx)/dt_;}else{ux=xy[2*u]-xy[2*i];uy=xy[2*u+1]-xy[2*i+1];}D l=hypot(ux,uy)+1e-12;ux/=l;uy/=l;}
    for(int t=0;t<400;t++){D dx=xy[2*c]-xy[2*i],dy=xy[2*c+1]-xy[2*i+1];D r=hypot(dx,dy);r=max(.9*r,min(r,dx*ux+dy*uy));D s=(e[c]-e[i])/max(r,1.);D wd=grow(e[c]-e[i]),tp=tanphi*(fnear+(1-fnear)*wd);if(s>tp){
      // factor for this chord
      D bt=atan(s),ph=atan(tp);D Hc=4*coh[i]*(cnear+(1-cnear)*wd)/rhog*sin(bt)*cos(ph)/max(1e-9,1-cos(bt-ph));D x=(e[c]-e[i])/Hc;if(x>H){H=x;be=bt;best=c;sc=tp/tanphi;}}else if(s<tanphi*fnear||e[c]-e[i]>4*hdeep)break;
      I n=-1;D gg=0;for(I k=p[c];k<p[c+1];k++){D q=(e[nb[k]]-e[c])/L[k];if(q>gg){gg=q;n=nb[k];}}if(n<0)break;c=n;}
    // Chance per unit of ground and time, rising sharply toward the limit; certain only at the Culmann height. Until generation 11 every node drew the same chance whatever its size, so
    // a 20 m grid set off about thirty times as many slides as a 120 m one and pressed every slope to one angle.
    if(H<=0)return false; D hz=H>=1?1.:H*H*H*min(1.,A[i]/Aref); if(rnd(i)>=1-exp(-dt/trec*hz))return false;
    return true;};
  vector<uint8_t> yes(cand.size(),0);
#pragma omp parallel for schedule(dynamic,2048)
  for(size_t c=0;c<cand.size();c++){D be,phi,sc;yes[c]=fails(cand[c],be,phi,sc);}
  for(size_t c=0;c<cand.size();c++){if(!yes[c])continue;I i=cand[c];D be,phi,sc;if(!fails(i,be,phi,sc))continue; // an earlier slide may have eased it
    // The surface of rupture climbs from the toe at the Culmann angle of the rock it is passing through, by the easiest path. It is low through crushed and
    // jointed rock and steep through sound rock, so scars inherit the structure. (Until generation 10 it was one smooth cone at the toe's own angle.)
    body.clear(); D V=0; typedef std::pair<D,I> Z;std::priority_queue<Z,vector<Z>,std::greater<Z>> zq; zq.push({e[i],i});ztry[i]=e[i];zs[i]=i;stamp[i]=-1;
    while(!zq.empty()&&V<maxv){auto[zc,c]=zq.top();zq.pop();if(stamp[c]==i)continue;stamp[c]=i;body.push_back(c);if(c!=i)V+=(e[c]-zc)*A[c];
      for(I k=p[c];k<p[c+1];k++){I j=nb[k];if(stamp[j]==i)continue;D ddx=xy[2*j]-xy[2*c],ddy=xy[2*j+1]-xy[2*c+1];D al=(ddx*-fx+ddy*-fy)/L[k];
        D pj=atan(sc*tph[j]*(1-.20*max(0.,al)+.24*max(0.,-al)));D z=zc+tan(.5*(be+pj))*L[k]*.93; // .93: links zigzag, true distance is shorter
        if(e[j]>z+.01&&(zs[j]!=i||z<ztry[j])){zs[j]=i;ztry[j]=z;zq.push({z,j});}}}
    if(V<=0)continue; D Vs=0;
    for(I j:body){if(j==i)continue;D z=ztry[j];D d=e[j]-z;if(d<=0)continue;Vs+=d*A[j];rockv+=max(0.,d-sed[j])*A[j];sed[j]=max(0.,sed[j]-d);bed[j]-=d;e[j]=z;slid[j]+=d;scar[j]=0;}
    ev++;tot+=Vs;big=max(big,Vs);
    // runout, ordered by height; deposit where the ground is gentler than Sdep
    typedef std::pair<D,I> P;std::priority_queue<P> pq; flux[i]+=Vs;mark[i]=i;pq.push({bed[i],i}); int guard=0;
    while(!pq.empty()){I c=pq.top().second;pq.pop();mark[c]=-1;D f=flux[c];flux[c]=0;if(f<=0)continue; if(ice[c]>5){onice[c]+=f;continue;} // lands on the glacier and rides it to the snout
      if(++guard>200000){bed[c]+=f/A[c];e[c]+=f/A[c];sed[c]+=f/A[c];continue;}
      D sm=0,sum=0;D low=1e30;for(I k=p[c];k<p[c+1];k++){I j=nb[k];D s=(bed[c]-bed[j])/L[k];if(s>0){sm=max(sm,s);sum+=s*s;}low=min(low,bed[j]);}
      if(sm<=0){ // pit: fill to the lowest rim plus a repose cone, then spill
        D v=min(f,(low-bed[c]+.15*sqrt(A[c]))*A[c]);v=max(v,min(f,.05*A[c]));bed[c]+=v/A[c];e[c]+=v/A[c];sed[c]+=v/A[c];f-=v;if(f>1e-6){flux[c]=f;mark[c]=i;pq.push({bed[c],c});}continue;}
      D Sd=.18+(Sdep-.18)/(1.+std::pow(up[c]/2.5e4,2.)); // debris that reaches a gully runs on as a debris flow to about 10 degrees (Benda and Cundy 1990)
      D fr=sm<Sd?(1-(sm/Sd)*(sm/Sd)):0.; D v=min(f*fr*.6,A[c]*max(0.,(Sd-sm))*sqrt(A[c])); if(f-v<.02*A[c])v=f;
      bed[c]+=v/A[c];e[c]+=v/A[c];sed[c]+=v/A[c];f-=v; if(f<=0)continue;
      sum=0;for(I k=p[c];k<p[c+1];k++){I j=nb[k];D s=(bed[c]-bed[j])/L[k];if(s>0)sum+=s*s;}
      if(sum<=0){flux[c]+=f;pq.push({bed[c],c});continue;}
      for(I k=p[c];k<p[c+1];k++){I j=nb[k];D s=(bed[c]-bed[j])/L[k];if(s>0){flux[j]+=f*s*s/sum;if(mark[j]!=i){mark[j]=i;pq.push({bed[j],j});}}}
    }
  }
  book[0]=ev;book[1]=tot;book[2]=big;book[3]=rockv;return ev;
}
// ---- marine: river mouths build clinoforms by least travel distance; sand then spreads by wave-stirred, depth-decaying transport
X void mouths(I N,const I*p,const I*nb,const D*L,const D*A,const uint8_t*ocean,const D*load,D coarse,D top,D fore,D sea,D*bed,D*sed,D*fines,D*lost,D minv){
  typedef std::pair<D,I> P; vector<I> src;for(I i=0;i<N;i++){fines[i]=0;if(load[i]>0){src.push_back(i);}}
  std::sort(src.begin(),src.end(),[&](I a,I b){return load[a]>load[b]||(load[a]==load[b]&&a<b);});
  vector<D> dist(N,1e30); vector<I> tch; *lost=0;
  for(I s:src){ fines[s]+=load[s]*(1-coarse); D V=load[s]*coarse; if(V<=0)continue;
    // Raise a cone front of slope fore whose apex can exceed the topset; fill below min(topset, front)
    std::priority_queue<P,vector<P>,std::greater<P>> pq; tch.clear(); vector<std::pair<D,I>> cells; // key = level at which the front reaches the bed
    dist[s]=0;pq.push({0,s});tch.push_back(s); D area=0; 
    auto vol=[&](D hh){D v=0;for(auto&c:cells){I j=c.second;D z=min(sea+.5-top*dist[j],hh-fore*dist[j]);if(z>bed[j])v+=(z-bed[j])*A[j];}return v;};
    D cap=0; D R=0; 
    while(!pq.empty()){auto t=pq.top();pq.pop();I i=t.second;if(t.first>dist[i])continue;cells.push_back({t.first,i});R=t.first;
      D z=sea+.5-top*dist[i];if(z>bed[i])cap+=(z-bed[i])*A[i];
      if(cap>V*3+1&&R>min(400.,5*sqrt(A[s]))&&cells.size()>40)break; if(R>9000)break;
      for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!ocean[j])continue;D d=dist[i]+L[k];if(d<dist[j]){if(dist[j]>1e29)tch.push_back(j);dist[j]=d;pq.push({d,j});}}}
    D lo=sea-1200,hi=sea+fore*(R+1)+50; if(vol(hi)<V){D v=vol(hi);*lost+=V-v;V=v;lo=hi;}
    for(int t=0;t<48&&hi-lo>1e-4;t++){D m=.5*(lo+hi);(vol(m)<V?lo:hi)=m;}
    D put=0;for(auto&c:cells){I j=c.second;D z=min(sea+.5-top*dist[j],hi-fore*dist[j]);if(z>bed[j]){put+=(z-bed[j])*A[j];}}
    D sc=put>0?V/put:0; if(put<=0)*lost+=V;
    for(auto&c:cells){I j=c.second;D z=min(sea+.5-top*dist[j],hi-fore*dist[j]);if(z>bed[j]){D v=(z-bed[j])*sc;bed[j]+=v;sed[j]+=v;}}
    for(I j:tch)dist[j]=1e30;
  }
}
// Wave and current spreading of loose bed. Mobility is taken from the higher side of each face at the start of the step, which makes the
// implicit system symmetric positive definite; it is solved to tolerance by conjugate gradients and committed as supply-limited fluxes.
X int spread(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const D*mob,const D*pot,D dt,int it,D*bed,D*sed){
  vector<I> id(N,-1),on;for(I i=0;i<N;i++)if(mob[i]>.03&&mob[i]*dt>.05*A[i]&&sed[i]>1e-4){ // elsewhere waves could not move sand a quarter of a node spacing in this step
    if(id[i]<0){id[i]=on.size();on.push_back(i);}for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(id[j]<0){id[j]=on.size();on.push_back(j);}}}
  I n=on.size();if(!n)return 0;vector<I> q(n+1,0),J;vector<D> C;vector<D> dg(n);
  for(I a=0;a<n;a++){I i=on[a];D s=0;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(id[j]<0)continue;I d=(bed[i]+pot[i])>(bed[j]+pot[j])?i:j;D m=mob[d];if(m<=0||sed[d]<=1e-4)continue;D c=m*min(1.,sed[d]/.5)*fw[k]/L[k]*dt;J.push_back(id[j]);C.push_back(c);s+=c;}q[a+1]=J.size();dg[a]=A[i]+s;}
  // unknown y = level + potential; A(y-pot) + sum c(yi-yj) = A bed
  vector<D> y(n),r(n),z(n),w(n),t(n);for(I a=0;a<n;a++)y[a]=bed[on[a]]+pot[on[a]];
  auto mul=[&](const vector<D>&x,vector<D>&o){
#pragma omp parallel for
    for(I a=0;a<n;a++){D v=dg[a]*x[a];for(I k=q[a];k<q[a+1];k++)v-=C[k]*x[J[k]];o[a]=v;}};
  const D tolb=min(.015,max(.004,.004*dt/200));mul(y,t);D rz=0,b0=0;for(I a=0;a<n;a++){r[a]=A[on[a]]*(bed[on[a]]+pot[on[a]])-t[a];z[a]=r[a]/dg[a];w[a]=z[a];rz+=r[a]*z[a];}b0=rz;int k_=0;
  for(;k_<it&&rz>0;k_++){D worst=0;for(I a=0;a<n;a++)worst=max(worst,fabs(r[a])/A[on[a]]);if(worst<tolb)break; // residual expressed directly as bed error, m
   mul(w,t);D wt=0;for(I a=0;a<n;a++)wt+=w[a]*t[a];D al=rz/wt,r2=0;for(I a=0;a<n;a++){y[a]+=al*w[a];r[a]-=al*t[a];z[a]=r[a]/dg[a];r2+=r[a]*z[a];}D be=r2/rz;rz=r2;for(I a=0;a<n;a++)w[a]=z[a]+be*w[a];}
  vector<D> o(n,0),dv(n,0);for(I a=0;a<n;a++)for(I k=q[a];k<q[a+1];k++){D g=y[a]-y[J[k]];if(g>0)o[a]+=C[k]*g;}
  // high to low: sand that has arrived is available to move on, so through-flow is never mistaken for storage
  vector<I> od(n);for(I a=0;a<n;a++)od[a]=a;std::sort(od.begin(),od.end(),[&](I u,I v){return y[u]>y[v]||(y[u]==y[v]&&u<v);});
  for(I a:od){if(o[a]<=0)continue;D have=max(0.,sed[on[a]]*A[on[a]]+dv[a])*.999,f=o[a]>have?have/o[a]:1;for(I k=q[a];k<q[a+1];k++){D g=y[a]-y[J[k]];if(g>0){D v=C[k]*g*f;dv[a]-=v;dv[J[k]]+=v;}}}
  for(I a=0;a<n;a++){I i=on[a];bed[i]+=dv[a]/A[i];sed[i]=max(0.,sed[i]+dv[a]/A[i]);}
  return k_;
}
// ---- cliffed coast. expo 0..1 wave power, notch carries sub-spacing retreat.
X D coast(I N,const I*p,const I*nb,const D*L,const D*A,uint8_t*ocean,D*expo,const D*rate,D sea,D dt,D*notch,D*bed,D*sed,D*load,D*wear){
  D tot=0;vector<std::pair<I,I>> go;
  for(I i=0;i<N;i++){ if(ocean[i]||bed[i]<sea-1.){continue;} I o=-1;D bl=0;D ex=0;int no=0;for(I k=p[i];k<p[i+1];k++)if(ocean[nb[k]]){no++;D fdep=sea-bed[nb[k]];D e=expo[nb[k]]*min(1.,max(.05,fdep/2.5));if(e>=ex){ex=e;o=nb[k];bl=L[k];}}
    if(o<0){continue;}
    D cover=min(1.,sed[i]/max(1.,bed[i]-sea+1)); D r=rate[i]*(1-cover)+.25*cover; D ht=max(1.,bed[i]-sea);
    notch[i]+=ex*r*dt*min(1.,25./ht+.25)*min(3.,max(.6,no*.5))/bl; if(notch[i]>=1){go.push_back({i,o});}}
  for(auto&g:go){I i=g.first;D z=sea-.6;D d=bed[i]-z;if(d<=0)continue;D v=d*A[i];tot+=v;wear[i]+=d;sed[i]=max(0.,sed[i]-d);bed[i]=z;load[g.second]+=v;
    // the new shore is open to waves from now on and inherits retreat left over, so spacing and step length do not cap the rate
    ocean[i]=1;expo[i]=expo[g.second];D ex=min(notch[i]-1,1.);notch[i]=0;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!ocean[j])notch[j]=max(notch[j],ex);}}
  // shore platform down-wear within wave reach
  for(I i=0;i<N;i++)if(ocean[i]&&sed[i]<.2){D d=sea-bed[i];if(d<12){D e=expo[i]*rate[i]*.06*dt*exp(-d/3.5);e=min(e,max(0.,8-d));if(e>0){bed[i]-=e;wear[i]+=e;tot+=e*A[i];load[i]+=e*A[i];}}}
  return tot;
}
// ---- ice. Shallow-ice flow with sliding on a raster; obstacle solved by projected SOR each implicit step.
// Meltwater carries debris out of a hollow only while the bed rises down-glacier less than about 1.6 times as steeply as the ice surface falls. Beyond that it freezes on to the bed
// and the channels close, so digging stops (Alley and others 2003; Rothlisberger and Lang 1987). From the snout upward.
// Water leaves a node towards whichever lower neighbour lets it go deepest, so neighbouring flow lines share one limit.
X D evac(I N,const I*p,const I*nb,const uint8_t*ocean,const D*bed,const D*H,D ratio,D*gl){
  D cut=0;vector<D> b(bed,bed+N),z(N);vector<I> o;for(I i=0;i<N;i++){z[i]=bed[i]+H[i];if(gl[i]>0&&!ocean[i])o.push_back(i);}
  std::sort(o.begin(),o.end(),[&](I a,I c){return z[a]<z[c]||(z[a]==z[c]&&a<c);});
  for(I i:o){D lim=1e30;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(z[j]<z[i])lim=min(lim,b[j]-ratio*(z[i]-z[j]));}
    D g=lim>1e29?0.:min(gl[i],max(0.,bed[i]-lim));cut+=gl[i]-g;gl[i]=g;b[i]=bed[i]-g;}
  return cut;}
X void shed(I n,D dx,const D*z,const D*snow,D*out){
  // Snow does not rest on steep ground. All of it stays below 30 degrees, none above 55, and what slides is shared among lower neighbours by steepness,
  // from the highest cell down, so it ends on the glacier or in the gully below. Total snow is unchanged.
  I NN=n*n;vector<I> o(NN);std::iota(o.begin(),o.end(),0);std::sort(o.begin(),o.end(),[&](I a,I b){return z[a]>z[b]||(z[a]==z[b]&&a<b);});
  for(I k=0;k<NN;k++)out[k]=snow[k];
  for(I k:o){I i=k/n,j=k%n;if(i<1||j<1||i>n-2||j>n-2||out[k]<=0)continue;D s[8],w=0,top=0;I r[8];int m=0;
    for(int a=-1;a<2;a++)for(int b=-1;b<2;b++){if(!a&&!b)continue;I q=k+a*n+b;D g=(z[k]-z[q])/(dx*(a&&b?1.41421356:1.));if(g>0){s[m]=g;r[m++]=q;w+=g;top=max(top,g);}}
    if(!m)continue;D keep=min(1.,max(0.,(55-atan(top)*57.29578)/25.));if(keep>=1)continue;D go=out[k]*(1-keep);out[k]-=go;for(int c=0;c<m;c++)out[r[c]]+=go*s[c]/w;}
}
#ifndef TOL1
#define TOL1 1e-3
#define TOL2 2e-5
#endif
#ifndef KTH
#define KTH 2000
#endif
X int glacier(I n,D dx,const D*b,const D*M0,const D*dM,const D*cap,D years,D dt,D sea,D Gd,D Gs,D kc,D*H,D*us,D*book,int maxit){
  // Flux on each face F(k->r) = p Hk - q Hr with p,q >= 0. Bed slope is upwinded, thickness gradient is diffusive.
  // The matrix is an M-matrix: thickness stays non-negative and mass closes without an obstacle projection.
  // Work follows the ice: unknowns are the cells that hold ice or gain it, plus a three-cell margin, renewed every step.
  I NN=n*n;vector<D> Ex(NN,0),Ey(NN,0),px(NN,0),qx(NN,0),py(NN,0),qy(NN,0),h(NN);vector<uint8_t> mk(NN),m2(NN);vector<I> at(NN,-1),cell,W_,S_,E_,N_;
  vector<D> old,ad,ae,aw,an,as_,id,rh,rr,r0,pp,vv,yy,zz,tt,x,sr,sk;D melt=0,cal=0,src=0,res=0,left=years,dtm=dt,bad=0;int rej=0,nst=0;D its=0;dt=min(dt,10.);
  #define ID(i,j) ((i)*n+(j))
  auto rel=[](D o,D v){return (o>0&&v>0)?cbrt(o*o*v):v;}; // cancels the factor -2 mode of a lagged cubic flow law
  D worst=0;for(I k=0;k<NN;k++)h[k]=H[k];
  // Calving: ice near flotation breaks away at 70 + 8.33 x water depth, m a year (Pelto and Warren 1991, 22 tidewater glaciers), so a front stands,
  // advances or retreats by its balance of supply and loss. Before generation 10 all such ice vanished each step and no glacier could enter the sea.
  auto calve=[&](I k){D dp=sea-b[k];if(dp<=0)return 0.;D g=min(1.,max(0.,(1.35-h[k]/dp)/.25));return g*(70+8.33*dp)/dx;};
  vector<D> cv_;
  auto face=[&](I k,I r,D g,D&E,D&p,D&q){
    D sk=b[k]+h[k],sr=b[r]+h[r];if(h[k]<=0&&h[r]<=0){E=p=q=0;return;}
    bool f=sk>=sr;I u=f?k:r,o=f?r:k;D he=min(h[u],max(0.,(f?sk:sr)-max(b[k],b[r])));if(he<=0){E=p=q=0;return;}
    D sl=sqrt(g)+1e-12,sn=min(sl/sqrt(1+g),.5);D v=(Gd*he*he*he*he+Gs*he*he)*sn*sn*sn;v=min(v,2500.);  // m/yr
    D d_=v*he/max(sl,1e-6);d_=min(d_,5e6);E=rel(E,d_);D hu=max(h[u],.05);
    D pu,qu;if(b[u]>=b[o]){pu=E*(1+(b[u]-b[o])/hu);qu=E;}else{pu=E*max(0.,hu-(b[o]-b[u]))/hu;qu=E;}
    pu=min(pu,2500.*dx+qu);
    if(f){p=pu;q=qu;}else{p=qu;q=pu;}};
  auto grow=[&](){ // active list, row by row
    std::fill(mk.begin(),mk.end(),0);bool any=false;for(I i=1;i<n-1;i++)for(I j=1;j<n-1;j++){I k=ID(i,j);if(H[k]>0||M0[k]>0){mk[k]=1;any=true;}}if(!any)return false;
    for(int t=0;t<3;t++){m2=mk;for(I i=1;i<n-1;i++)for(I j=1;j<n-1;j++){I k=ID(i,j);if(!m2[k]&&(m2[k-1]|m2[k+1]|m2[k-n]|m2[k+n]))mk[k]=1;}}
    for(I k:cell){at[k]=-1;} vector<I> pre;pre.swap(cell);for(I k=0;k<NN;k++)if(mk[k]){at[k]=cell.size();cell.push_back(k);}
    for(I k:pre)if(at[k]<0){Ex[k]=Ey[k]=px[k]=qx[k]=py[k]=qy[k]=0;h[k]=H[k];}
    size_t m=cell.size();for(auto*v:{&W_,&S_,&E_,&N_})v->resize(m);for(size_t c=0;c<m;c++){I k=cell[c];W_[c]=at[k-1];S_[c]=at[k-n];E_[c]=at[k+1];N_[c]=at[k+n];}
    for(auto*v:{&old,&ad,&ae,&aw,&an,&as_,&id,&rh,&rr,&r0,&pp,&vv,&yy,&zz,&tt,&x,&sr,&sk,&cv_})v->resize(m);return true;};
  bool fresh=false;
  for(int t=0;left>1e-9;t++){ dt=min(dt,left);
    if(!fresh){if(!grow()){left=0;break;}fresh=true;}
    const I m=cell.size();
#pragma omp parallel for
    for(I c=0;c<m;c++){old[c]=H[cell[c]];h[cell[c]]=old[c];x[c]=old[c];}
    int it=0;
    for(int pic=0;pic<2;pic++){
#pragma omp parallel for
      for(I a=0;a<m;a++){I k=cell[a];auto s=[&](I q){return b[q]+h[q];};
        {I r=k+1;if(E_[a]<0)Ex[k]=px[k]=qx[k]=0;else{D sx=(s(r)-s(k))/dx,sy=(s(k+n)-s(k-n)+s(r+n)-s(r-n))/(4*dx);face(k,r,sx*sx+sy*sy,Ex[k],px[k],qx[k]);}}
        {I r=k+n;if(N_[a]<0)Ey[k]=py[k]=qy[k]=0;else{D sy=(s(r)-s(k))/dx,sx=(s(k+1)-s(k-1)+s(r+1)-s(r-1))/(4*dx);face(k,r,sx*sx+sy*sy,Ey[k],py[k],qy[k]);}}}
      // A h = rhs: diag 1 + c*outflow + melt sink, off-diagonals -c*inflow coefficients. Column sums conserve ice.
      D c=dt/(dx*dx);
#pragma omp parallel for
      for(I a=0;a<m;a++){I k=cell[a];D mb=min(cap[k],M0[k]+dM[k]*h[k]);sr[a]=mb>0?dt*mb:0.;sk[a]=mb<0?-dt*mb/max(h[k],.5):0.;cv_[a]=dt*calve(k);
        D pw=W_[a]>=0?px[k-1]:0,qw=W_[a]>=0?qx[k-1]:0,ps=S_[a]>=0?py[k-n]:0,qs=S_[a]>=0?qy[k-n]:0;
        ad[a]=1+c*(px[k]+qw+py[k]+qs)+sk[a]+cv_[a];rh[a]=old[a]+sr[a];ae[a]=-c*qx[k];aw[a]=-c*pw;an[a]=-c*qy[k];as_[a]=-c*ps;}
      // incomplete factorisation in two halves, always two, so the answer does not depend on how many cores there are
      const I mid=m/2;
#pragma omp parallel for schedule(static,1)
      for(int q=0;q<2;q++){I lo=q?mid:0,hi=q?m:mid;for(I a=lo;a<hi;a++){D v=ad[a];if(W_[a]>=lo)v-=aw[a]*ae[W_[a]]*id[W_[a]];if(S_[a]>=lo)v-=as_[a]*an[S_[a]]*id[S_[a]];id[a]=1/v;}}
      auto mul=[&](const vector<D>&u,vector<D>&y){
#pragma omp parallel for
        for(I a=0;a<m;a++){D v=ad[a]*u[a];if(E_[a]>=0)v+=ae[a]*u[E_[a]];if(W_[a]>=0)v+=aw[a]*u[W_[a]];if(N_[a]>=0)v+=an[a]*u[N_[a]];if(S_[a]>=0)v+=as_[a]*u[S_[a]];y[a]=v;}};
      auto pre=[&](const vector<D>&u,vector<D>&y){
#pragma omp parallel for schedule(static,1)
        for(int q=0;q<2;q++){I lo=q?mid:0,hi=q?m:mid;
          for(I a=lo;a<hi;a++){D v=u[a];if(W_[a]>=lo)v-=aw[a]*y[W_[a]];if(S_[a]>=lo)v-=as_[a]*y[S_[a]];y[a]=v*id[a];}
          for(I a=hi-1;a>=lo;a--){D v=0;I e=E_[a],o=N_[a];if(e>=0&&e<hi)v+=ae[a]*y[e];if(o>=0&&o<hi)v+=an[a]*y[o];y[a]-=id[a]*v;}}};
      auto dot=[&](const vector<D>&u,const vector<D>&y){D q=0;
#pragma omp parallel for reduction(+:q)
        for(I a=0;a<m;a++)q+=u[a]*y[a];return q;};
      mul(x,rr);D nb=0;
#pragma omp parallel for
      for(I a=0;a<m;a++){rr[a]=rh[a]-rr[a];r0[a]=rr[a];pp[a]=vv[a]=0;}
      nb=sqrt(dot(rh,rh))+1e-30;D ro=1,al=1,om=1;const D tol=pic?TOL2:TOL1;
      for(it=0;it<maxit;it++){D rn=sqrt(dot(rr,rr));if(rn<=tol*nb)break;D r1=dot(r0,rr);if(fabs(r1)<1e-300)break;D be=(r1/ro)*(al/om);ro=r1;
#pragma omp parallel for
        for(I a=0;a<m;a++)pp[a]=rr[a]+be*(pp[a]-om*vv[a]);
        pre(pp,yy);mul(yy,vv);al=ro/dot(r0,vv);
#pragma omp parallel for
        for(I a=0;a<m;a++)rr[a]-=al*vv[a];
        pre(rr,zz);mul(zz,tt);D t2=dot(tt,tt);om=t2>0?dot(tt,rr)/t2:0;
#pragma omp parallel for
        for(I a=0;a<m;a++){x[a]+=al*yy[a]+om*zz[a];rr[a]-=om*tt[a];}
        if(om==0)break;}
      its+=it;
#pragma omp parallel for
      for(I a=0;a<m;a++){if(x[a]<0)x[a]=0;h[cell[a]]=pic?x[a]:.5*(x[a]+old[a]);} // the second pass takes its flow coefficients at mid-step, which stops single cells flipping between two states
    }
    // step control: thickness may change by at most 30 m in one accepted step, judged on all but one cell in KTH and never by more than 120 m anywhere
    {D ch=0,top=0;for(I a=0;a<m;a++){r0[a]=fabs(x[a]-old[a]);top=max(top,r0[a]);}{I q=min((I)(m-1),(I)(m/KTH));std::nth_element(r0.begin(),r0.begin()+q,r0.begin()+m,std::greater<D>());ch=max(r0[q],top/4);}if(ch>30&&dt>.3){dt=max(.25,dt*max(.2,20./ch));rej++;continue;}
     left-=dt;nst++;D dn=ch>1e-9?min(2.,20./ch):2.;dt=min(dtm,max(.25,dt*dn));
     D r=0;for(I a=0;a<m;a++){r+=old[a]+sr[a]-(sk[a]+cv_[a])*x[a]-x[a];melt+=sk[a]*x[a];cal+=cv_[a]*x[a];src+=sr[a];}bad+=fabs(r);}
    for(I a=0;a<m;a++)H[cell[a]]=x[a];
    fresh=false;
  }
  {D V=0;for(I k=0;k<NN;k++)V+=H[k];res=bad/max(V+melt+cal,1e-9);}book[5]=res; // share of ice not accounted for: solver residual, clamps and edges, measured not inferred
  book[7]=nst+rej*1e-4;book[6]=src*dx*dx/years;worst=its/max(1,2*(nst+rej));
  // Basal speed from the conserved ice flux, u = q/H, times the sliding share of motion. A speed taken from the local surface slope is spuriously
  // largest at the snout, where flux must vanish; it planed exit ramps and prevented overdeepening.
  for(I i=1;i<n-1;i++)for(I j=1;j<n-1;j++){I k=ID(i,j);if(H[k]<=2){us[k]=0;continue;}auto S=[&](I a){return b[a]+H[a];};
    D fe=Ex[k]*(S(k)-S(k+1))/dx,fw_=Ex[k-1]*(S(k-1)-S(k))/dx,fn=Ey[k]*(S(k)-S(k+n))/dx,fs=Ey[k-n]*(S(k-n)-S(k))/dx;D qx_=.5*(fe+fw_),qy_=.5*(fn+fs),q=hypot(qx_,qy_);
    D h2=H[k]*H[k],sh=Gs/(Gs+Gd*h2);D v=q/max(H[k],25.)*sh;
    D l=q+1e-12,ax=-qy_/l,ay=qx_/l;D bxx=(b[k+1]-2*b[k]+b[k-1])/(dx*dx),byy=(b[k+n]-2*b[k]+b[k-n])/(dx*dx),bxy=(b[k+n+1]-b[k+n-1]-b[k-n+1]+b[k-n-1])/(4*dx*dx);D cv=ax*ax*bxx+2*ax*ay*bxy+ay*ay*byy;
    us[k]=min(v,600.)/(1+kc*max(0.,cv));}
  book[0]=cal*dx*dx;book[1]=worst;D v=0,mx=0;I cells=0;for(I k=0;k<NN;k++){v+=H[k];mx=max(mx,H[k]);cells+=H[k]>1;}book[2]=v*dx*dx;book[3]=mx;book[4]=cells*dx*dx;return 0;
}
// ---- raster helpers
X void sample(I N,const D*xy,I m,D dx,const D*G,D*out){ // bilinear value of a cell-centred raster at the nodes, edges held
#pragma omp parallel for schedule(static,8192)
  for(I i=0;i<N;i++){D x=min(m-1.,max(0.,xy[2*i]/dx-.5)),y=min(m-1.,max(0.,xy[2*i+1]/dx-.5));I a=min(m-2,(I)x),b=min(m-2,(I)y);D u=x-a,v=y-b;const D*g=G+(size_t)b*m+a;out[i]=(1-v)*((1-u)*g[0]+u*g[1])+v*((1-u)*g[m]+u*g[m+1]);}
}
X void raster(I T,const I*tri,const D*xy,I m,D x0,D y0,D dx,I*tid,float*wa,float*wb){ // pixel centres -> triangle and barycentrics
  for(I k=0;k<m*m;k++)tid[k]=-1;
  for(I t=0;t<T;t++){const D*a=xy+2*tri[3*t],*b=xy+2*tri[3*t+1],*c=xy+2*tri[3*t+2];
    I i0=max(0,(I)ceil((min(a[1],min(b[1],c[1]))-y0)/dx-.5)),i1=min(m-1,(I)floor((max(a[1],max(b[1],c[1]))-y0)/dx-.5));
    I j0=max(0,(I)ceil((min(a[0],min(b[0],c[0]))-x0)/dx-.5)),j1=min(m-1,(I)floor((max(a[0],max(b[0],c[0]))-x0)/dx-.5));
    D den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);if(den==0)continue;
    for(I i=i0;i<=i1;i++)for(I j=j0;j<=j1;j++){D x=x0+(j+.5)*dx,y=y0+(i+.5)*dx;D u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den,v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;
      if(u>=-1e-9&&v>=-1e-9&&u+v<=1+1e-9){tid[i*m+j]=t;wa[i*m+j]=u;wb[i*m+j]=v;}}}
}
// Wave power reaching each wet cell: open water in 32 directions, less what breaks on the shallows it had to cross. A breaker is about 0.6 of the depth high, so ground h deep
// passes (0.6 h / 5 m)^2 of the energy of 5 m storm waves. Wide platforms and sand flats therefore shelter the shore behind them (Sunamura 1992; Trenhaile 2000).
X void fetch(I n,D dx,const uint8_t*wet,I dirs,const D*wt,const D*ang,D ref,const D*depth,D*expo,D*txx,D*txy,D*tyy){ // wet: 0 land, 1 water to solve, 2 water crossed but not solved
#pragma omp parallel for schedule(dynamic,8)
  for(I i=0;i<n;i++)for(I j=0;j<n;j++){D e=0,a1=0,a2=0,a3=0;if(wet[i*n+j]==1)for(I d=0;d<dirs;d++){D x=j+.5,y=i+.5,cx=cos(ang[d]),sy=sin(ang[d]);D r=0,pass=1;while(true){x+=cx;y+=sy;r+=dx;I a=(I)floor(y),b=(I)floor(x);if(a<0||b<0||a>=n||b>=n){r=1e9;break;}if(!wet[a*n+b])break;
        if(depth&&r>=2*dx){D q=.6*(depth[a*n+b]+1.5)/5.;pass=min(pass,q*q);} if(r>ref*6||pass<1e-3)break;} // 1.5 m: storm surge and tide
      D w=wt[d]*(1-exp(-r/ref))*pass;e+=w;a1+=w*cx*cx;a2+=w*cx*sy;a3+=w*sy*sy;}I k=i*n+j;expo[k]=e;if(txx){txx[k]=a1;txy[k]=a2;tyy[k]=a3;}}
}
// Sand carried along the shore by waves that arrive at an angle. The rate goes as the sine times the cosine of the angle between the crests and the shore (CERC form; Ashton and Murray 2006),
// summed over 32 directions through a tensor of arriving wave power, so shadows behind headlands and spits are included. Sand moves in hops of a few nodes along the waterline.
// Where the rate falls it stays and the shore builds out, first below water and then to a berm; where the rate rises the beach is worn back. Rock does not take part.
// A node counts as shore ground above +0.4 m and as water below -0.3 m, so a shoal awash does not flicker between the two.
X void drift(I N,const I*p,const I*nb,const D*xy,const D*L,const D*A,D pitch,const uint8_t*ocean,const D*txx,const D*txy,const D*tyy,D Kl,D sea,D berm,D years,D dts,uint64_t seed,D*bed,D*sed,D*book){
  vector<uint8_t> wet(ocean,ocean+N);vector<I> S,nx,pos(N,-1);vector<D> fr(N,0),nrm;vector<D> Q;uint64_t x=seed*0x9E3779B97F4A7C15ULL+1;auto rnd=[&](){x^=x<<13;x^=x>>7;x^=x<<17;return x;};
  const D act=2.5,R=max(120.,2.2*pitch),top=sea+berm;const int H=7;D moved=0;I flips=0;
  vector<I> cand;{vector<uint8_t> near(N,0);for(I i=0;i<N;i++)if(!ocean[i]&&bed[i]>sea-1)near[i]=1;for(int t=0;t<25;t++){vector<I> ad;for(I i=0;i<N;i++)if(!near[i]&&bed[i]<sea)for(I k=p[i];k<p[i+1];k++)if(near[nb[k]]){ad.push_back(i);break;}for(I i:ad)near[i]=1;}for(I i=0;i<N;i++)if(near[i]&&bed[i]<sea+4&&bed[i]>sea-40&&L[p[i]]<3*pitch)cand.push_back(i);}
  auto build=[&](){for(I i:S)pos[i]=-1;S.clear();for(I i:cand)if(wet[i]&&L[p[i]]<3*pitch){bool e=false;for(I k=p[i];k<p[i+1]&&!e;k++)e=!wet[nb[k]];if(e){pos[i]=S.size();S.push_back(i);}}
    nx.assign(S.size(),-1);Q.assign(S.size(),0.);nrm.assign(2*S.size(),0.);
#pragma omp parallel
    {vector<I> st;vector<I> mark(N,-1);
#pragma omp for schedule(dynamic,64)
    for(I a=0;a<(I)S.size();a++){I i=S[a];st.clear();st.push_back(i);mark[i]=a;D gx=0,gy=0,sl=0,sa=0;
      for(size_t h=0;h<st.size()&&st.size()<220;h++){I u=st[h];for(I k=p[u];k<p[u+1];k++){I j=nb[k];D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];if(dx*dx+dy*dy>R*R)continue;if(mark[j]==a)continue;mark[j]=a;st.push_back(j);D s=wet[j]?1:-1;gx+=s*A[j]*dx;gy+=s*A[j]*dy;D ws=A[j]*exp(-(dx*dx+dy*dy)/(8*pitch*pitch));sa+=ws;if(!wet[j])sl+=ws;}}
      fr[i]=sl/max(sa,1.);
      D g=hypot(gx,gy);if(g<=0)continue;gx/=g;gy/=g;nrm[2*a]=gx;nrm[2*a+1]=gy;D tx=-gy,ty=gx;D q=-(gx*(txx[i]*tx+txy[i]*ty)+gy*(txy[i]*tx+tyy[i]*ty)); if(q<0){tx=-tx;ty=-ty;q=-q;} Q[a]=Kl*q;
      D best=-1;for(I j:st){if(j==i||pos[j]<0)continue;D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1],l=hypot(dx,dy);if(l>2.6*pitch)continue;D c=(dx*tx+dy*ty)/l;if(c<.35)continue;D v=c/(.6+l/pitch);if(v>best){best=v;nx[a]=pos[j];}}}
    }};
  // swash carries sand from points into the hollows beside them, so what lands on a jagged stretch goes first to the most land-locked wet node nearby, and is taken first from the most exposed dry one
  auto put=[&](I j,D v){for(int t=0;t<3;t++){I b=-1;D f=fr[j]+.02;for(I k=p[j];k<p[j+1];k++){I c=nb[k];if(wet[c]&&pos[c]>=0&&fr[c]>f){f=fr[c];b=c;}}if(b<0)break;j=b;}
    for(int t=0;t<5&&v>0;t++){D room=(top-bed[j])*A[j];D w=min(v,max(0.,room));bed[j]+=w/A[j];sed[j]+=w/A[j];v-=w;if(bed[j]>=sea+.4&&wet[j]){wet[j]=0;flips++;}if(v<=0)return;I b=-1;D z=-1e9;for(I k=p[j];k<p[j+1];k++){I c=nb[k];if(wet[c]&&bed[c]>z){z=bed[c];b=c;}}if(b<0)break;j=b;}
    if(v>0){bed[j]+=v/A[j];sed[j]+=v/A[j];}};
  // Storms wash over a barrier that is narrower than about 100 to 150 m and carry sand from its face to its back, so it widens or rolls landward (Leatherman 1979; Jimenez and Sanchez-Arcilla 2004).
  // Up to 30 m3 a year per metre of shore at full wave power, going as the power that arrives square to the shore.
  auto wash=[&](D yr){D tot=0;for(I a=0;a<(I)S.size();a++){I i=S[a];if(!wet[i]||nrm[2*a]==0&&nrm[2*a+1]==0)continue;D gx=nrm[2*a],gy=nrm[2*a+1],e=gx*(txx[i]*gx+txy[i]*gy)+gy*(txy[i]*gx+tyy[i]*gy);if(e<.02)continue;
      I u=i,f=-1,b=-1;for(int h=0;h<9;h++){I w=-1;D z=.3;for(I k=p[u];k<p[u+1];k++){I j=nb[k];D c=-((xy[2*j]-xy[2*u])*gx+(xy[2*j+1]-xy[2*u+1])*gy)/L[k];if(c>z){z=c;w=j;}}if(w<0)break;u=w;D t=-((xy[2*u]-xy[2*i])*gx+(xy[2*u+1]-xy[2*i+1])*gy);if(!wet[u]){if(f<0)f=u;if(bed[u]>sea+3.5||bed[u]-sed[u]>sea-.3)break;}else if(f>=0){b=u;break;}if(t>125+pitch)break;}
      if(f<0||b<0||bed[b]>=sea)continue;D v=min(30*e*pitch*yr,.5*max(0.,min(sed[f],bed[f]-(sea-.6)))*A[f]);v=min(v,.8*(sea+.5-bed[b])*A[b]);if(v<=0)continue;bed[f]-=v/A[f];sed[f]-=v/A[f];bed[b]+=v/A[b];sed[b]+=v/A[b];tot+=v;if(bed[f]<sea-.3)wet[f]=1;if(bed[b]>=sea+.4)wet[b]=0;}return tot;};
  D over=0;I n=(I)ceil(years/dts);I nr=max(10,n/60);
  for(I s=0;s<n;s++){ if(s%nr==0){if(s)over+=wash(nr*dts);build();flips=0;}
    for(I a=0;a<(I)S.size();a++){if(nx[a]<0||Q[a]<=0)continue;I i=S[a];if(!wet[i]||fr[i]<.2)continue; // a strip only a node or two wide is awash in storms and passes no sand along, so spits end blunt
      D z0=sea-act;D have=max(0.,min(sed[i],bed[i]-z0))*A[i];D want=Q[a]*dts/(.5*(H+1)*1.);
      I src=i; if(have<.25*want){ // the wet node is bare: waves cut the beach or dune foot behind it
        I mw=-1;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(!wet[j]&&sed[j]>.3&&bed[j]<sea+4&&bed[j]-sed[j]<sea+.5){I c=0;for(I h=p[j];h<p[j+1];h++)c+=wet[nb[h]];if(c>mw){mw=c;src=j;}}}if(src!=i)have=max(0.,min(sed[src],bed[src]-(sea-.6)))*A[src];}
      D v=min(want,.3*have);if(v<=0)continue;bed[src]-=v/A[src];sed[src]-=v/A[src];if(src!=i&&bed[src]<sea-.3){wet[src]=1;flips++;}
      I h=1+(I)(rnd()%H),b=a;for(I k=0;k<h;k++){if(nx[b]<0||(k&&fr[S[b]]<.24))break;b=nx[b];}put(S[b],v);moved+=v;}}
  book[0]=moved;book[1]=S.size();book[2]=over;
}
// Debris that ice carries, or that falls on it, is let go along its whole edge. It moves down the ice surface, spreading among all lower neighbours, so a tongue that fans out drops a ring.
// The pile can stand no higher than the ice beside it; what is left over goes to the meltwater.
X void dump(I N,const I*p,const I*nb,const D*L,const D*A,const uint8_t*ocean,const D*H,D*vol,D*bed,D*sed,D*pend,D*book){
  vector<I> o;vector<D> z(N);for(I i=0;i<N;i++){z[i]=bed[i]+H[i];if(H[i]>5&&!ocean[i])o.push_back(i);}std::sort(o.begin(),o.end(),[&](I a,I b){return z[a]>z[b]||(z[a]==z[b]&&a<b);});
  D pil=0,wat=0;vector<D> cap(N,-1e9),in(N,0);vector<I> e;
  for(I i:o){D v=vol[i];if(v<=0)continue;vol[i]=0;D w=0;for(I k=p[i];k<p[i+1];k++){I j=nb[k];D g=(z[i]-z[j])/L[k];if(g>0)w+=g*L[k];}if(w<=0){pend[i]+=v/A[i];wat+=v;continue;}
    for(I k=p[i];k<p[i+1];k++){I j=nb[k];D g=(z[i]-z[j])/L[k];if(g<=0)continue;D q=v*g*L[k]/w;if(H[j]>5&&!ocean[j])vol[j]+=q;else{if(in[j]<=0)e.push_back(j);in[j]+=q;cap[j]=max(cap[j],z[i]);}}}
  for(I j:e){D room=max(0.,min(cap[j]-bed[j],40.))*A[j];D q=min(room,in[j]);bed[j]+=q/A[j];sed[j]+=q/A[j];pil+=q;D r=in[j]-q;if(r>0){pend[j]+=r/A[j];wat+=r;}in[j]=0;}
  book[0]=pil;book[1]=wat;
}
// Coastal dunes, after the slab model of Baas and Nield (2007). Wind lifts slabs of dry sand from the beach and from bare dunes and drops them in the lee of higher ground, on plants, or by chance.
// Plants thicken under slow burial and die back where sand is scoured or piles up fast. A bare patch opens now and then on windward dune sand (storm, slip or fire). Dune shapes are not drawn; ridges, blowouts
// and U-shaped dunes grow or fail to grow from these rules. Beach sand is made good from the shoreface in front of it for as long as there is any.
X void dunes(I N,const I*p,const I*nb,const D*xy,const D*L,const D*A,D pitch,const uint8_t*sea_,const uint8_t*lake,const D*expo,I nd,const D*wx,const D*wy,const D*wt,const D*pow3,D sea,D qb,D qd,I years,uint64_t seed,D*bed,D*sed,D*dune,D*plant,D*book){
  uint64_t x=seed*0x9E3779B97F4A7C15ULL+7;auto rnd=[&](){x^=x<<13;x^=x>>7;x^=x<<17;return (x>>11)*1.1102230246251565e-16;};
  vector<vector<I>> up(nd,vector<I>()),dn(nd,vector<I>()); vector<uint8_t> isb(N,0),act(N,0);vector<I> B,Ac,zone;
  for(I i=0;i<N;i++)if(!sea_[i]&&bed[i]>=sea&&bed[i]<sea+2.6&&sed[i]>.4&&!lake[i]){D e=0;for(I k=p[i];k<p[i+1];k++)if(sea_[nb[k]])e=max(e,expo[nb[k]]);if(e>.12){isb[i]=1;B.push_back(i);}}
  for(I i=0;i<N;i++)if(dune[i]>.05&&!sea_[i]&&!lake[i]){act[i]=1;Ac.push_back(i);}
  book[0]=B.size();book[1]=0;book[2]=0;if(B.empty()&&Ac.empty())return;
  // up- and downwind neighbours, found when first needed
  for(int d=0;d<nd;d++){up[d].assign(N,-2);dn[d].assign(N,-2);}
  auto nbr=[&](I i,int d,int s){I&c=(s>0?dn:up)[d][i];if(c!=-2)return c;D b=.5;I w=-1;for(I k=p[i];k<p[i+1];k++){I j=nb[k];D q=s*((xy[2*j]-xy[2*i])*wx[d]+(xy[2*j+1]-xy[2*i+1])*wy[d])/L[k];if(q>b){b=q;w=j;}}return c=w;};
  auto side=[&](I i,int d){D c[16];I r[16];int m=0;D s=0;for(I k=p[i];k<p[i+1]&&m<16;k++){I j=nb[k];D q=((xy[2*j]-xy[2*i])*wx[d]+(xy[2*j+1]-xy[2*i+1])*wy[d])/L[k];if(q>.6){c[m]=(q-.5)*(q-.5);s+=c[m];r[m++]=j;}}if(!m)return nbr(i,d,1);D u=rnd()*s;for(int a=0;a<m;a++){u-=c[a];if(u<=0)return r[a];}return r[m-1];};
  auto lee=[&](I i,int d){I u=i;D l=0;for(int h=0;h<7;h++){I w=nbr(u,d,-1);if(w<0)return false;l+=hypot(xy[2*w]-xy[2*u],xy[2*w+1]-xy[2*u+1]);if(bed[w]-bed[i]>.268*l)return true;u=w;}return false;};
  vector<D> yr(N,0);vector<I> tch;auto touch=[&](I i){if(yr[i]==0)tch.push_back(i);if(!act[i]&&!sea_[i]&&!lake[i]){act[i]=1;Ac.push_back(i);}};
  auto slip=[&](I i){for(int t=0;t<12;t++){D g=.62;I b=-1;D l=1;for(I k=p[i];k<p[i+1];k++){D q=(bed[i]-bed[nb[k]])/L[k];if(q>g){g=q;b=nb[k];l=L[k];}}if(b<0)return;D v=min(max(0.,min(sed[i],dune[i])),.5*(bed[i]-bed[b]-.6*l))*A[i];if(v<=0)return;bed[i]-=v/A[i];sed[i]-=v/A[i];dune[i]-=v/A[i];touch(b);bed[b]+=v/A[b];sed[b]+=v/A[b];if(!sea_[b]&&!lake[b])dune[b]+=v/A[b];i=b;}};
  auto fly=[&](I i,D v,int d){I c=i;for(int h=0;h<60;h++){I t=side(c,d);if(t<0)break;if((bed[t]-bed[c])/pitch>.5)break;c=t;if(sea_[c]||lake[c])break;if(isb[c])continue;D pd=dune[c]>.1?.6:.4;pd+=(1-pd)*plant[c];if(rnd()<pd||lee(c,d))break;}
    touch(c);bed[c]+=v/A[c];sed[c]+=v/A[c];if(!sea_[c]&&!lake[c])dune[c]+=v/A[c];yr[c]+=v/A[c]+1e-12;slip(c);return c;};
  D in=0,mv=0;const D sl=.25;
  for(I y=0;y<years;y++){ D u=rnd();int d=0;while(d<nd-1&&(u-=wt[d])>0)d++;
    for(I i:B){D w=pow3[(size_t)d*N+i];if(w<=.01)continue;I t0=nbr(i,d,1);if(t0<0||sea_[t0])continue;D want=qb*w*pitch*min(1.,2*expo[i]+.2); // m3 a year from this stretch of beach
      while(want>0){D v=min(want,sl*A[i]);if(want<sl*A[i]&&rnd()>want/(sl*A[i]))break;v=sl*A[i];want-=v; I s=i;int hop=1+(int)(rnd()*5);I last=-1;for(int h=0;h<hop;h++){I b=-1;D z=1e9;for(I k=p[s];k<p[s+1];k++){I j=nb[k];if(sea_[j]&&bed[j]<z&&j!=last){z=bed[j];b=j;}}if(b<0||bed[b]<sea-8)break;last=s;s=b;}
        if(s==i||sed[s]*A[s]<2*v)continue;bed[s]-=v/A[s];sed[s]-=v/A[s];in+=v;fly(i,v,d);}}
    D pe=qd/(1.67*pitch)/sl; I na=Ac.size();
    for(I a=0;a<na;a++){I i=Ac[a];if(dune[i]<sl||isb[i]||sed[i]<sl||lake[i]||sea_[i]||bed[i]<sea)continue;D w=pow3[(size_t)d*N+i]*max(0.,1-plant[i]/.7);if(w<=.01||rnd()>pe*w||lee(i,d))continue;D v=sl*A[i];bed[i]-=sl;sed[i]-=sl;dune[i]-=sl;if(yr[i]==0)tch.push_back(i);yr[i]-=sl;mv+=v;fly(i,v,d);}
    for(I a=0;a<na;a++){I i=Ac[a];D g=yr[i];g=g<0?.10+1.5*g:g<.6?.10:.10-.8*(g-.6);plant[i]=min(1.,max(0.,plant[i]+g));
      if(dune[i]>2&&plant[i]>.5&&rnd()<5e-5&&!lee(i,0)&&pow3[i]>.3){for(I k=p[i];k<p[i+1];k++){I j=nb[k];plant[j]=0;for(I h=p[j];h<p[j+1];h++)plant[nb[h]]=0;}}}
    for(I i:tch)yr[i]=0;tch.clear();}
  book[1]=in;book[2]=mv;
}

// Soil slips. A sheet of soil lets go when storm water in it rises far enough: from the infinite-slope balance, the wet share of its depth that brings the factor of safety to one is
//   m = C/(gw z cos2 tan(phi)) + (g/gw)(1 - tan(slope)/tan(phi)),  phi 36 degrees, C soil and root strength.
// Such storms are taken to come once in 50 years for m = 0, 1,000 for 0.5 and 20,000 for 1, sooner where a hollow gathers water. Thin soil waits until enough has built up again.
// The whole sheet runs down the drainage line to ground gentler than 10 degrees. Blocky rubble more than a few metres deep drains freely and stays.
X D slips(I N,const I*rec,const D*len,const D*A,const D*up,const uint8_t*ocean,const uint8_t*mode,const D*veg,D dt,uint64_t seed,D*bed,D*sed,D*pend,D*slid){
  std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(0,1);D tot=0;
  for(I i=0;i<N;i++){D u=U(g);if(ocean[i]||mode[i]!=0||sed[i]<.2||rec[i]==i)continue;I r=rec[i];D t=(bed[i]-bed[r])/len[i];if(t<.4)continue;D c2=1/(1+t*t),z=sed[i];
    D m=(1.5+4.5*veg[i])/(9.8*z*c2*.727)+1.73*(1-t/.727);D k=.02*exp(-6*max(0.,m))*min(3.,max(.5,sqrt(up[i]/2000.)))*(.25+.75*veg[i])*exp(-max(0.,z-3.));if(u>1-exp(-k*dt))continue;
    D v=(z-.05)*A[i];bed[i]-=z-.05;sed[i]=.05;slid[i]+=z-.05;tot+=v;I j=i;for(int h=0;h<4000;h++){I q=rec[j];if(q==j||ocean[j]||mode[j]!=0)break;if((bed[j]-bed[q])/len[j]<.18&&h>0)break;j=q;}pend[j]+=v;}
  return tot;}
