// What a stream can still take up from its bed after the river step, as a rate at the height it left the bed (e0, m a year, may be negative) and how much more for each metre the bed is raised (a, 1 a year).
// Used while soil creeps in, so that the stream keeps working through the whole step instead of once at its start.
X void spare(I N,const I*ord,const I*rec,const D*len,const D*A,const uint8_t*ocean,const uint8_t*mode,const D*w,const D*q,const D*qc,const D*Ks,D Kt,D em,D dt,const I*m,const D*src,const D*took,const D*kd,const D*more,const D*tookd,const D*bed,D*e0,D*a){
  vector<D> f(src,src+N);
  for(I n=N-1;n>=0;n--){I i=ord[n],r=rec[i];f[i]=max(0.,f[i]);if(!ocean[i]&&r!=i)f[r]+=f[i];}
  for(I i=0;i<N;i++){e0[i]=a[i]=0;I r=rec[i];if(m[i]<2||ocean[i]||mode[i]!=0||r==i||q[i]<1.)continue;D base=(ocean[r]||mode[r]==2)?max(w[r],bed[r]):bed[r],s=max(0.,(bed[i]-base)/len[i]);
    D P=pow(q[i],em)*(1-exp(-q[i]/max(1e-6,qc[i])));a[i]=Ks[i]*P/len[i];e0[i]=Ks[i]*(P*s-f[i]/(Kt*q[i]))-took[i]/dt;
    if(s>=.2&&kd[i]>0){D t=min(1.,s),e=15*more[i]*kd[i]*t*t*t*t*t*t-tookd[i]/dt;if(e>0)e0[i]+=e;}}
}
X D clear_beds(I N,const I*ord,const I*rec,const D*A,D dt,const D*ref,const D*e0,const D*a,D*carried,D*bed,D*sed){ // what slid in from loose banks, with the time the stream has left; from the mouth up
  D t=0;for(I n=0;n<N;n++){I i=ord[n],r=rec[i];if(a[i]<=0&&e0[i]<=0)continue;D up=bed[i]-ref[i];if(up<=0||sed[i]<=0)continue;D ur=max(0.,bed[r]-ref[r]),x=(dt*e0[i]-carried[i]/A[i]+dt*a[i]*(up-ur))/(1+dt*a[i]);x=max(0.,min(x,min(up,sed[i])));bed[i]-=x;sed[i]-=x;carried[i]+=x*A[i];t+=x*A[i];}return t;}

// Debris is laid on the finer points: V m3 on each 20 m point, lowest ground first, under a top that follows the surface T of the 20 m points.
X D lay_debris(I n2,const I*mp,const I*mb,const D*A,const D*T,const D*V,D*bed,D*sed){
  D put=0;
#pragma omp parallel for schedule(dynamic,256) reduction(+:put)
  for(I c=0;c<n2;c++){if(V[c]<=0)continue;I a=mp[c],n=mp[c+1]-a;if(n<=0)continue;
    if(n==1){I j=mb[a];D t=V[c]/A[j];bed[j]+=t;sed[j]+=t;put+=V[c];continue;}
    vector<std::pair<D,I>> h(n);for(I k=0;k<n;k++){I j=mb[a+k];h[k]={T[j]-bed[j],j};}
    std::sort(h.begin(),h.end(),[](const std::pair<D,I>&x,const std::pair<D,I>&y){return x.first>y.first||(x.first==y.first&&x.second<y.second);});
    D sa=0,sh=0,cc=0;for(I k=0;k<n;k++){D ar=A[h[k].second];sa+=ar;sh+=ar*h[k].first;cc=(V[c]-sh)/sa;if(k+1==n||h[k+1].first+cc<=0)break;}
    for(auto&q:h){D t=q.first+cc;if(t<=0)break;bed[q.second]+=t;sed[q.second]+=t;put+=t*A[q.second];}}
  return put;}
