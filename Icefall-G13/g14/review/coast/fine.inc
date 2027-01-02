// Private coast test. The same rules on a mesh whose points are closer together in one square.
// m[i] = how many times finer than the native 20 m grid the ground around point i is (1 outside the square).
// With m = 1 everywhere each routine does exactly what the original does, in the same order.
namespace finer {
const D CELL=(240./13.)*(240./13.);   // ground that one native point stands for, m2
}

// Soil production and creep. Links between native points take the original substeps. Links that touch a finer point take as many more as their length needs.
X void creep_mix(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*prod,const D*Dc,D Sc,D dt,int sub,int subf,const I*m,D*bed,D*sed){
  vector<D> dh(N); D h=dt/sub;
  for(I i=0;i<N;i++)if(!skip[i])sed[i]+=0.45*log1p(prod[i]*dt*exp(-sed[i]/0.45)/0.45);
  for(int t=0;t<sub;t++){
    vector<D> outf(N,0);
    for(I i=0;i<N;i++){ if(skip[i])continue; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;D g=(bed[i]-bed[j])/L[k];if(g>0){D r=min(g/Sc,.97);outf[i]+=Dc[i]*g/(1-r*r)*fw[k]*h;}}}
    for(I i=0;i<N;i++){D s=0; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;I d=bed[i]>bed[j]?i:j;if(skip[d])continue;D g=fabs(bed[i]-bed[j])/L[k];D r=min(g/Sc,.97);D f=Dc[d]*g/(1-r*r)*fw[k]*h;
        D have=sed[d]*A[d]*.5; if(outf[d]>have)f*=have/outf[d]; s+=(d==i)?-f:f;} dh[i]=s/A[i];}
    for(I i=0;i<N;i++){bed[i]+=dh[i];sed[i]=max(0.,sed[i]+dh[i]);}
  }
  vector<I> act;for(I i=0;i<N;i++){bool a=m[i]>1;for(I k=p[i];k<p[i+1]&&!a;k++)a=m[nb[k]]>1;if(a)act.push_back(i);}
  if(act.empty())return;
  h=dt/subf; vector<D> outf(N,0);
  for(int t=0;t<subf;t++){
    for(I i:act){outf[i]=0;if(skip[i])continue;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;D g=(bed[i]-bed[j])/L[k];if(g>0){D r=min(g/Sc,.97);outf[i]+=Dc[i]*g/(1-r*r)*fw[k]*h;}}}
    for(I i:act){D s=0;for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;I q=bed[i]>bed[j]?i:j;if(skip[q])continue;D g=fabs(bed[i]-bed[j])/L[k];D r=min(g/Sc,.97);D f=Dc[q]*g/(1-r*r)*fw[k]*h;
        D have=sed[q]*A[q]*.5;if(outf[q]>have)f*=have/outf[q];
        f=min(f,fabs(bed[i]-bed[j])*A[i]*A[j]/(A[i]+A[j])/6.); // a link never evens out more than a sixth of its own step at once, so small triangles and very steep links cannot overshoot
        s+=(q==i)?-f:f;}dh[i]=s/A[i];}
    for(I i:act){bed[i]+=dh[i];sed[i]=max(0.,sed[i]+dh[i]);}
  }
}

