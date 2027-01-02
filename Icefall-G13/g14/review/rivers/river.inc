// Rivers between finer points. Private test rules, used only where points are closer than 20 m (m > 1).
namespace river {
const D YEAR=3.156e7, HALF=.5*4.*7.0710678118654755;   // half of 4 m per root of the flood flow, and the flood is 50 times the mean: the width the engine already assumes when it asks which stones a stream can move
const D TILT=2.89;
inline D half(D q){return HALF*std::sqrt(q/YEAR);}
// How the current at the outer bank answers a bend C (Ikeda and others 1981, as given by Schwenk, Lanzoni and Foufoula-Georgiou 2015, equation 2): -C + gain x the mean of C upstream, weighted by exp(-distance / answer).
inline D answer(D h){return h/(2*9.81*.043*.043/std::cbrt(h));}                 // h / 2 Cf, about one bed width
inline D gain(D q,D h){D U=50.*q/YEAR/(2.*half(q)*h);return .5*(U*U/(9.81*h)+TILT+1.);}   // (F^2 + A) / 2, A = tilt factor + 1
// flood depth over that width (Manning 0.043, as the engine's flood rule)
inline D depth(D q,D s){D Q=50.*q/YEAR;return std::pow(.043*Q/(2.*half(q)*std::sqrt(max(s,.00025))),.6);}
}
// The bed a river needs. Every point within half the flood width of the stream line, and lower than the flood, belongs to the bed: belt[j] = the nearest stream point (-1 elsewhere).
struct Line{const D*sl;const D*tx,*ty,*top,*left,*right;};       // slope and direction of the river, height of its flood, and how far its bed may reach to each side
static I belts_(I N,const I*p,const I*nb,const D*xy,const D*L,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*m,D qmin,I*belt,const Line*ln){
  for(I i=0;i<N;i++)belt[i]=-1;
  vector<I> line;for(I i=0;i<N;i++)if(m[i]>1&&!ocean[i]&&mode[i]==0&&rec[i]!=i&&q[i]>=qmin&&river::half(q[i])>.75*18.4615/m[i])line.push_back(i);
  std::sort(line.begin(),line.end(),[&](I a,I b){return q[a]!=q[b]?q[a]>q[b]:a<b;});
  vector<D> best(N,1e30);vector<I> seen(N,-1),todo;vector<uint8_t> big(N,0);
  // a stream point that stands inside the bed of a river at least twice its size is part of that river; larger rivers come first
  I n=0;
  for(I i:line){
    if(belt[i]>=0&&q[belt[i]]>=2.*q[i])continue;
    D R=river::half(q[i]),s=ln?ln->sl[i]:max(0.,(bed[i]-bed[rec[i]])/len[i]),top=ln&&ln->top?ln->top[i]:bed[i]+river::depth(q[i],s),far=R;if(ln&&ln->left)far=max(R,max(ln->left[i],ln->right[i]));
    todo.clear();todo.push_back(i);seen[i]=i;
    for(size_t k=0;k<todo.size();k++){I a=todo[k];for(I e=p[a];e<p[a+1];e++){I j=nb[e];if(seen[j]==i)continue;seen[j]=i;
      D d=std::hypot(xy[2*j]-xy[2*i],xy[2*j+1]-xy[2*i+1]);if(d>far||m[j]<2||ocean[j]||mode[j]!=0||bed[j]>top)continue;if(d>R&&d>(-(xy[2*j]-xy[2*i])*ln->ty[i]+(xy[2*j+1]-xy[2*i+1])*ln->tx[i]>=0?ln->left[i]:ln->right[i]))continue;
      todo.push_back(j);if(q[j]>.5*q[i])continue;             // the stream line itself
      if(belt[j]>=0&&q[belt[j]]>=2.*q[i])continue;
      if(belt[j]<0||d<best[j]||q[i]>=2.*q[belt[j]]){if(belt[j]<0)n++;belt[j]=i;best[j]=d;}}}
  }
  for(I i=0;i<N;i++)if(belt[i]>=0&&belt[belt[i]]>=0){I t=belt[i];for(int h=0;h<20&&belt[t]>=0;h++)t=belt[t];belt[i]=t==i?-1:t;}
  return n;
}
X I belts(I N,const I*p,const I*nb,const D*xy,const D*L,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*m,D qmin,I*belt){return belts_(N,p,nb,xy,L,rec,len,ocean,mode,q,bed,m,qmin,belt,nullptr);}
// Bends. In a bend a river digs its bed on the outside and builds a bar on the inside: the bed rises towards the inside by 2.89 h/R, h the flood depth and R the radius of the bend (mean of 45 bends of ten alluvial rivers, Suga 1963; 2.5 to 6 in Odgaard 1981).
// The slope a flood runs down: over the seven bed widths from one pool to the next, for in between the bed goes down into pools and up again.
X void flood_slope(I N,const D*len,const I*rec,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*m,D qmin,D*sl){
  vector<I> don(N,-1);for(I i=0;i<N;i++){sl[i]=0;I r=rec[i];if(r!=i&&!ocean[i]&&(don[r]<0||q[i]>q[don[r]]))don[r]=i;}
  for(I i=0;i<N;i++){if(m[i]<2||ocean[i]||mode[i]!=0||rec[i]==i||q[i]<qmin||river::half(q[i])<=.75*18.4615/m[i])continue;
    D far=max(18.4615,7*river::half(q[i])),a=0,b=0;I u=i,e=i;while(a<far&&don[u]>=0&&mode[don[u]]==0){u=don[u];a+=len[u];}while(b<far&&rec[e]!=e&&!ocean[e]&&mode[rec[e]]==0){b+=len[e];e=rec[e];}
    if(u!=e)sl[i]=max(0.,(bed[u]-bed[e])/max(1e-9,a+b));}}
