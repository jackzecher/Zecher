  auto put=[&](I j,D v){
    // Only the initial 3-hop search is static while wet[] is unchanged.
    // Every wet/dry change increments flips. Wash is followed by build(),
    // which invalidates the entire cache, including any old pos[] mapping.
    const I index=pos[j];
    if(epoch[index]!=flips){
      for(int t=0;t<3;t++){
        I b=-1;
        D f=fr[j]+.02;
        for(I k=p[j];k<p[j+1];k++){
          I c=nb[k];
          if(wet[c]&&pos[c]>=0&&fr[c]>f){f=fr[c];b=c;}
        }
        if(b<0)break;
        j=b;
      }
      landing[index]=j;
      epoch[index]=flips;
    } else j=landing[index];
