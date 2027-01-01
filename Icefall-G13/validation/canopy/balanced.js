  // All dimensions are in fractions of instance height. Each leaf mass grows
  // from a stem or twig endpoint. The basal segment stays at the plant anchor.
  const R=rnd(seed),v=[],ix=[],TAU=Math.PI*2;
  const add=(a,b,t=1)=>a.map((x,i)=>x+t*b[i]), minus=(a,b)=>add(a,b,-1);
  const unit=a=>a.map(x=>x/Math.hypot(...a));
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const radial=(a,r,z)=>[r*Math.cos(a),r*Math.sin(a),z];
  const join=(b,n)=>{for(let i=0;i<n;i++){
    const p=b+i,q=b+(i+1)%n;
    ix.push(p,q,p+n,q,q+n,p+n);
  }};
  function wood(path,rr,n){
    const b=v.length/7;
    const lift=unit(minus(path[path.length-1],path[0]));
    const ref=Math.abs(lift[0])<.78?[1,0,0]:[0,1,0];
    let frame=unit(cross(lift,ref));
    path.forEach((p,k)=>{
      const up=unit(minus(path[Math.min(path.length-1,k+1)],path[Math.max(0,k-1)]));
      const left=unit(cross(up,frame));
      frame=cross(left,up);
      for(let i=0;i<n;i++){
        const a=TAU*i/n, dir=add(frame.map(x=>x*Math.cos(a)),left,Math.sin(a));
        const r=rr[k]*(k===1&&n===7?(i%2?1.24:.91):1);
        v.push(...add(p,dir,r),...unit(add(dir,up,.035)),0);
      }
      if(k)join(b+(k-1)*n,n);
    });
  }
  // Staggered irregular rings avoid the latitude seams of stacked spheres.
  function tuft(center,turn,r,w,h,detail){
    const b=v.length/7,n=detail?6:4,c=Math.cos(turn),s=Math.sin(turn);
    const rotate=([x,y,z])=>[x*c-y*s,x*s+y*c,z];
    const put=([x,y,z])=>{
      const gain=detail?.82+.34*R():1;
      const off=rotate([x*r*gain+.26*r*z,y*w*gain,h*z*gain]);
      const norm=unit(add(rotate([x*h/r,y*h/w,z]),[center[0],center[1],.16]));
      v.push(...add(center,off),...norm,.27+.67*center[2]+.16*z);
    };
    if(detail){
      for(let k=0;k<2;k++)for(let i=0;i<n;i++){
        put(radial(TAU*(i+.50*k)/n,k?.89:.96,k?.44:-.36));
      }
      join(b,n);
    }else for(let i=0;i<n;i++)put(radial(TAU*i/n,1,0));
    const top=v.length/7,m=b+(detail?n:0);
    put([0,0,1]);put([0,0,-1]);
    for(let i=0;i<n;i++){
      const j=(i+1)%n;
      ix.push(m+i,m+j,top,b+j,b+i,top+1);
    }
  }
  if(!sub){
    wood([[0,0,-.06],[.012,.012,.76]],[.024,.006],4);
    // One continuous off-axis shell for the distance mesh. Three overlapping
    // crowns would spend the same budget on mostly hidden interior faces.
    const b=v.length/7,n=8;
    for(let j=0;j<2;j++){
      const z=[.444,.797][j],radius=[.272,.235][j];
      const middle=radial(2.4*j,.042,z);
      for(let i=0;i<n;i++){
        const a=TAU*(i+.46*j)/n,r=radius*(.88+.26*R());
        const p=add(middle,radial(a,r,(R()-.5)*.102));
        v.push(...p,...unit(radial(a,1,[-.38,.55][j])),.26+.74*p[2]);
      }
      if(j)join(b+(j-1)*n,n);
    }
    const top=v.length/7;
    v.push(.04,-.018,1,0,0,1,1.07,0,0,.275,0,0,-1,.315);
    for(let i=0;i<n;i++){
      const j=(i+1)%n;
      ix.push(top-n+i,top-n+j,top,b+j,b+i,top+1);
    }
  }else{
    const trunk=[[0,0,-.06],[0,0,0],[0,0,.105]];
    const lean=radial(TAU*R(),.012+.033*R(),0);
    for(const z of [.27,.43,.59,.735,.855]){
      trunk.push(add(radial(TAU*R(),.004+.014*R(),z),lean,z));
    }
    wood(trunk,[.03,.029,.019,.015,.011,.008,.005,.002],7);
    const phase=TAU*R();
    for(let i=0;i<7;i++){
      const t=i/6,a=phase+i*2.4+.47*(R()-.5);
      const along=.06+3.16*t+.25*R(),k=3+Math.floor(along);
      const origin=add(trunk[k],minus(trunk[k+1],trunk[k]),along%1);
      const reach=(.155+.065*R())*(1-.49*t*t);
      const rise=(.119+.124*R())*(1-.39*t);
      const elbow=add(origin,radial(a+.25*(R()-.5),reach*.57,rise*.36));
      const tip=add(origin,radial(a,reach,rise));
      const fork=a+(R()<.5?1:-1)*(.88+.61*R());
      const spur=add(elbow,radial(fork,reach*.52,.062+.055*R()));
      wood([origin,elbow,tip],[.009-.004*t,.005-.002*t,.0018],4);
      wood([elbow,spur],[.0038,.0012],3);
      const size=(.12+.043*R())*(1-.18*t);
      tuft(tip,a,1.12*size,size,.84*size,true);
      tuft(spur,fork,.94*size,.85*size,.71*size,true);
      if(i%2===0 || i===3)tuft(elbow,a,.064,.077,.072,false);
    }
    tuft(trunk[7],phase,.128,.135,.147,true);
    tuft(trunk[6],phase+2,.152,.157,.129,true);
  }