// The middle line of each river bed. The stream line itself runs along the outer bank in a bend and crosses over between bends, so direction and curvature are taken from the middle.
struct Middle{vector<uint8_t> line;vector<I> up,dn;vector<D> tx,ty,cur,lag,cx,cy,l,r,mean;const D*len;
  template<class F> void walk(I i,D far,F f)const{D s=0;for(I u=i;up[u]>=0;){I c=up[u];s+=len[c];if(s>far)break;f(c,s);u=c;}s=0;for(I e=i;dn[e]>=0;){s+=len[e];e=dn[e];if(s>far)break;f(e,-s);}}
  Middle(I N,const D*xy,const D*A,const I*rec,const D*len_,const uint8_t*ocean,const uint8_t*mode,const D*q,const I*belt,const I*m,D qmin,const D*bed,const D*sl):line(N,0),up(N,-1),dn(N,-1),tx(N,0),ty(N,0),cur(N,0),lag(N,0),cx(N),cy(N),l(N,0),r(N,0),mean(N,0),len(len_){
    for(I i=0;i<N;i++)line[i]=m[i]>1&&!ocean[i]&&mode[i]==0&&rec[i]!=i&&belt[i]<0&&q[i]>=qmin&&river::half(q[i])>.75*18.4615/m[i];
    for(I i=0;i<N;i++)if(line[i]&&line[rec[i]]){I c=rec[i];dn[i]=c;if(up[c]<0||q[i]>q[up[c]])up[c]=i;}
    auto lay=[&](const vector<D>&px,const vector<D>&py,I i,D ell,bool bend){I u=i,e=i;D su=0,sd=0;walk(i,ell,[&](I c,D s){if(s>0){u=c;su=s;}else{e=c;sd=-s;}});D gx=px[e]-px[u],gy=py[e]-py[u],g=hypot(gx,gy);if(u==e||g<1e-6)return;tx[i]=gx/g;ty[i]=gy/g;
      if(!bend||su<.5*ell||sd<.5*ell)return;D ax=px[i]-px[u],ay=py[i]-py[u],bx=px[e]-px[i],by=py[e]-py[i],la=hypot(ax,ay),lb=hypot(bx,by);if(la<1e-6||lb<1e-6)return;cur[i]=atan2(ax*by-ay*bx,ax*bx+ay*by)/(.5*(la+lb));};
    vector<D> x(N),y(N),L0(N,0),R0(N,0),V(N,0),W(N,0);for(I i=0;i<N;i++){cx[i]=x[i]=xy[2*i];cy[i]=y[i]=xy[2*i+1];}
    for(I i=0;i<N;i++)if(line[i]){lay(x,y,i,max(18.4615,3*river::half(q[i])),false);V[i]=A[i]*bed[i];W[i]=A[i];}        // one and a half bed widths to both sides
    for(I j=0;j<N;j++){I i=belt[j];if(i<0||!line[i])continue;D n=-(xy[2*j]-xy[2*i])*ty[i]+(xy[2*j+1]-xy[2*i+1])*tx[i],h=.5*18.4615/m[j];L0[i]=max(L0[i],n+h);R0[i]=max(R0[i],-n+h);V[i]+=A[j]*bed[j];W[i]+=A[j];}
    for(I i=0;i<N;i++)if(line[i]){D h=river::half(q[i]),a=L0[i],b=R0[i],v=V[i],w=W[i];walk(i,h,[&](I c,D s){if(fabs(s)<=.5*h){a=max(a,L0[c]);b=max(b,R0[c]);}v+=V[c]-sl[i]*s*W[c];w+=W[c];});l[i]=a;r[i]=b;mean[i]=v/w;x[i]-=ty[i]*.5*(a-b);y[i]+=tx[i]*.5*(a-b);}
    for(I i=0;i<N;i++)if(line[i]){D a=x[i],b=y[i],k=1;walk(i,2*river::half(q[i]),[&](I c,D){a+=x[c];b+=y[c];k++;});cx[i]=a/k;cy[i]=b/k;}
    for(I i=0;i<N;i++)if(line[i])lay(cx,cy,i,max(18.4615,2*river::half(q[i])),true);
    // The current answers a bend only some way downstream of it: what counts is the bend upstream, weighted by exp(-distance / (h / 2 Cf)) (Ikeda, Parker and Sawai 1981). Cf is the friction of the flood, from the same Manning number as its depth.
    for(I i=0;i<N;i++)if(line[i]){D h=river::depth(q[i],sl[i]),ell=river::answer(h),s=0,a=0,b=0,f0=cur[i],g0=1;I u=i;while(up[u]>=0&&s<5*ell){u=up[u];D ds=len[u];s+=ds;D g=exp(-s/ell);a+=.5*ds*(f0+cur[u]*g);b+=.5*ds*(g0+g);f0=cur[u]*g;g0=g;}lag[i]=b>0?a/b:cur[i];}}};