// Bank attack. The original moves a bank back by at most one point a step and drops what is left over. Between finer points one step may cross up to m of them, so the distance stays the same.
X D lateral_mix(I N,const I*p,const I*nb,const D*xy,const D*L,const D*A,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*Kr,const D*Ks,D em,D qmin,D Cl,D dt,uint64_t seed,const I*m,D*acc,D*bed,D*sed,D*pend){
  vector<I> don(N,-1);for(I i=0;i<N;i++){I r=rec[i];if(r!=i&&!ocean[i]&&(don[r]<0||q[i]>q[don[r]]))don[r]=i;}
  std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(-1,1);D tot=0;
  for(I i=0;i<N;i++){D rn=U(g);if(ocean[i]||mode[i]!=0||q[i]<qmin)continue;I d=don[i],r=rec[i];if(d<0||r==i)continue;
    D ax=xy[2*i]-xy[2*d],ay=xy[2*i+1]-xy[2*d+1],bx=xy[2*r]-xy[2*i],by=xy[2*r+1]-xy[2*i+1];D la=hypot(ax,ay),lb=hypot(bx,by);D cx=ax/la-bx/lb,cy=ay/la-by/lb;D tx=ax/la+bx/lb,ty=ay/la+by/lb;D tl=hypot(tx,ty)+1e-9;cx+=-ty/tl*rn*.35;cy+=tx/tl*rn*.35;
    I j=-1;D best=.1;D lj=1;for(I k=p[i];k<p[i+1];k++){I c=nb[k];if(c==d||c==r||ocean[c]||mode[c]!=0||q[c]>.5*q[i])continue;D s=((xy[2*c]-xy[2*i])*cx+(xy[2*c+1]-xy[2*i+1])*cy)/L[k];if(s>best){best=s;j=c;lj=L[k];}}
    if(j<0)continue;
    // At 20 m the bank a river wears is the next point, about 20 m off. Between finer points it is looked for across the flat floor as far as that, in the same direction.
    if(m[i]>1){D cl=hypot(cx,cy)+1e-12;while(bed[j]-bed[i]<.4){D ox=xy[2*j]-xy[2*i],oy=xy[2*j+1]-xy[2*i+1];if(hypot(ox,oy)>=18.46)break;I c0=j;j=-1;best=.1;
        for(I k=p[c0];k<p[c0+1];k++){I c=nb[k];if(c==i||c==d||c==r||ocean[c]||mode[c]!=0||q[c]>.5*q[i])continue;
          D s=((xy[2*c]-xy[2*i])*cx+(xy[2*c+1]-xy[2*i+1])*cy)/cl-(ox*cx+oy*cy)/cl-.3*fabs((xy[2*c]-xy[2*i])*cy-(xy[2*c+1]-xy[2*i+1])*cx)/cl;if(s/L[k]>best){best=s/L[k];j=c;lj=L[k];}} // straight on, without drifting sideways
        if(j<0)break;}
      if(j<0)continue;}
    D H=bed[j]-bed[i];if(H<.4)continue;D S=max(5e-4,(bed[i]-bed[r])/len[i]);D al=min(1.,sed[j]/H);D K=al*Ks[j]+(1-al)*Kr[j];
    D bend=min(1.5,hypot(cx,cy)+.15);
    if(m[i]<2){acc[j]+=Cl*K*pow(q[i],em)*pow(S,.7)*bend*dt/lj*(12./(12.+H)); if(acc[j]<1)continue;acc[j]=0;
      D v=(H-.1)*A[j];pend[i]+=v;tot+=v;sed[j]=max(0.,sed[j]-(H-.1));bed[j]=bed[i]+.1;continue;}
    D t=dt;const D base=Cl*pow(q[i],em)*pow(S,.7)*bend;
    for(I n=0;n<m[i]&&t>0;n++){D v=base*K*(12./(12.+H))/lj,need=max(0.,1-acc[j])/max(v,1e-30);if(need>t){acc[j]+=v*t;break;}
      t-=need;acc[j]=0;D vol=(H-.1)*A[j];pend[i]+=vol;tot+=vol;sed[j]=max(0.,sed[j]-(H-.1));bed[j]=bed[i]+.1;
      I c0=j;j=-1;best=.1;for(I k=p[c0];k<p[c0+1];k++){I c=nb[k];if(c==i||c==d||c==r||ocean[c]||mode[c]!=0||q[c]>.5*q[i]||bed[c]-bed[i]<.4)continue;D s=((xy[2*c]-xy[2*c0])*cx+(xy[2*c+1]-xy[2*c0+1])*cy)/L[k];if(s>best){best=s;j=c;lj=L[k];}}
      if(j<0)break;H=bed[j]-bed[i];al=min(1.,sed[j]/H);K=al*Ks[j]+(1-al)*Kr[j];}}
  return tot;}

