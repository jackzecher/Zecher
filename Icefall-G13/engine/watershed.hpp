// G13. Rates in m/yr, storage in m water equivalent per horizontal area.
// Over geologic dt use the analytic integral of a linear aquifer reservoir.
// Atmospheric input includes snow. A change in resolved local ice inventory
// is debited first. Ice transfer from neighbouring columns is diagnosed separately.
X void yield13(I N,const D*A,const D*rain,const D*bed,const D*soil,const D*ice,
 const uint8_t*oc,D sea,D cold,D dt,D*gw,D*oldice,D*run,D*drought,D*quick,D*book,const I*p,const I*nb){
 for(int j=0;j<9;j++)book[j]=0;
 // Resolve lateral ice transport inside each contiguous glaciated patch.
 // First charge accumulation to precipitation at that cell. Any excess must
 // come from the same connected ice body, including ablation from a donor.
 vector<D> shift;vector<I> parent;
 bool need=false;
 for(I i=0;i<N&&!need;i++)if(!oc[i]&&(ice[i]-oldice[i])*.9/dt>rain[i]*(1-.2*cold))need=true;
 if(need){
  parent.assign(N,-1);shift.assign(N,0.);
  vector<I> patch;
  for(I a=0;a<N;a++)if(parent[a]<0&&!oc[a]&&(ice[a]>0.||oldice[a]>0.)){
   patch.clear();patch.push_back(a);parent[a]=a;
   D needvol=0.,surplus=0.;
   for(size_t t=0;t<patch.size();++t){
    I i=patch[t]; D available=rain[i]*(1-.2*cold)-(ice[i]-oldice[i])*.9/dt;
    shift[i]=-available;needvol+=max(0.,-available)*A[i];surplus+=max(0.,available)*A[i];
    for(I e=p[i];e<p[i+1];e++){
     I j=nb[e];if(!oc[j]&&parent[j]<0&&(ice[j]>0.||oldice[j]>0.)){parent[j]=a;patch.push_back(j);}
    }
   }
   // Remaining excess (if any) is an explicit unresolved source in book[5].
   // A run with a significant unresolved amount cannot pass water closure.
   D f=min(1.,needvol/max(1.e-20,surplus));
   for(I i:patch)if(shift[i]<0.)shift[i]*=f;
  }
 }
 for(I i=0;i<N;i++){
  D old=gw[i], P=max(0.,rain[i]*(1-.2*cold));
  D delta=(ice[i]-oldice[i])*.9/dt;
  oldice[i]=ice[i];
  if(oc[i]){book[7]+=old*A[i];gw[i]=run[i]=quick[i]=drought[i]=0;continue;}
  // Unresolved advected ice is excluded from liquid supply. Negative delta releases water.
  D Iin=need?shift[i]:0., L=max(0.,P+Iin-delta);
  D pet=max(.07,.61-.00022*max(0.,bed[i]-sea)-.24*cold);
  // Turc-Pike water/energy limit with reduced evapotranspiration on exposed rock.
  D cover=soil[i]/(.25+soil[i]), E=L*pet/std::hypot(L,pet)*(.45+.55*cover);
  if(ice[i]>1.)E*=.12;
  D net=max(0.,L-E);
  D recharge=net*(.18+.65*cover)/(1.+.4*net);
  D tau=.06+min(2.5,.35*soil[i]); // years
  D release=-std::expm1(-dt/tau);
  D end=old+(tau*recharge-old)*release;
  D cap=.04+.24*max(0.,soil[i]);
  D storage=min(cap,max(0.,end));
  D base=max(0.,recharge+(old-storage)/dt);
  gw[i]=storage;
  quick[i]=net-recharge;run[i]=quick[i]+base;
  drought[i]=max(0.,1.-(E+min(.45*base,.3*cover))/pet);
  D a=A[i]*dt;
  book[0]+=P*a;book[1]+=E*a;book[2]+=run[i]*a;book[3]+=(storage-old)*A[i];
  book[4]+=delta*a;book[5]+=Iin*a;book[6]+=quick[i]*a;
 }
 book[8]=book[0]+book[5]-book[1]-book[2]-book[3]-book[4];
}

// Exact annihilation of any linear function on a nonuniform mesh.
// Remove least-squares tangent plane, then normalize by radial second moment.
X void curvature13(I N,const I*p,const I*nb,const D*xy,const D*bed,D*conv){
 for(I i=0;i<N;i++){
  D sx=0,sy=0,sz=0,xx=0,xy_=0,yy=0,xz=0,yz=0;
  for(I k=p[i];k<p[i+1];++k){
   I j=nb[k]; D x=xy[2*j]-xy[2*i],y=xy[2*j+1]-xy[2*i+1],z=bed[j]-bed[i];
   sx+=x;sy+=y;sz+=z;xx+=x*x;yy+=y*y;xy_+=x*y;xz+=x*z;yz+=y*z;
  }
  D det=xx*yy-xy_*xy_;
  conv[i]=det>1e-18?4.*(((yy*xz-xy_*yz)*sx+(xx*yz-xy_*xz)*sy)/det-sz)/(xx+yy):0;
 }
}