// What the banks feel, for the rule of bank wear: towards which side, how strongly, along which direction, by how much chance, and how far off the bank may be. The current's answer is divided by (gain - 1), so that a long even bend wears as fast as before. Short bends fade, and bends of about ten bed widths grow fastest.
// The engine adds a chance part to the bend, and a wear of 0.15 where a river runs straight. The published law has neither: a straight river does not wander, and bends grow from any small unevenness. So both are left out for rivers whose bed is resolved. For streams narrower than that the chance part stays, one draw for 20 m of stream instead of one for every finer point.
X void bend_feel(I N,const D*xy,const D*A,const I*rec,const D*len,const I*ord,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*belt,const I*m,D qmin,const D*sl,uint64_t seed,D*out){
  Middle M(N,xy,A,rec,len,ocean,mode,q,belt,m,qmin,bed,sl);std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(-1,1);vector<D> at(N,0),draw(N,0);
  vector<I> don(N,-1);for(I i=0;i<N;i++){I r=rec[i];if(r!=i&&!ocean[i]&&(don[r]<0||q[i]>q[don[r]]))don[r]=i;}
  for(I n=0;n<N;n++){I i=ord[n],r=rec[i];D*o=out+6*i;if(m[i]<2||ocean[i])continue;D ell=max(18.4615,2*river::half(q[i]));
    if(r!=i&&!ocean[r]&&m[r]>1&&don[r]==i&&at[r]+len[i]<ell){at[i]=at[r]+len[i];draw[i]=draw[r];}else draw[i]=U(g);o[4]=draw[i];
    o[0]=o[1]=o[2]=o[3]=o[5]=0;if(!M.line[i])continue;D G=river::gain(q[i],river::depth(q[i],sl[i])),k=(-M.cur[i]+G*M.lag[i])/(G-1)*18.4615;                                         // the engine's measure of a bend: how far the river turns in 20 m
    o[4]=0;o[0]=k*M.ty[i];o[1]=-k*M.tx[i];o[2]=M.tx[i];o[3]=M.ty[i];o[5]=river::half(q[i])+hypot(xy[2*i]-M.cx[i],xy[2*i+1]-M.cy[i])+1.5*18.4615/m[i];}}
