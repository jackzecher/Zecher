"""An experimental continuation between adjacent incision laws. Never mutates saved histories."""
from sheetbuild import change

def patch(source):
    src=change(source,'  for(pass=0;pass<budget;pass++){',r'''
  // flip = -1 for a local pivot after ten ordinary full updates.
  // All tributaries in a terrestrial tree share one step fraction.
  bool pivot=flip==-1;
  vector<I> root,hit,dir;
  vector<D> x,step,edge;
  if(pivot){
    root.resize(N);hit.resize(N);dir.resize(N);x.resize(N);step.resize(N);edge.resize(N);
    for(I n=0;n<N;n++){
      I i=ord[n],r=rec[i];
      root[i]=ocean[i]||ocean[r]?i:root[r];
    }
  }
  for(pass=0;pass<budget;pass++){
    const bool walk=pivot && pass>=10;
    if(walk){
      std::fill(hit.begin(),hit.end(),-1);
      std::fill(step.begin(),step.end(),1.);
    }''')
    src=change(src,'if(pass<flip)','if(pivot||pass<flip)')
    src=change(src,'        I target=first[i];',r'''
        if(walk){
          I j=layer[i],group=root[i];
          D lo=!rock[i]?-INFINITY:sed[i]+(j==first[i]?0.:height[i]-base[j+1]);
          D hi=!rock[i]?sed[i]:(j<0?INFINITY:sed[i]+(height[i]-base[j]));
          if(hi<=lo||!std::isfinite(cut))return -13;
          if(pass==10){
            const D pad=min(.001,(hi-lo)/4.);
            x[i]=max(lo+pad,min(hi-pad,cut));
          }
          x[i]=max(lo,min(hi,x[i]));
          if(cut>hi || cut<lo){
            D stop=cut>hi?hi:lo;
            D t=(stop-x[i])/(cut-x[i]);
            if(!(t>=0.&&t<=1.))return -14;
            if(hit[group]<0||t<step[group]){
              step[group]=t;hit[group]=i;edge[group]=stop;dir[group]=cut>hi?1:-1;
            }
          }
          continue;
        }
        I target=first[i];''')
    src=change(src,'    changes[pass]=chg;',r'''
    if(walk){
      for(I k=0;k<N;++k){
        I i=ord[k];
        if(ocean[i]||mode[i]!=0)continue;
        I g=root[i];
        if(hit[g]<0)continue;
        if(i!=hit[g]){x[i]+=step[g]*(bed[i]-h1[i]-x[i]);continue;}
        x[i]=edge[g];++chg;
        if(!rock[i]){rock[i]=1;layer[i]=first[i];}
        else if(dir[g]<0&&layer[i]==first[i])rock[i]=0;
        else{
          layer[i]-=dir[g];report[0]++;
          if(layer[i]<0||layer[i]>first[i])return -15;
        }
      }
    }
    changes[pass]=chg;''')
    return src
