// The creep step with the same sums in the same order, leaving out points where nothing can move, shared between threads.
X void creep_now(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*Dc,D Sc,D dt,int subf,const I*m,D*bed,D*sed,int threads){
  // points that can change: finer points, or their neighbours, unless they and all their neighbours are switched off (sea, ice)
  vector<I> act;vector<I> id(N,-1);for(I i=0;i<N;i++){bool a=m[i]>1,on=!skip[i];for(I k=p[i];k<p[i+1]&&!(a&&on);k++){a=a||m[nb[k]]>1;on=on||!skip[nb[k]];}if(a&&on){id[i]=act.size();act.push_back(i);}}
  I n=act.size();if(!n)return;const D h=dt/subf;
  // the same numbers packed side by side, so the processor does not wait for memory
  vector<I> q(n+1,0),ring;for(I a=0;a<n;a++){I i=act[a];for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;q[a+1]++;if(id[j]<0){id[j]=-2;ring.push_back(j);}}}
  I r0=n;for(I j:ring)id[j]=r0++;for(I a=0;a<n;a++)q[a+1]+=q[a];
  I nn=r0;vector<I> J(q[n]);vector<D> iL(q[n]),w(q[n]),z(nn),s(nn),ar(nn),dc(nn),out(nn,0.),lim(nn,0.),dh(n);vector<uint8_t> off(nn);
  auto put=[&](I a,I i){z[a]=bed[i];s[a]=sed[i];ar[a]=A[i];dc[a]=Dc[i];off[a]=skip[i];};for(I a=0;a<n;a++)put(a,act[a]);for(size_t u=0;u<ring.size();u++)put(n+u,ring[u]);
  for(I a=0;a<n;a++){I i=act[a],e=q[a];for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;J[e]=id[j];iL[e]=L[k];w[e]=fw[k];e++;}}
  #pragma omp parallel num_threads(threads)
  for(int t=0;t<subf;t++){
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){D o=0;if(!off[a])for(I k=q[a];k<q[a+1];k++){D g=(z[a]-z[J[k]])/iL[k];if(g>0){D r=min(g/Sc,.97);o+=dc[a]*g/(1-r*r)*w[k]*h;}}out[a]=o;}
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){D v=0;for(I k=q[a];k<q[a+1];k++){I b=J[k],c=z[a]>z[b]?a:b;if(off[c])continue;D g=fabs(z[a]-z[b])/iL[k],r=min(g/Sc,.97),f=dc[c]*g/(1-r*r)*w[k]*h;
        D have=s[c]*ar[c]*.5;if(out[c]>have)f*=have/out[c];
        f=min(f,fabs(z[a]-z[b])*ar[a]*ar[b]/(ar[a]+ar[b])/6.);v+=c==a?-f:f;}dh[a]=v/ar[a];}
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){z[a]+=dh[a];s[a]=max(0.,s[a]+dh[a]);}
  }
  for(I a=0;a<n;a++){bed[act[a]]=z[a];sed[act[a]]=s[a];}
}

// The first half is the engine's own: new soil, then the ordinary points.
X void creep_mix_now(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*prod,const D*Dc,D Sc,D dt,int sub,int subf,const I*m,D*bed,D*sed,int threads){
  vector<D> dh(N); D h=dt/sub;
  for(I i=0;i<N;i++)if(!skip[i])sed[i]+=0.45*log1p(prod[i]*dt*exp(-sed[i]/0.45)/0.45);
  for(int t=0;t<sub;t++){
    vector<D> outf(N,0);
    for(I i=0;i<N;i++){ if(skip[i])continue; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;D g=(bed[i]-bed[j])/L[k];if(g>0){D r=min(g/Sc,.97);outf[i]+=Dc[i]*g/(1-r*r)*fw[k]*h;}}}
    for(I i=0;i<N;i++){D s=0; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;I d=bed[i]>bed[j]?i:j;if(skip[d])continue;D g=fabs(bed[i]-bed[j])/L[k];D r=min(g/Sc,.97);D f=Dc[d]*g/(1-r*r)*fw[k]*h;
        D have=sed[d]*A[d]*.5; if(outf[d]>have)f*=have/outf[d]; s+=(d==i)?-f:f;} dh[i]=s/A[i];}
    for(I i=0;i<N;i++){bed[i]+=dh[i];sed[i]=max(0.,sed[i]+dh[i]);}
  }
  creep_now(N,p,nb,L,fw,A,skip,Dc,Sc,dt,subf,m,bed,sed,threads);
}