// The bed is as wide as the flood wherever the stream line runs in it. Where a bank stands close on one side, the bed reaches further on the other. The flood stands its depth above the mean of the bed, not above the pool or bar the stream line crosses.
X I belts_bend(I N,const I*p,const I*nb,const D*xy,const D*A,const D*L,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*m,D qmin,const D*sl,I*belt){
  Line a{sl,nullptr,nullptr,nullptr,nullptr,nullptr};belts_(N,p,nb,xy,L,rec,len,ocean,mode,q,bed,m,qmin,belt,&a);
  Middle M(N,xy,A,rec,len,ocean,mode,q,belt,m,qmin,bed,sl);vector<D> left(N,0),right(N,0),top(N);
  for(I i=0;i<N;i++){top[i]=bed[i]+river::depth(q[i],sl[i]);if(!M.line[i])continue;D R=river::half(q[i]);left[i]=2*R-min(R,M.r[i]);right[i]=2*R-min(R,M.l[i]);top[i]=M.mean[i]+river::depth(q[i],sl[i]);}
  Line b{sl,M.tx.data(),M.ty.data(),top.data(),left.data(),right.data()};return belts_(N,p,nb,xy,L,rec,len,ocean,mode,q,bed,m,qmin,belt,&b);}
// One bed, one load. The river step sees each stream point as the whole strip of bed that belongs to it: its area, its mean height and the mean thickness of its loose layer, evened over one bed width along the river.
// Without this every bed point works as a river of its own with the full flow and no gravel coming in, scours down to the stream line, and a river in balance digs in by 0.1 mm a year.
X void bed_means(I N,const D*xy,const D*A,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const I*belt,const I*m,D qmin,const D*sl,const D*bed,const D*sed,uint8_t*line,D*B,D*S,D*AE){
  Middle M(N,xy,A,rec,len,ocean,mode,q,belt,m,qmin,bed,sl);vector<D> W(N,0),T(N,0);
  for(I i=0;i<N;i++){line[i]=M.line[i];B[i]=bed[i];S[i]=sed[i];AE[i]=A[i];if(M.line[i]){W[i]=A[i];T[i]=A[i]*sed[i];}}
  for(I j=0;j<N;j++){I i=belt[j];if(i>=0&&M.line[i]){W[i]+=A[j];T[i]+=A[j]*sed[j];}}
  for(I i=0;i<N;i++)if(M.line[i]){D w=W[i],t=T[i];M.walk(i,river::half(q[i]),[&](I c,D){w+=W[c];t+=T[c];});AE[i]=W[i];B[i]=M.mean[i];S[i]=t/w;}}
