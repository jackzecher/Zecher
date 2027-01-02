// Soil creep on the finer points with far fewer evaluations: the same rule, limits and caps as the engine's small step, combined by a second order Runge-Kutta-Legendre scheme
// (Meyer, Balsara and Aslam 2014), which stays stable over (s*s+s-2)/4 small steps with s evaluations.
X int creep_rkl(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*Dc,D Sc,D dt,int subf,const I*m,D*bed,D*sed,int threads,D*book){
  vector<I> act;vector<I> id(N,-1);for(I i=0;i<N;i++){bool a=m[i]>1,on=!skip[i];for(I k=p[i];k<p[i+1]&&!(a&&on);k++){a=a||m[nb[k]]>1;on=on||!skip[nb[k]];}if(a&&on){id[i]=act.size();act.push_back(i);}}
  I n=act.size();if(!n)return 0;const D h=dt/subf;
  vector<I> q(n+1,0),ring;for(I a=0;a<n;a++){I i=act[a];for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;q[a+1]++;if(id[j]<0){id[j]=-2;ring.push_back(j);}}}
  I r0=n;for(I j:ring)id[j]=r0++;for(I a=0;a<n;a++)q[a+1]+=q[a];
  I nn=r0;vector<I> J(q[n]);vector<D> iL(q[n]),w(q[n]),rock(nn),ar(nn),dc(nn),out(nn,0.);vector<uint8_t> off(nn);
  vector<D> Y0(nn),Y1(nn),Y2(nn),M0(n),M(n);
  auto put=[&](I a,I i){Y0[a]=bed[i];rock[a]=bed[i]-sed[i];ar[a]=A[i];dc[a]=Dc[i];off[a]=skip[i];};for(I a=0;a<n;a++)put(a,act[a]);for(size_t u=0;u<ring.size();u++)put(n+u,ring[u]);
  for(I a=0;a<n;a++){I i=act[a],e=q[a];for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]<2&&m[j]<2)continue;J[e]=id[j];iL[e]=1./L[k];w[e]=fw[k];e++;}}
  const D iS=1./Sc;
  auto rate=[&](const vector<D>&z,vector<D>&dh){                          // the engine's own small step, as a change of height
    #pragma omp parallel num_threads(threads)
    {
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){D o=0;if(!off[a])for(I k=q[a];k<q[a+1];k++){D g=(z[a]-z[J[k]])*iL[k];if(g>0){D r=min(g*iS,.97);o+=dc[a]*g/(1-r*r)*w[k]*h;}}out[a]=o;}
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){D v=0;for(I k=q[a];k<q[a+1];k++){I b=J[k],c=z[a]>z[b]?a:b;if(off[c])continue;D g=fabs(z[a]-z[b])*iL[k],r=min(g*iS,.97),f=dc[c]*g/(1-r*r)*w[k]*h;
        D have=max(0.,z[c]-rock[c])*ar[c]*.5;if(out[c]>have)f*=have/out[c];
        f=min(f,fabs(z[a]-z[b])*ar[a]*ar[b]/(ar[a]+ar[b])/6.);v+=c==a?-f:f;}dh[a]=v/ar[a];}
    }};
  int s=3;while((s*s+s-2)/4.<subf)s+=2;
  const D w1=4./(s*s+s-2.);auto b=[&](int j){return j<2?1./3.:(j*j+j-2.)/(2.*j*(j+1.));};
  Y1=Y0;Y2=Y0;rate(Y0,M0);{D c=b(1)*w1*subf;for(I a=0;a<n;a++)Y1[a]=Y0[a]+c*M0[a];}
  for(int j=2;j<=s;j++){
    D mu=(2.*j-1)/j*b(j)/b(j-1),nu=-(j-1.)/j*b(j)/b(j-2),mt=mu*w1*subf,gt=-(1-b(j-1))*mt;rate(Y1,M);
    #pragma omp parallel for num_threads(threads) schedule(static)
    for(I a=0;a<n;a++)Y2[a]=mu*Y1[a]+nu*Y2[a]+(1-mu-nu)*Y0[a]+mt*M[a]+gt*M0[a];
    std::swap(Y1,Y2);}
  D bad=0,low=0;I few=0;for(I a=0;a<n;a++){D x=Y1[a]-rock[a];if(x<0){bad-=x*ar[a];low=min(low,x);few++;x=0;}bed[act[a]]=rock[a]+x;sed[act[a]]=x;}
  book[0]=s;book[1]=bad;book[2]=low;book[3]=few;book[4]=n;return s;
}
X int creep_mix_rkl(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,const uint8_t*skip,const D*prod,const D*Dc,D Sc,D dt,int sub,int subf,const I*m,D*bed,D*sed,int threads,D*book){
  vector<I> none(N,1);creep_mix_now(N,p,nb,L,fw,A,skip,prod,Dc,Sc,dt,0,1,none.data(),bed,sed,1);        // new soil only
  vector<D> dh(N),outf(N);D h=dt/sub;
  for(int t=0;t<sub;t++){                                                                                // ordinary points, as in the engine
    for(I i=0;i<N;i++){outf[i]=0;if(skip[i])continue; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;D g=(bed[i]-bed[j])/L[k];if(g>0){D r=min(g/Sc,.97);outf[i]+=Dc[i]*g/(1-r*r)*fw[k]*h;}}}
    for(I i=0;i<N;i++){D s=0; for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(m[i]>1||m[j]>1)continue;I d=bed[i]>bed[j]?i:j;if(skip[d])continue;D g=fabs(bed[i]-bed[j])/L[k];D r=min(g/Sc,.97);D f=Dc[d]*g/(1-r*r)*fw[k]*h;
        D have=sed[d]*A[d]*.5; if(outf[d]>have)f*=have/outf[d]; s+=(d==i)?-f:f;} dh[i]=s/A[i];}
    for(I i=0;i<N;i++){bed[i]+=dh[i];sed[i]=max(0.,sed[i]+dh[i]);}
  }
  return creep_rkl(N,p,nb,L,fw,A,skip,Dc,Sc,dt,subf,m,bed,sed,threads,book);
}
