  // One-call, serial cache. S changes on every rebuild, geometry does not.
  // Unlike a flood-fill over coordinates alone, preserve the stock BFS order,
  // radial cutoff and 220-member expansion limit even on irregular meshes.
  struct Patch {
    vector<I> ids;
    vector<D> weight;
    struct Link { I node; D length; };
    vector<Link> links;
    D total=0;
  };
  vector<Patch> patches;
  vector<I> slot(N,-1), tag(N,-1);
  auto geometry=[&](I i)->const Patch& {
    if(slot[i]>=0) return patches[slot[i]];
    slot[i]=patches.size();
    patches.emplace_back();
    Patch& row=patches.back();
    row.ids.reserve(128);
    row.weight.reserve(128);
    row.links.reserve(32);
    row.ids.push_back(i);
    row.weight.push_back(0.);
    tag[i]=i;
    for(size_t h=0;h<row.ids.size() && row.ids.size()<220;h++){
      I u=row.ids[h];
      for(I k=p[u];k<p[u+1];k++){
        I j=nb[k];
        if(tag[j]==i) continue;
        D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];
        if(dx*dx+dy*dy>R*R) continue;
        tag[j]=i;
        row.ids.push_back(j);
        D ws=A[j]*exp(-(dx*dx+dy*dy)/(8*pitch*pitch));
        row.weight.push_back(ws);
        row.total+=ws;
        D l=hypot(dx,dy);
        if(l<=2.6*pitch)row.links.push_back({j,l});
      }
    }
    return row;
  };

  // The active list stores the original order and one target per possible hop
  // count. Water availability and the random draw still change at each transfer.
  struct Transport { I node; D want; I dest[H]; };
  vector<Transport> active;
  vector<I> landing, epoch;
  auto build=[&](){
    for(I i:S)pos[i]=-1;
    S.clear();
    for(I i:cand)if(wet[i]&&L[p[i]]<3*pitch){
      bool e=false;
      for(I k=p[i];k<p[i+1]&&!e;k++)e=!wet[nb[k]];
      if(e){pos[i]=S.size();S.push_back(i);}
    }
    nx.assign(S.size(),-1);
    Q.assign(S.size(),0.);
    nrm.assign(2*S.size(),0.);
    for(I a=0;a<(I)S.size();a++){
      I i=S[a];
      const Patch& row=geometry(i);
      D gx=0,gy=0,sl=0,sa=row.total;
      for(size_t h=1;h<row.ids.size();h++){
        I j=row.ids[h];
        D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];
        D s=wet[j]?1:-1;
        gx+=s*A[j]*dx;
        gy+=s*A[j]*dy;
        if(!wet[j])sl+=row.weight[h];
      }
      fr[i]=sl/max(sa,1.);
      D g=hypot(gx,gy);
      if(g<=0)continue;
      gx/=g; gy/=g; nrm[2*a]=gx; nrm[2*a+1]=gy;
      D tx=-gy,ty=gx;
      D q=-(gx*(txx[i]*tx+txy[i]*ty)+gy*(txy[i]*tx+tyy[i]*ty));
      if(q<0){tx=-tx;ty=-ty;q=-q;}
      Q[a]=Kl*q;
      D best=-1;
      for(const auto& link:row.links){
        I j=link.node;
        if(pos[j]<0)continue;
        D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1],l=link.length;
        D c=(dx*tx+dy*ty)/l;
        if(c<.35)continue;
        D v=c/(.6+l/pitch);
        if(v>best){best=v;nx[a]=pos[j];}
      }
    }
    active.clear();
    for(I a=0;a<(I)S.size();a++){
      I i=S[a];
      if(nx[a]<0||Q[a]<=0||fr[i]<.2)continue;
      Transport cell;
      cell.node=i;
      cell.want=Q[a]*dts/(.5*(H+1)*1.);
      I b=a;
      for(int k=0;k<H;k++){
        if(nx[b]>=0&&(!k||fr[S[b]]>=.24)) b=nx[b];
        cell.dest[k]=S[b];
      }
      active.push_back(cell);
    }
    landing.resize(S.size());
    epoch.assign(S.size(),-1);
  };