// A pond on a river that is no deeper than one and a half times its flood and no longer than six bed widths is a pool in its bed, not a lake: the river goes on working there. Pools stand five to seven widths apart.
X I pools13(I N,const I*ord,const I*rec,const D*len,const D*A,const uint8_t*ocean,uint8_t*mode,const D*w,const D*q,const D*bed,const I*m){
  vector<I> out(N,-1);vector<D> top(N,0),area(N,0);vector<uint8_t> far(N,0);
  for(I n=0;n<N;n++){I i=ord[n],r=rec[i];if(mode[i]!=2||ocean[i])continue;I b=out[i]=(out[r]>=0&&std::abs(w[r]-w[i])<1e-6)?out[r]:i;top[b]=max(top[b],w[i]-bed[i]);area[b]+=A[i];if(m[i]<2)far[b]=1;}
  vector<uint8_t> ok(N,0);I k=0;
  for(I b=0;b<N;b++){if(out[b]!=b||far[b])continue;I a=b;D s=0;                       // the river the pond belongs to: the one that runs through it, or one whose bed it lies in
    while(river::half(q[a])<=.75*18.4615/m[a]&&rec[a]!=a&&!ocean[a]&&s<60){s+=len[a];a=rec[a];}
    D R=river::half(q[a]);if(ocean[a]||m[a]<2||R<=.75*18.4615/m[a]||s>2*R||area[b]>24*R*R)continue;D d=0;I e=a;while(d<4*R&&rec[e]!=e&&!ocean[e]){I c=rec[e];d+=len[e];e=c;}if(d<=0)continue;ok[b]=top[b]<=1.5*river::depth(q[a],max(0.,(max(w[a],bed[a])-max(w[e],bed[e]))/d));}
  for(I i=0;i<N;i++)if(out[i]>=0&&ok[out[i]]){mode[i]=0;k++;}
  return k;}
