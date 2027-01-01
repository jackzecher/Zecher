// Dry-friction redistribution of newly delivered debris on a bed + ice surface.
// Only debris in the named mobile store moves. Bed and ice are never lowered.
// The trigger is the same dry static friction as the existing scree operator.
// Updating along edges lowers gravitational potential and conserves volume.
#include <algorithm>
#include <vector>
#include <cmath>
#include <cstdint>
using namespace std;
extern "C" int equilibrate(int n,const int*p,const int*nb,const double*len,const double*area,
   const double*bed,const double*H,double*stock,double slope,double tol,double*book){
  vector<double> base(n);
  vector<int> active,next;
  vector<unsigned char> tagged(n,0);
  for(int i=0;i<n;i++){
    base[i]=bed[i]+H[i];
    if(stock[i]<0||!isfinite(base[i]))return -2;
    if(stock[i]>0)active.push_back(i);
  }
  double moved=0,loss=0;
  int sweep=0;
  while(!active.empty()&&sweep++<8192){
    sort(active.begin(),active.end(),[&](int i,int j){
      double a=base[i]+stock[i],b=base[j]+stock[j];return a>b||(a==b&&i<j);
    });
    next.clear();
    auto tag=[&](int i){if(!tagged[i]&&stock[i]>0){tagged[i]=1;next.push_back(i);}};
    for(int i:active){
      if(stock[i]<=0)continue;
      double best=0,over=0,drop=0;
      int j=-1;
      for(int k=p[i];k<p[i+1];k++){
        int v=nb[k];
        double dh=base[i]+stock[i]-base[v]-stock[v],dz=dh-slope*len[k];
        if(dz>tol&&dz/len[k]>best){j=v;best=dz/len[k];drop=dh;over=dz;}
      }
      if(j<0)continue;
      double inv=1./area[i]+1./area[j];
      double avail=stock[i]*area[i],volume=min(avail,over/inv);
      stock[i]=volume>=avail?0.:stock[i]-volume/area[i];
      stock[j]+=volume/area[j];moved+=volume;
      loss+=volume*(drop-.5*inv*volume);
      tag(i);tag(j);
      // Neighbours of the lowered source may have become mobile.
      for(int k=p[i];k<p[i+1];k++)tag(nb[k]);
    }
    for(int i:next)tagged[i]=0;
    active.swap(next);
  }
  book[0]=moved;book[1]=loss;
  return active.empty()?sweep:-1;
}