// Soil slips. At 20 m one point is one slip of about 340 m2. Between finer points the chance per point falls with its area and a slip takes the joined steep soil around it up to the same 340 m2.
X D slips_mix(I N,const I*p,const I*nb,const I*rec,const D*len,const D*A,const D*up,const uint8_t*ocean,const uint8_t*mode,const D*veg,D dt,uint64_t seed,const I*m,D*bed,D*sed,D*pend,D*slid){
  std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(0,1);D tot=0;vector<I> body;vector<I> mark;
  auto steep=[&](I i){if(ocean[i]||mode[i]!=0||sed[i]<.2||rec[i]==i)return false;return (bed[i]-bed[rec[i]])/len[i]>=.4;};
  for(I i=0;i<N;i++){D u=U(g);if(ocean[i]||mode[i]!=0||sed[i]<.2||rec[i]==i)continue;I r=rec[i];D t=(bed[i]-bed[r])/len[i];if(t<.4)continue;D c2=1/(1+t*t),z=sed[i];
    D w=(1.5+4.5*veg[i])/(9.8*z*c2*.727)+1.73*(1-t/.727);D k=.02*exp(-6*max(0.,w))*min(3.,max(.5,sqrt(up[i]/2000.)))*(.25+.75*veg[i])*exp(-max(0.,z-3.));
    if(m[i]<2){if(u>1-exp(-k*dt))continue;
      D v=(z-.05)*A[i];bed[i]-=z-.05;sed[i]=.05;slid[i]+=z-.05;tot+=v;I j=i;for(int h=0;h<4000;h++){I q=rec[j];if(q==j||ocean[j]||mode[j]!=0)break;if((bed[j]-bed[q])/len[j]<.18&&h>0)break;j=q;}pend[j]+=v;continue;}
    if(u>1-exp(-k*dt*A[i]/finer::CELL))continue;
    if(mark.empty())mark.assign(N,-1);
    body.clear();body.push_back(i);mark[i]=i;D area=A[i];
    for(size_t n=0;n<body.size()&&area<finer::CELL;n++)for(I e=p[body[n]];e<p[body[n]+1]&&area<finer::CELL;e++){I j=nb[e];if(mark[j]==i||!steep(j))continue;mark[j]=i;body.push_back(j);area+=A[j];}
    D v=0;for(I b:body){D cut=sed[b]-.05;v+=cut*A[b];bed[b]-=cut;sed[b]=.05;slid[b]+=cut;}
    tot+=v;I j=i;for(int h=0;h<40000;h++){I q=rec[j];if(q==j||ocean[j]||mode[j]!=0)break;if(mark[j]!=i&&(bed[j]-bed[q])/len[j]<.18&&h>0)break;j=q;}pend[j]+=v;}
  return tot;}

// Smooth the land mask over the same 40 m or so whatever the spacing: 4 passes at 20 m, 4 m^2 passes where points are m times closer. Then the original distance search.
#pragma GCC push_options
#pragma GCC optimize("no-fast-math","fp-contract=off")
X int shoreface_mix(I N,const I*p,const I*nb,const D*xy,const D*bed,D sea,const uint8_t*zone,const I*m,D*pot,uint8_t*neg){
    vector<D> a(N),b(N),w(N);
    for(I i=0;i<N;i++){a[i]=bed[i]>=sea?1.:0.;w[i]=.5/(p[i+1]-p[i]);pot[i]=0.;}
    vector<D> first(a);
    for(int r=0;r<4;r++){
        for(I i=0;i<N;i++){D sum=0.;for(I e=p[i];e<p[i+1];e++)sum+=a[nb[e]];b[i]=.5*a[i]+w[i]*sum;}
        a.swap(b);
    }
    vector<I> act;vector<D> far(N,1e9);
    for(I i=0;i<N;i++)if(m[i]>1)for(I e=p[i];e<p[i+1];e++)if(first[nb[e]]!=first[i]){far[i]=0;act.push_back(i);break;}
    for(size_t n=0;n<act.size();n++){I i=act[n];for(I e=p[i];e<p[i+1];e++){I j=nb[e];if(m[j]<2||far[j]<1e8)continue;D s=far[i]+hypot(xy[2*i]-xy[2*j],xy[2*i+1]-xy[2*j+1]);if(s>110.)continue;far[j]=s;act.push_back(j);}}
    if(!act.empty()){
        I top=0;for(I i:act)top=max(top,4*m[i]*m[i]);
        for(I i:act)b[i]=a[i];
        for(I r=4;r<top;r++){
            for(I i:act){if(4*m[i]*m[i]<=r)continue;D sum=0.;for(I e=p[i];e<p[i+1];e++)sum+=a[nb[e]];b[i]=.5*a[i]+w[i]*sum;}
            for(I i:act)if(4*m[i]*m[i]>r)a[i]=b[i];
        }
    }
    shore_distance::Tree tree;
    for(I i=0;i<N;i++)a[i]-=.5;
    for(I i=0;i<N;i++)if(a[i]<0.)for(I e=p[i];e<p[i+1];e++){I j=nb[e];if(a[j]<0)continue;D t=a[i]/(a[i]-a[j]);tree.points.push_back({xy[2*i]+t*(xy[2*j]-xy[2*i]),xy[2*i+1]+t*(xy[2*j+1]-xy[2*i+1])});}
    int n=tree.points.size();if(n==0)return 0;
    tree.limits.resize(n);tree.build(0,n,0);
    for(I i=0;i<N;i++)if(zone[i]){D R=a[i]<0.?1500.:60.;pot[i]=std::sqrt(tree.query(0,n,0,xy[2*i],xy[2*i+1],R*R));neg[i]=a[i]<0.;}
    return n;
}
#pragma GCC pop_options