// A flood works the loose bed over its whole width as below, but tilted in bends. Stretches are half a bed width long and keep their volume. Nothing is built higher than the flood. Rock that stands higher stays.
X D bend_bed(I N,const D*xy,const D*A,const I*rec,const D*len,const I*ord,const uint8_t*ocean,const uint8_t*mode,const D*q,const I*belt,const I*m,D qmin,const D*sl,D*bed,D*sed,D*book){
  Middle M(N,xy,A,rec,len,ocean,mode,q,belt,m,qmin,bed,sl);
  vector<I> bin(N,-1);vector<D> at(N,0);I nb_=0;for(I n=0;n<N;n++){I i=ord[n];if(!M.line[i])continue;I d=M.dn[i];if(d>=0&&M.up[d]==i&&at[d]+len[i]<river::half(q[i])){bin[i]=bin[d];at[i]=at[d]+len[i];}else bin[i]=nb_++;}
  vector<std::pair<I,I>> g;vector<I> own(N,-1);
  for(I j=0;j<N;j++){I i=M.line[j]?j:belt[j];if(i<0||!M.line[i])continue;I b=i;D best=hypot(xy[2*j]-M.cx[i],xy[2*j+1]-M.cy[i]);M.walk(i,2*river::half(q[i]),[&](I c,D){D d=hypot(xy[2*j]-M.cx[c],xy[2*j+1]-M.cy[c]);if(d<best){best=d;b=c;}});own[j]=b;g.push_back({bin[b],j});}
  std::sort(g.begin(),g.end());D moved=0,bar=0;I bent=0;vector<I> k;vector<D> off;
  for(size_t a=0;a<g.size();){size_t b=a;while(b<g.size()&&g[b].first==g[a].first)b++;k.clear();off.clear();D up_=0;
    for(size_t c=a;c<b;c++){I j=g[c].second,i=own[j];D dx=xy[2*j]-M.cx[i],dy=xy[2*j+1]-M.cy[i],n=-dx*M.ty[i]+dy*M.tx[i],H=river::depth(q[i],sl[i]),t=max(-1.5*H,min(H,river::TILT*H*M.lag[i]*n));up_=max(up_,t);k.push_back(j);off.push_back(t+sl[i]*(at[i]-(dx*M.tx[i]+dy*M.ty[i]))+(M.line[j]?0.:.05));}
    a=b;if(k.size()<2)continue;if(up_>.2)bent++;bar=max(bar,up_);
    D V=0,lo=1e30,hi=-1e30;for(size_t c=0;c<k.size();c++){I j=k[c];V+=A[j]*sed[j];lo=min(lo,bed[j]-sed[j]-off[c]);hi=max(hi,bed[j]-off[c]);}
    if(V<=0)continue;
    auto vol=[&](D z){D v=0;for(size_t c=0;c<k.size();c++){I j=k[c];v+=A[j]*max(0.,z+off[c]-(bed[j]-sed[j]));}return v;};
    while(vol(hi)<V)hi+=1.;
    for(int t=0;t<60;t++){D z=.5*(lo+hi);(vol(z)<V?lo:hi)=z;}
    D z=.5*(lo+hi),got=vol(z);for(size_t c=0;c<k.size();c++){I j=k[c];D s=max(0.,z+off[c]-(bed[j]-sed[j]));if(got>0)s*=V/got;moved+=A[j]*fabs(s-sed[j])*.5;bed[j]+=s-sed[j];sed[j]=s;}
  }
  book[0]=bent;book[1]=bar;return moved;
}
// A flood works the loose bed over its whole width, so loose ground across one bed ends level, the stream line 5 cm lower. Rock that stands higher stays. Keeps the volume.
X D level_bed(I N,const D*A,const I*belt,D*bed,D*sed){
  vector<std::pair<I,I>> g;for(I j=0;j<N;j++)if(belt[j]>=0)g.push_back({belt[j],j});
  std::sort(g.begin(),g.end());D moved=0;vector<I> k;
  for(size_t a=0;a<g.size();){size_t b=a;while(b<g.size()&&g[b].first==g[a].first)b++;I i=g[a].first;
    k.clear();k.push_back(i);for(size_t c=a;c<b;c++)k.push_back(g[c].second);a=b;
    auto off=[&](I j){return j==i?0.:.05;};
    // find the level z with sum A*max(z+off-rock,0) = sum A*sed, by bisection between the lowest rock and the highest ground
    D V=0,lo=1e30,hi=-1e30;for(I j:k){V+=A[j]*sed[j];lo=min(lo,bed[j]-sed[j]-.05);hi=max(hi,bed[j]);}
    if(V<=0)continue;
    auto vol=[&](D z){D v=0;for(I j:k)v+=A[j]*max(0.,z+off(j)-(bed[j]-sed[j]));return v;};
    while(vol(hi)<V)hi+=1.;
    for(int t=0;t<60;t++){D z=.5*(lo+hi);(vol(z)<V?lo:hi)=z;}
    D z=.5*(lo+hi),got=vol(z);for(I j:k){D s=max(0.,z+off(j)-(bed[j]-sed[j]));if(got>0)s*=V/got;moved+=A[j]*fabs(s-sed[j])*.5;bed[j]+=s-sed[j];sed[j]=s;}
  }
  return moved;
}
// Waterfalls. A step steeper than 45 degrees between two points of a stream moves upstream as a step, at the speed the river rule itself gives it: dx/dt = K q^m, whatever its height.
// Debris flows move it too: their law, E = k a S^6, was fitted up to 45 degrees, where it cuts k a down and equally k a sideways. Over a steeper face the flow is in the air, so the lip is not ground down as if it were a 45 degree slope; the face goes on moving back at k a.
// The ordinary solver spreads the same step over many points. lip[i] holds the part of the link the face has already crossed. What falls goes into the next step's load below the fall.
X void fronts(I N,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*w,const D*q,const D*bed,const I*m,D qmin,D steep,uint8_t*front){
  for(I i=0;i<N;i++){I r=rec[i];front[i]=0;if(m[i]<2||ocean[i]||mode[i]!=0||r==i||q[i]<qmin)continue;D base=(ocean[r]||mode[r]==2)?max(w[r],bed[r]):bed[r];front[i]=(bed[i]-base)/len[i]>=steep;}}
