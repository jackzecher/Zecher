// C9. Ordinary-node solve in metres cut, with zero-export and material policies.
// Inserted after the discharge factor P and the settling geometry are defined.
  constexpr int budget=C9_LIMIT, warm=8;
  constexpr uint8_t loose=0, hard=1, starved=2;
  vector<D> Q(N), oldGap, oldFree, margin(N);
  int pass=0,chg=0;
  if(!(dt>0 && Kt>0))return -2;
  for(I i=0;i<N;++i)if(!ocean[i] && !mode[i]){
    if(!(Kr[i]>0 && Ks[i]>0 && sed[i]>=0 && A[i]>0 && len[i]>0 && q[i]>0))return -2;
  }
  // For a fixed policy, the sweep provides the target solution, including its
  // constraint violations. Cover gap and free flux are continuous across pivots.
  auto rate=[&](I i){return A[i]/dt;};
  auto fixed=[&](I i){return ocean[i] || mode[i]==2;};
  auto drop=[&](I i,I r){return bed[i]-(fixed(r)?w[r]:bed[r]);};
  auto crossing=[](D start,D end){
    D pos=max(0.,start);
    return pos/(pos-end);
  };
  for(;pass<budget;++pass){
    const bool path=pass>=warm;
    if(pass==warm){
      std::fill(rock.begin(),rock.end(),loose);
      oldGap.resize(N); oldFree.resize(N);
      // Force zero initial cuts on ordinary nodes. Flux is the routed load.
      for(I k=N-1;k>=0;--k){
        I i=ord[k]; if(ocean[i])continue;
        D f=Q[i]+extra[i];
        if(mode[i]==1)f+=gl[i]*rate(i);
        else if(mode[i]==2){
          if(outlet[i]!=i){Q[outlet[i]]+=f;continue;}
          f-=settle(i,f);
        }else{oldGap[i]=-sed[i];oldFree[i]=f/rate(i);}
        Q[rec[i]]+=f;
      }
      std::fill(Q.begin(),Q.end(),0.);
    }
    std::fill(a.begin(),a.end(),0.);std::fill(b.begin(),b.end(),0.);
    for(I k=N-1;k>=0;--k){
      I i=ord[k]; if(ocean[i])continue;
      I r=rec[i]; D sa=a[i]+extra[i],sb=b[i];
      if(mode[i]==1){
        c0[i]=gl[i];c1[i]=0;
        if(!ocean[r])a[r]+=sa+(sb+rate(i))*gl[i];
        continue;
      }
      if(mode[i]==2){
        c0[i]=c1[i]=0;
        if(outlet[i]!=i)a[outlet[i]]+=sa;
        else if(!ocean[r])a[r]+=sa-settle(i,sa);
        continue;
      }
      // I(d) = sa + sb*d, F(d) = sa + (sb + A/T)*d.
      D fac=sb+rate(i);
      if(rock[i]==starved){
        c0[i]=-sa/fac;c1[i]=0;
        continue; // exact zero outgoing flux
      }
      D cost=rock[i]==hard?Kr[i]:Ks[i],it=1./(Kt*q[i]);
      D inv=1./(dt*cost),offset=rock[i]==hard?sed[i]*(inv-1./(dt*Ks[i])):0.;
      D denom=P[i]+inv+fac*it;
      c0[i]=(P[i]*drop(i,r)+offset-sa*it)/denom;
      c1[i]=P[i]/denom;
      if(!ocean[r]){
        a[r]+=sa+fac*c0[i];
        if(!fixed(r))b[r]+=fac*c1[i];
      }
    }
    D fraction=1.;
    chg=0;
    auto change=[&](I i,D &at)->uint8_t{
      D d=h1[i],gap=d-sed[i],f=margin[i];
      D tol=2.e-13*(1.+std::abs(d)+sed[i]);
      if(rock[i]==starved){
        if(f>tol){if(path)at=crossing(-oldFree[i],-f);return loose;}
      }else if(rock[i]==hard){
        if(gap < -tol){if(path)at=crossing(oldGap[i],gap);return loose;}
      }else{
        bool need=gap>tol,dry=f < -tol;
        if(need || dry){
          D soil=need && path?crossing(-oldGap[i],-gap):2.;
          D base=dry && path?crossing(oldFree[i],f):2.;
          at=min(soil,base);
          return need && soil<=base?hard:starved;
        }
      }
      return rock[i];
    };
    for(I k=0;k<N;++k){
      I i=ord[k];if(ocean[i]){h1[i]=0;continue;}
      I r=rec[i];
      D d=h1[i]=c0[i]+c1[i]*h1[r];
      if(mode[i])continue;
      // On a blocked column the signed margin is -R*T*Ks. Otherwise it
      // is F*T/A. Both measure metres and vanish at a common contact.
      D f=margin[i]=rock[i]==starved
              ? P[i]*(drop(i,r)+h1[r]-d)*(dt*Ks[i])-d
              : (a[i]+extra[i]+(b[i]+rate(i))*d)/rate(i);
      if(!std::isfinite(d)||!std::isfinite(f))return -3;
      D at=1.;uint8_t next=change(i,at);
      if(next!=rock[i]){
        if(path)fraction=min(fraction,at);
        else rock[i]=next;
        ++chg;
      }
    }
    if(!chg)break;
    if(path){
      // Move to the earliest interface. Ties at the same path position
      // may still cycle. A hard limit aborts the call before any writes.
      for(I i=0;i<N;++i)if(!ocean[i]&&!mode[i]){
        D at=2.;uint8_t next=change(i,at);
        D gap=h1[i]-sed[i];
        oldGap[i]+=fraction*(gap-oldGap[i]);
        oldFree[i]+=fraction*(margin[i]-oldFree[i]);
        if(next!=rock[i] && at<=fraction){
          if(next==starved || rock[i]==starved)oldFree[i]=0.;
          else oldGap[i]=0.;
          rock[i]=next;
        }
      }
    }
  }
  if(pass==budget)return -1;

