// Rivers between finer points. Private test rules, used only where points are closer than 20 m (m > 1).
namespace river {
const D YEAR=3.156e7, HALF=.5*4.*7.0710678118654755;   // half of 4 m per root of the flood flow, and the flood is 50 times the mean: the width the engine already assumes when it asks which stones a stream can move
inline D half(D q){return HALF*std::sqrt(q/YEAR);}
// flood depth over that width (Manning 0.043, as the engine's flood rule)
inline D depth(D q,D s){D Q=50.*q/YEAR;return std::pow(.043*Q/(2.*half(q)*std::sqrt(max(s,.00025))),.6);}
}
// The bed a river needs. Every point within half the flood width of the stream line, and lower than the flood, belongs to the bed: belt[j] = the nearest stream point (-1 elsewhere).
X I belts(I N,const I*p,const I*nb,const D*xy,const D*L,const I*rec,const D*len,const uint8_t*ocean,const uint8_t*mode,const D*q,const D*bed,const I*m,D qmin,I*belt){
  for(I i=0;i<N;i++)belt[i]=-1;
  vector<I> line;for(I i=0;i<N;i++)if(m[i]>1&&!ocean[i]&&mode[i]==0&&rec[i]!=i&&q[i]>=qmin&&river::half(q[i])>.75*18.4615/m[i])line.push_back(i);
  std::sort(line.begin(),line.end(),[&](I a,I b){return q[a]!=q[b]?q[a]>q[b]:a<b;});
  vector<D> best(N,1e30);vector<I> seen(N,-1),todo;vector<uint8_t> big(N,0);
  // a stream point that stands inside the bed of a river at least twice its size is part of that river; larger rivers come first
  I n=0;
  for(I i:line){
    if(belt[i]>=0&&q[belt[i]]>=2.*q[i])continue;
    D R=river::half(q[i]),s=max(0.,(bed[i]-bed[rec[i]])/len[i]),top=bed[i]+river::depth(q[i],s);
    todo.clear();todo.push_back(i);seen[i]=i;
    for(size_t k=0;k<todo.size();k++){I a=todo[k];for(I e=p[a];e<p[a+1];e++){I j=nb[e];if(seen[j]==i)continue;seen[j]=i;
      D d=std::hypot(xy[2*j]-xy[2*i],xy[2*j+1]-xy[2*i+1]);if(d>R||m[j]<2||ocean[j]||mode[j]!=0||bed[j]>top)continue;
      todo.push_back(j);if(q[j]>.5*q[i])continue;             // the stream line itself
      if(belt[j]>=0&&q[belt[j]]>=2.*q[i])continue;
      if(belt[j]<0||d<best[j]||q[i]>=2.*q[belt[j]]){if(belt[j]<0)n++;belt[j]=i;best[j]=d;}}}
  }
  for(I i=0;i<N;i++)if(belt[i]>=0&&belt[belt[i]]>=0){I t=belt[i];for(int h=0;h<20&&belt[t]>=0;h++)t=belt[t];belt[i]=t==i?-1:t;}
  return n;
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