X D retreat(I N,const I*rec,const D*len,const D*A,const uint8_t*ocean,const uint8_t*mode,const D*w,const D*q,const D*qc,const D*Kr,const D*Ks,D em,D dt,const I*m,D qmin,D steep,uint8_t*front,D*lip,D*bed,D*sed,D*pend,D*book,const D*debris){
  vector<vector<I>> don(N);vector<I> act;
  for(I i=0;i<N;i++){if(m[i]<2)continue;I r=rec[i];if(r!=i)don[r].push_back(i);if(front[i])act.push_back(i);else lip[i]=0;}
  auto base=[&](I i){I r=rec[i];return (ocean[r]||mode[r]==2)?max(w[r],bed[r]):bed[r];};
  auto speed=[&](I i){D H=max(bed[i]-base(i),1e-6),al=min(1.,sed[i]/H),K=al*Ks[i]+(1-al)*Kr[i];return K*pow(q[i],em)*(1-exp(-q[i]/max(1e-6,qc[i])))+(debris?debris[i]*(1+14*al):0.);};
  auto is=[&](I i){I r=rec[i];return m[i]>1&&!ocean[i]&&mode[i]==0&&r!=i&&q[i]>=qmin&&(bed[i]-base(i))/len[i]>=steep;};
  // the lip is the last point of the stream above the fall, so it wears down as that stream does, by the slope it comes in with
  D worn=0;for(I i:act){I d=-1;for(I c:don[i])if(!ocean[c]&&mode[c]==0&&(d<0||q[c]>q[d]))d=c;if(d<0||front[d])continue;D s=min(1.,max(0.,(bed[d]-bed[i])/len[d]));if(s<=0)continue;
    D f=pow(q[i],em)*(1-exp(-q[i]/max(1e-6,qc[i]))),g=(debris&&s>=.2)?debris[i]*s*s*s*s*s*s:0.,hard=Kr[i]*f*s+g,soft=Ks[i]*f*s+15*g,x=soft*dt;if(x>sed[i])x=sed[i]+hard*max(0.,dt-sed[i]/max(soft,1e-30));
    x=min(x,min(bed[d]-bed[i],.5*(bed[i]-base(i))));if(x<=0)continue;bed[i]-=x;sed[i]=max(0.,sed[i]-x);pend[ocean[rec[i]]?i:rec[i]]+=x*A[i];worn+=x*A[i];}
  D top=0;for(I i:act)top=max(top,speed(i)/len[i]*dt);
  int n=max(1,(int)ceil(min(top,1e4)));D h=dt/n,tot=0,walk=0;vector<D> to;vector<I> go;I most=act.size();
  for(int t=0;t<n&&!act.empty();t++){
    go.clear();to.clear();
    for(I i:act){D v=speed(i)*h/len[i];lip[i]+=v;walk+=v*len[i];if(lip[i]>=1){go.push_back(i);I r=rec[i],rr=rec[r];D s=0;if(!ocean[r]&&mode[r]!=2&&rr!=r)s=min(.3,max(0.,(bed[r]-base(r))/len[r]));if(front[r])s=0;to.push_back(base(i)+s*len[i]);}}  // the floor below goes on upstream at its own slope
    if(go.empty())continue;
    for(size_t k=0;k<go.size();k++){I i=go[k];D cut=bed[i]-to[k];if(cut<=0){lip[i]=0;continue;}D V=cut*A[i];I r=rec[i];pend[ocean[r]?i:r]+=V;tot+=V;sed[i]=max(0.,sed[i]-cut);bed[i]-=cut;}
    for(I i:go){D over=max(0.,lip[i]-1);lip[i]=0;for(I d:don[i])if(is(d)&&!front[d]){front[d]=2;act.push_back(d);lip[d]=min(.999,over*len[i]/len[d]);}}
    size_t k=0;for(I i:act){if(is(i)){front[i]=1;act[k++]=i;}else{front[i]=0;lip[i]=0;}}act.resize(k);
  }
  book[0]=most;book[1]=act.size();book[2]=tot;book[3]=walk;book[4]=n;book[5]=worn;
  return tot;
}