// Quasi-steady drainage potential. Lateral recharge is routed only through permeable
// soil, intercepted along saturated paths, and limited by drainage to the local channel.
// This is an independent diagnostic of recharge already counted in the water budget.
X void head13(I N,const I*p,const I*nb,const D*L,const D*A,const I*rec,const I*ord,
 const D*z,const D*w,const D*sed,const D*run,const D*fast,const D*Q,const uint8_t*oc,D sea,D*head){
 vector<D> sub(N,0);
 for(I k=N-1;k>=0;--k){
  I i=ord[k],r=rec[i]; if(oc[i]||i==r){head[i]=0; continue;}
  D wet=max(0.,run[i]-fast[i])*A[i]+sub[i];
  D grad=0;
  for(I e=p[i];e<p[i+1];e++) grad+=std::abs(z[i]-z[nb[e]])/L[e];
  grad=max(.00025,grad/(p[i+1]-p[i]));
  D depth=max(.12,sed[i]), scale=min(1.55,.25+.28*depth);
  // Transmissivity at saturation (m2/yr), increasing in coarse valley fill.
  D T=(290.+1600.*depth+9500.*max(0.,depth-2.))*grad*sqrt(A[i]);
  head[i]=min(max(0.,z[i]-sea),scale*max(0.,std::log(T/max(1.e-12,wet))));
  if(w[i]>z[i]+.05||Q[i]>.15*3.156e7){head[i]=0;continue;}
  sub[r]+=min(wet,T);
 }
}

// Representative overbank event on the actual irregular bed. The flood volume
// is a partition of the hydrograph. Unsettled material stays in channel load.
// Each step builds new alluvium before the next route, no post-process carving.
struct Spillage{
 const I*p,*nb; const D*L,*A,*fast,*q; const uint8_t *ocean,*mode;
 D *bed,*sed,*hist,*age,*freq,*book,dt;vector<D> diverted[2];
 vector<I> mark; vector<D> limit,rate,dh; I uid=0;
 struct Cell {I i; D t,room,conduct;};
 vector<Cell> fan;
 Spillage(I N,const I*p_,const I*nb_,const D*L_,const D*A_,const D*fast_,const D*q_,
 const uint8_t*oc_,const uint8_t*md_,D*z,D*sd,D*h,D*a,D*f,D*t,D dt_):
 p(p_),nb(nb_),L(L_),A(A_),fast(fast_),q(q_),ocean(oc_),mode(md_),bed(z),sed(sd),hist(h),age(a),freq(f),book(t),dt(dt_),mark(N),limit(N),rate(N),dh(N){
  for(int k=0;k<6;k++)book[k]=0;for(auto &vol:diverted)vol.assign(N,0.);
  for(I i=0;i<N;i++){age[i]+=dt;}
 }
 D spill(I i,D length,D slope,D flux){
  D mean=q[i]/3.156e7,quick=fast[i]/3.156e7;
  if(mean<.008||quick<=0||slope>.15||ocean[i]||mode[i])return flux;
  // An annual flood pulse and rarer high stage. 4% and 0.4% duration.
  // Their integrated volumes (0.28 + 0.084 of fast flow) leave the rest in-channel.
  for(int ev=0;ev<2;ev++){
   D duty=ev?.004:.04,peak=quick*(ev?21.:7.), base=mean-quick;
   D width=3.8*sqrt(mean+quick*3.);
   D h=std::pow(.043*(peak+base)/(width*sqrt(max(slope,.00025))),.6);
   D stage=bed[i]+h; if(h<.09)continue;
   D pulse=peak*duty*3.156e7;
   D avail=min(peak*3600.,max(0.,pulse-diverted[ev][i]));
   if(avail<=0.)continue; // one hour of conveyance available as local temporary storage
   D push=min(.60,sqrt(9.81*h)*.18),reach=push*1800.; // travel during rising limb
   ++uid;fan.clear();fan.push_back({i,0,0,0});mark[i]=uid;limit[i]=0;
   D space=0,weight=0;
   for(size_t ix=0;ix<fan.size();ix++){
    I a=fan[ix].i;
    for(I k=p[a];k<p[a+1];k++){
     I j=nb[k]; if(mark[j]==uid||ocean[j]||mode[j]||q[j]>.49*q[i])continue;
     D dist=fan[ix].t+L[k]; if(dist>reach)continue;
     D slopef=.065*.065*push*push/std::pow(max(.065,stage-bed[a]-limit[a]),4./3.);
     D loss=limit[a]+L[k]*slopef,depth=stage-bed[j]-loss-dh[j];
     if(depth<=.015||bed[j]<bed[i]-.25*h)continue;
     mark[j]=uid; limit[j]=loss;
     D room=A[j]*depth,weightj=room*std::exp(-dist/(.4*reach));
     fan.push_back({j,dist,room,weightj});space+=room;weight+=weightj;
    }
    if(space>=avail)break;
   }
   if(space<=0)continue;
   D frac=min(1.,avail/space);
   D water=min(space,avail);book[1]+=water;diverted[ev][i]+=water;
   // Approximated settling loss exp(-ws*x/u/h); coarse particles remain bedload.
   D depfrac=.42*(ev?.29:.71)*(1.-std::exp(-.0018*length/(push*h)))*water/avail;
   D delivery=flux*dt*depfrac;
   D settled=0;
   for(size_t j=1;j<fan.size();j++){
    auto &f=fan[j];I b=f.i;
    rate[b]=max(rate[b],duty*frac*min(1.,f.room/(h*A[b])));
    D dv=min(delivery*f.conduct/weight,.38*f.room*frac),dz=dv/A[b];
    if(dz>0){dh[b]+=dz;hist[b]+=dz;if(dz>.05)age[b]=0;}
    settled+=dv;
   }
   flux=max(0.,flux-settled/dt); book[0]+=settled;book[3]+=delivery;
  }
  return flux;
 }
 void route(I i,I j){
  if(i!=j)for(I k=0;k<2;k++)diverted[k][j]+=diverted[k][i];
  else book[2]+=.364*fast[i];
 }
 void finish(I N){
  D memory=std::exp(-dt/500.);
  for(I i=0;i<N;i++){freq[i]=ocean[i]?0.:memory*freq[i]+(1.-memory)*rate[i];bed[i]+=dh[i];sed[i]+=dh[i];}
 }
};
