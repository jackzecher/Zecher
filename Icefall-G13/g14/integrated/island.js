'use strict';
const $=id=>document.getElementById(id), all=q=>Array.from(document.querySelectorAll(q));
const M=JSON.parse($('index').textContent), D={}, V=$('view'), C=$('marks'), ctx=C.getContext('2d');
const PI=Math.PI, rad=PI/180, clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
let gl,program,modern,scene,frame=-1,current=-1,selected=-1,dirty=false,ratio=1,w,h,sz;
let mode='land',layer=0,east=false,network=false,homeSpan=22000,sitePin=false;
let groups,labels,path=[],station=0,distances=[],route,basins,mainBasins,orderHead,prev,playing,tipTimer;
const cam={x:0,y:0,z:0,span:23000,yaw:0,elev:53};
const number=(x,n=0)=>(Math.abs(x)<.5*10**-n?0:Number(x)).toLocaleString('en-US',{maximumFractionDigits:n,minimumFractionDigits:n});
const lengthText=v=>v<1000?number(v,1)+' m':number(v/1000,2)+' km';
const flowText=v=>v<.001?number(v*1000,3)+' L/s':v<1?number(v*1000,1)+' L/s':number(v,2)+' m³/s';
const mText=v=>number(v,1)+' m';
const ageText=y=>y===0?'Present':-y>=1e6?number(-y/1e6,2)+' Ma':number(-y)+' years ago';
const vec=(p,u)=>p[0]*u[0]+p[1]*u[1]+p[2]*u[2];
function note(text){$('notice').textContent=text;$('notice').hidden=false;clearTimeout(tipTimer);tipTimer=setTimeout(()=>$('notice').hidden=true,3200)}
function failure(error){
  console.error(error);$('load').hidden=false;$('progress').textContent=String(error.message||error);$('meter').hidden=true;
}
window.addEventListener('error',e=>failure(e.error||e.message));
window.addEventListener('unhandledrejection',e=>failure(e.reason));
function status(str,f){$('progress').textContent=str;$('meter').value=f}
const waitFrame=()=>new Promise(ok=>requestAnimationFrame(ok));
async function unpack(){
  if(!('DecompressionStream' in window))throw Error('Open this file in a current browser with gzip decompression support.');
  const block=$('pack'), allBytes=block.textContent; block.remove();
  const kinds={f4:Float32Array,i4:Int32Array,u2:Uint16Array,i2:Int16Array,u1:Uint8Array};
  let pos=0,done=0;
  for(const [key,kind,n,delta,bytes] of M.index){
    const start=Math.floor(pos/3)*4,end=Math.ceil((pos+bytes)/3)*4;
    const bin=atob(allBytes.slice(start,end)),offset=pos%3;
    const chunk=new Uint8Array(bytes);
    for(let j=0;j<bytes;j++)chunk[j]=bin.charCodeAt(j+offset);
    const ds=new Blob([chunk]).stream().pipeThrough(new DecompressionStream('gzip'));
    const planes=new Uint8Array(await new Response(ds).arrayBuffer());
    const Dest=kinds[kind],stride=Dest.BYTES_PER_ELEMENT;
    if(planes.length!==n*stride)throw Error('Field length mismatch '+key);
    const a=D[key]=new Dest(n),raw=new Uint8Array(a.buffer);
    for(let j=0;j<stride;j++)for(let i=0;i<n;i++)raw[i*stride+j]=planes[j*n+i];
    if(delta)for(let i=1;i<n;i++)a[i]+=a[i-1];
    pos+=bytes;done++;
    status(done<8?'Reading survey triangles…':done<M.index.length-2?'Locating water and rock…':'Reading geological history…',.69*done/M.index.length);
  }
  for(let i=0;i<M.n;i++)D.rec[i]+=i;
  for(let i=0;i<M.faces;i++){D.b[i]+=D.a[i];D.c[i]+=D.a[i]}
}
function hydro(){
  const n=M.n,b=new Int32Array(n).fill(-1),area=new Float64Array(n);
  prev=new Int32Array(n).fill(-1);orderHead=new Int32Array(n).fill(-1);
  for(let i=n-1;i>=0;i--){
    const j=D.rec[i];
    if(D.state[i]===3)continue;
    if(i===j||j>=n||j<0)throw Error('Incomplete route');
    prev[i]=orderHead[j];orderHead[j]=i;
    if(D.state[j]===3)b[i]=i;
  }
  for(let i=0;i<n;i++)if(D.state[i]!==3){
    let j=i,count=0;
    while(b[j]===-1){j=D.rec[j];if(++count>n)throw Error('Cyclic path')}
    const root=b[j];j=i;
    while(b[j]===-1){b[j]=root;j=D.rec[j]}
    area[root]+=D.area[i];
  }
  basins=b;
  mainBasins=area;
  if(Math.abs(area[M.outlet]*1e-6-M.area_main_km2)>1e-4)throw Error('Basin area mismatch');
}
const vs=`#version 300 es
precision highp float;
layout(location=0) in vec3 vertex;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 cover;
layout(location=3) in vec4 optics;
layout(location=4) in vec4 ground;
layout(location=5) in vec4 basin;
layout(location=6) in float spill;
layout(location=7) in float surfaceIce;
uniform int dailyMode;
uniform vec3 rightV,upV,forwardV,centerV;
uniform vec2 projection;
uniform float focal;
uniform float sea,lit,epoch;
uniform int layer,pass;
out vec3 N,P;
out vec4 rgba,occlusion,props;
out float wet;
vec3 unitColor(int k){
  if(k==0)return vec3(.53,.57,.56);
  if(k==1)return vec3(.65,.52,.39);
  if(k==2)return vec3(.72,.67,.60);
  if(k==3)return vec3(.77,.56,.34);
  if(k==4)return vec3(.74,.79,.68);
  if(k==5)return vec3(.40,.42,.45);
  return vec3(.70,.50,.43);
}
void main(){
  vec3 p=vertex;
  if(dailyMode==1&&pass<=1)p.z+=surfaceIce;
  else if(layer!=1 && layer!=2 && layer!=5)p.z+=ground.z;
  P=p;N=normal;occlusion=optics;props=ground;
  float state=optics.w;
  wet=state>2.5?1.:0.;
  vec3 rock=unitColor(int(ground.x+.5));
  vec3 bare=mix(rock,vec3(.70,.61,.46),.73*smoothstep(.04,1.5,ground.y));
  float sumC=dot(cover,vec4(1.));
  vec3 natural=bare*max(0.,1.-sumC)+cover.r*vec3(.145,.315,.245)+cover.g*vec3(.69,.695,.366)+cover.b*vec3(.395,.505,.277)+cover.a*vec3(.245,.475,.425);
  natural=mix(natural,vec3(.86,.92,.92),smoothstep(.1,4.,ground.z));
  if(epoch>0.)natural=mix(mix(vec3(.46,.49,.37),vec3(.74,.68,.56),smoothstep(0.,1250.,p.z)),vec3(.87,.95,.99),smoothstep(0.,5.,ground.z));
  else if(layer==1)natural=vec3(.71,.69,.63);
  else if(layer==2)natural=rock;
  else if(layer==3)natural=basin.rgb;
  else if(layer==5){
    float dz=basin.w;
    natural=mix(vec3(.64,.64,.57),dz<0.?vec3(.15,.76,.86):vec3(1.,.54,.17),sqrt(min(1.,abs(dz)*2.)));
  }
  else if(layer==4)natural=mix(vec3(.57,.505,.385),mix(vec3(.545,.765,.775),vec3(.87,.97,1.),smoothstep(5.,200.,ground.w)),smoothstep(0.,6.,ground.w));
  if(layer==3 && dailyMode==0 && state>1.5 && state<2.5)natural=vec3(.12,.60,.66);
  rgba=vec4(natural,1.);
  if(pass==1)p.z=sea;
  if(pass==4){p.z=spill;props.x=spill;}
  if(pass==2||pass==3)p.z=state>2.5?sea:p.z+spill;
  vec3 delta=p-centerV;
  if(focal>0.){
    float dist=dot(delta,forwardV);
    float nearPlane=.24,farPlane=65000.;
    float clipZ=((farPlane+nearPlane)*dist-2.*farPlane*nearPlane)/(farPlane-nearPlane);
    gl_Position=vec4(dot(delta,rightV)*projection.x*focal,dot(delta,upV)*projection.y*focal,clipZ,dist);
    return;
  }
  float z=dot(delta,forwardV)/65000.;
  if(pass==2||pass==3)z-=pass==2?.0000005:.000001;
  gl_Position=vec4(dot(delta,rightV)*projection.x,dot(delta,upV)*projection.y,z,1.);
}`;
const fs=`#version 300 es
precision highp float;
precision highp int;
in vec3 N,P;
in vec4 rgba,occlusion,props;
in float wet;
uniform vec3 sun,forwardV,centerV;
uniform float intervalM;
uniform float focal;
uniform float sea,lit,epoch;
uniform int layer,pass;
out vec4 result;
void main(){
  if(pass==2){result=vec4(.33,.84,.93,1.);return;}
  if(pass==3){result=vec4(1.,.78,.32,1.);return;}
  vec3 sky=vec3(.748,.835,.86);
  vec3 deep=vec3(.050,.198,.257);
  if(pass==1){
    if(wet<.00001||P.z>sea+.001)discard;
    float d=max(.0,sea-P.z);
    vec3 col=mix(vec3(.49,.762,.699),vec3(.115,.437,.482),1.-exp(-d*.14));
    col=mix(col,deep,1.-exp(-d*.015));
    if(focal>0.){
      float level=abs(normalize(P-centerV).z);
      col=mix(col,sky,.04+.65*pow(1.-level,5.));
      col=mix(col,sky,smoothstep(3500.,16500.,length(P.xy-centerV.xy)));
    }
    result=vec4(col,1.);
    return;
  }
  if(pass==4){
    if(P.z>props.x)discard;
    float d=props.x-P.z;
    result=vec4(mix(vec3(.24,.71,.72),vec3(.065,.30,.42),1.-exp(-d*.23)),1.);
    return;
  }
  if(wet>.00001 && P.z<sea)discard;
  vec3 face=normalize(cross(dFdx(P),dFdy(P)));
  if(face.z<0.)face=-face;
  vec3 n=normalize(mix(normalize(N),face,(layer==1||layer==5)?.49:.23));
  float ao=occlusion.x;
  float hit=dot(n,sun);
  float horizon=mix(occlusion.y,occlusion.z,lit);
  float bright=epoch>0.?1.:1.-smoothstep(.528,.653,horizon);
  float ambient=.36*ao+.15+.08*n.z;
  float diffuse=bright*max(hit,0.);
  vec3 pigment=rgba.rgb;
  vec3 col=pigment*(ambient*vec3(.84,.96,1.075)+diffuse*vec3(.94,.79,.59));
  col+=vec3(.038,.064,.083)*(1.-diffuse);
  if(intervalM>0.){
    // Shade the actual mesh without importing the coarser parent horizon.
    float value=.23+.22*ao+.15*n.z+.68*dot(n,sun);
    vec3 fill=mix(vec3(.78,.91,1.09),vec3(1.07,1.,.89),smoothstep(-.5,.94,hit));
    col=pigment*clamp(value,.35,1.20)*fill+vec3(.01,.025,.032);
    if(focal<=0.){
      float px=max(fwidth(P.z),.000001);
      float lineD=abs(fract(P.z/intervalM+.5)-.5)*intervalM/px;
      float weight=(1.-smoothstep(.2,1.06,lineD))*(1.-smoothstep(.08,.20,px/intervalM));
      col=mix(col,col*vec3(.40,.48,.52),weight*.58);
    }
  }
  float haze=smoothstep(-500.,15500.,dot(P-centerV,forwardV))*.17*(1.+forwardV.z);
  if(focal>0.){
    float range=length(P-centerV);
    haze=1.-exp(-range/8400.);
    col=mix(col,sky,haze);
  }else col=mix(col,vec3(.69,.8,.84),haze);
  result=vec4(col,1.);
}`;
function initGL(){
  gl=V.getContext('webgl2',{alpha:false,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:false});
  if(!gl)throw Error('This 3D map requires WebGL 2. Open the downloaded HTML in a browser with hardware acceleration enabled.');
  V.addEventListener('webglcontextlost',e=>{e.preventDefault();failure('Graphics context lost. Reload the local file to restore your last bookmark.')});
  program=gl.createProgram();
  for(const [type,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
    const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);gl.deleteShader(s);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  gl.clearColor(.050,.198,.257,1.);
}
const loc=name=>gl.getUniformLocation(program,name);
function buffer(target,v){
  const b=gl.createBuffer();gl.bindBuffer(target,b);gl.bufferData(target,v,gl.STATIC_DRAW);return b;
}
function basinpigment(i,rgba,o){
  const key=basins[i];
  if(key<0||mainBasins[key]<100000){rgba[o]=.43;rgba[o+1]=.48;rgba[o+2]=.43;return}
  const a=key*2.39996323;
  rgba[o]=.59+.25*Math.cos(a);rgba[o+1]=.64+.20*Math.cos(a-2.1);rgba[o+2]=.58+.25*Math.cos(a+2.1);
}
function makeScene(data,isPast){
  const n=data.x.length,faces=data.a.length,dim=30,nt=dim*dim;
  const x=data.x,y=data.y,z=data.z;
  const pos=new Float32Array(n*3),normal=new Float32Array(n*3),att=new Float32Array(n*16);
  const state=data.state;
  for(let i=0;i<n;i++){
    pos[3*i]=x[i];pos[3*i+1]=y[i];pos[3*i+2]=z[i];
    let k=i*16;
    if(data.delta){
      const j=i<M.n?i:data.parent[i-M.n];
      att[k+4]=D.sky[j]/255;att[k+5]=D.nw[j]*PI/510;att[k+6]=D.ne[j]*PI/510;
      att[k+15]=data.delta[i];
    }else if(!isPast){
      att[k]=D.forest[i]/255;att[k+1]=D.grass[i]/255;att[k+2]=D.shrub[i]/255;att[k+3]=D.wet[i]/255;
      att[k+4]=D.sky[i]/255;att[k+5]=D.nw[i]*PI/510;att[k+6]=D.ne[i]*PI/510;
      att[k+8]=D.rock[i];att[k+9]=Math.expm1(D.sed[i]/4500);
      att[k+11]=Math.expm1(D.peakice[i]/4500);basinpigment(i,att,k+12);
    }else att[k+4]=1;
    att[k+7]=state[i];att[k+10]=data.ice[i];
  }
  const sizes=new Uint32Array(nt),tiles=new Int32Array(faces);
  const boxes=Array.from({length:nt},()=>[Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity]);
  const waters=new Uint32Array(nt);
  let wetCount=0;
  for(let f=0;f<faces;f++){
    const a=data.a[f],b=data.b[f],c=data.c[f];
    const u=x[b]-x[a],v=y[b]-y[a],r=z[b]-z[a],l=x[c]-x[a],m=y[c]-y[a],s=z[c]-z[a];
    const nx=v*s-r*m,ny=r*l-u*s,nz=u*m-l*v;
    if(!(nz>0))throw Error('Invalid triangulation '+f);
    const id=clamp(Math.floor((x[a]+x[b]+x[c])/3840+15),0,29)+dim*clamp(Math.floor((y[a]+y[b]+y[c])/3840+15),0,29);
    sizes[id]+=3;tiles[f]=id;
    if(state[a]===3||state[b]===3||state[c]===3){wetCount+=3;waters[id]+=3}
    const box=boxes[id];
    for(let j=0;j<3;j++){
      const p=j===0?a:j===1?b:c;
      normal[3*p]+=nx;normal[3*p+1]+=ny;normal[3*p+2]+=nz;
      box[0]=Math.min(box[0],x[p]);box[1]=Math.min(box[1],y[p]);box[2]=Math.min(box[2],z[p],data.sea);
      box[3]=Math.max(box[3],x[p]);box[4]=Math.max(box[4],y[p]);box[5]=Math.max(box[5],z[p]+data.ice[p],data.sea);
    }
  }
  const start=new Uint32Array(nt),shore=new Uint32Array(nt);
  for(let k=1;k<nt;k++){start[k]=start[k-1]+sizes[k-1];shore[k]=shore[k-1]+waters[k-1]}
  const count=shore.slice();
  const ids=new Uint32Array(3*faces),offset=start.slice(),wet=new Uint32Array(wetCount);
  for(let f=0,u=0;f<faces;f++){
    let j=tiles[f],i=offset[j];offset[j]+=3;
    const a=data.a[f],b=data.b[f],c=data.c[f];
    ids[i]=a;ids[i+1]=b;ids[i+2]=c;
    if(state[a]===3||state[b]===3||state[c]===3){u=count[j];wet[u++]=a;wet[u++]=b;wet[u++]=c;count[j]=u}
  }
  for(let k=0;k<n;k++){
    let i=k*3,d=Math.sqrt(normal[i]**2+normal[i+1]**2+normal[i+2]**2)||1;
    normal[i]/=d;normal[i+1]/=d;normal[i+2]/=d;
  }
  const vao=gl.createVertexArray();gl.bindVertexArray(vao);
  const buffers=[];
  for(const [j,a] of [[0,pos],[1,normal],[2,att]]){
    buffers.push(buffer(gl.ARRAY_BUFFER,a));
    if(j<2){gl.vertexAttribPointer(j,3,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(j)}
    else for(let l=2;l<6;l++){gl.vertexAttribPointer(l,4,gl.FLOAT,false,64,(l-2)*16);gl.enableVertexAttribArray(l)}
  }
  if(!isPast){
    if(M.hydro&&!data.delta){
      buffers.push(buffer(gl.ARRAY_BUFFER,D.wIce));
      gl.vertexAttribPointer(7,1,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(7);
    }
    buffers.push(buffer(gl.ARRAY_BUFFER,data.pond));
    gl.vertexAttribPointer(6,1,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(6);
  }
  // Potential spill polygons. A face with two distinct pond levels cannot
  // support a single level plane. Keep a count of those excluded faces.
  let reservoir=null,waterFaces=0,conflicts=0;
  if(!isPast){
    const surface=[];
    for(let f=0;f<faces;f++){
      const a=data.a[f],b=data.b[f],c=data.c[f];
      if(state[a]!==2&&state[b]!==2&&state[c]!==2)continue;
      const level=state[a]===2?z[a]+data.pond[a]:state[b]===2?z[b]+data.pond[b]:z[c]+data.pond[c];
      const nodes=[a,b,c];
      if(nodes.some(i=>state[i]===1||state[i]===3||state[i]===2&&Math.abs(z[i]+data.pond[i]-level)>.001||
         state[i]===0&&z[i]<level-.05)){conflicts++;continue}
      for(const i of nodes)surface.push(x[i],y[i],z[i],level);
    }
    reservoir=gl.createVertexArray();gl.bindVertexArray(reservoir);
    buffers.push(buffer(gl.ARRAY_BUFFER,new Float32Array(surface)));
    gl.vertexAttribPointer(0,3,gl.FLOAT,false,16,0);gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(6,1,gl.FLOAT,false,16,12);gl.enableVertexAttribArray(6);
    waterFaces=surface.length/4;
    gl.bindVertexArray(vao);
  }
  const elem=v=>{const b=buffer(gl.ELEMENT_ARRAY_BUFFER,v);buffers.push(b);return b};
  const stream=[];
  if(!isPast)for(let i=0;i<n;i++)if(state[i]!==3&&data.flow[i]>=.03)stream.push(i,data.rec[i]);
  return {data,vao,buffers,ids,norms:data.delta?normal:null,boxes,start,sizes,shore,waters,solid:elem(ids),water:elem(wet),wetCount,
          reservoir,waterFaces,conflicts,lines:elem(new Uint32Array(stream)),lineCount:stream.length,isPast};
}
function release(s){
  if(s&&s!==modern){for(const b of s.buffers)gl.deleteBuffer(b);gl.deleteVertexArray(s.vao);if(s.reservoir)gl.deleteVertexArray(s.reservoir)}
}

function basis(){
  const a=cam.yaw*rad,b=cam.elev*rad,s=Math.sin(a),c=Math.cos(a),u=Math.sin(b),v=Math.cos(b);
  return {right:[c,-s,0],up:[s*u,c*u,v],fwd:[s*v,c*v,-u]};
}
function height(data,i){if(data.delta)return data.z[i];if(mode==='water')return D.z[i]+D.wIce[i];return data.z[i]+((mode==='past'||(layer!==1&&layer!==2))?data.ice[i]:0)}
function shown(data,i){return data.state[i]===3?data.sea:height(data,i)}
function project(x,y,z,B){
  const p=[x-cam.x,y-cam.y,z-cam.z];
  return [w*.5+vec(B.right,p)/sz,h*.5-vec(B.up,p)/sz,vec(B.fwd,p)];
}
function boxVisible(b,B,xmin,xmax,ymin,ymax){
  const x=(b[0]+b[3])*.5-cam.x,y=(b[1]+b[4])*.5-cam.y,z=(b[2]+b[5])*.5-cam.z;
  const dx=(b[3]-b[0])*.5,dy=(b[4]-b[1])*.5,dz=(b[5]-b[2])*.5;
  const r=B.right,u=B.up,rx=x*r[0]+y*r[1],ry=x*u[0]+y*u[1]+z*u[2];
  const ex=dx*Math.abs(r[0])+dy*Math.abs(r[1]),ey=dx*Math.abs(u[0])+dy*Math.abs(u[1])+dz*u[2];
  return rx+ex>=xmin&&rx-ex<=xmax&&ry+ey>=ymin&&ry-ey<=ymax;
}
function pick(cx,cy){
  if(field.on)return fieldPick(cx,cy);
  const b=basis(),s=scene,{x,y,z}=s.data,idx=s.ids;
  const rx=(cx-w*.5)*sz,ry=(h*.5-cy)*sz;
  let nearest=Infinity,hit=null;
  const tx=i=>b.right[0]*(x[i]-cam.x)+b.right[1]*(y[i]-cam.y)-rx;
  const ty=(i,zz)=>b.up[0]*(x[i]-cam.x)+b.up[1]*(y[i]-cam.y)+b.up[2]*(zz-cam.z)-ry;
  for(let k=0;k<s.sizes.length;k++){
    if(!s.sizes[k]||!boxVisible(s.boxes[k],b,rx,rx,ry,ry))continue;
    for(let t=s.start[k],end=t+s.sizes[k];t<end;t+=3){
      const a=idx[t],m=idx[t+1],c=idx[t+2];
      const X=tx(a),Y=tx(m),Z=tx(c);
      if((X<0&&Y<0&&Z<0)||(X>0&&Y>0&&Z>0))continue;
      const ocean=s.data.state[a]===3||s.data.state[m]===3||s.data.state[c]===3;
      for(let pass=0;pass<=(ocean?1:0);pass++){
        const za=pass?s.data.sea:height(s.data,a),zb=pass?s.data.sea:height(s.data,m),zc=pass?s.data.sea:height(s.data,c);
        const U=ty(a,za),J=ty(m,zb),K=ty(c,zc);
        const den=(J-K)*(X-Z)+(Z-Y)*(U-K);
        if(Math.abs(den)<1e-10)continue;
        const A=(Y*K-Z*J)/den,B=(Z*U-X*K)/den,F=1-A-B;
        if(A<0||B<0||F<0)continue;
        const px=A*x[a]+B*x[m]+F*x[c],py=A*y[a]+B*y[m]+F*y[c],pz=A*za+B*zb+F*zc;
        if(pass&&A*z[a]+B*z[m]+F*z[c]>s.data.sea)continue;
        const depth=vec([px-cam.x,py-cam.y,pz-cam.z],b.fwd);
        if(depth>=nearest)continue;
        nearest=depth;hit={i:A>B?(A>F?a:c):(B>F?m:c),x:px,y:py,z:pz};
      }
    }
  }
  return hit;
}
function schedule(){if(!dirty){dirty=true;requestAnimationFrame(draw)}}
function resize(){
  w=V.clientWidth;h=V.clientHeight;
  ratio=Math.min(2,window.devicePixelRatio||1,Math.sqrt(4100000/(w*h)));
  V.width=C.width=Math.round(w*ratio);V.height=C.height=Math.round(h*ratio);
  gl.viewport(0,0,V.width,V.height);ctx.setTransform(ratio,0,0,ratio,0,0);
  computeHome();schedule();
}
function computeHome(){
  const dx=M.extent[1][0]-M.extent[0][0],dy=M.extent[1][1]-M.extent[0][1];
  homeSpan=Math.max(dx*1.2,dy*w/h*1.08);
  if(w<740)homeSpan=dx*1.19;
}
function home(){
  stopField(false);
  cam.x=M.center[0];cam.y=M.center[1];cam.z=230;cam.span=homeSpan;cam.yaw=-12;cam.elev=53;
  if(mode==='past'){cam.span=Math.max(cam.span,25000);cam.x=cam.y=0;cam.elev=82}
  selected=-1;sitePin=false;
  if(mode==='path')cam.span=homeSpan;
  if(mode==='water')waterOverview();
  readout();schedule();
}
function draw(){
  dirty=false;
  if(!scene)return;
  const b=basis(),s=scene;
  sz=cam.span/w;
  if(field.on)gl.clearColor(.748,.835,.86,1.);
  else gl.clearColor(.050,.198,.257,1.);
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.bindVertexArray(s.vao);
  gl.uniform1f(loc('focal'),field.on?lens()*sz:0);
  gl.uniform3fv(loc('rightV'),b.right);gl.uniform3fv(loc('upV'),b.up);gl.uniform3fv(loc('forwardV'),b.fwd);
  gl.uniform3f(loc('centerV'),cam.x,cam.y,cam.z);gl.uniform2f(loc('projection'),2/(sz*w),2/(sz*h));
  gl.uniform1i(loc('dailyMode'),mode==='water'?1:0);
  gl.uniform1f(loc('sea'),s.data.sea);
  gl.uniform1f(loc('intervalM'),mode==='storm'&&trees.slope?10:0);
  gl.uniform3f(loc('sun'),(east?1:-1)*.5862,.5862,.5592);
  gl.uniform1f(loc('lit'),+east);gl.uniform1f(loc('epoch'),+s.isPast);
  gl.uniform1i(loc('layer'),s.isPast?0:mode==='storm'?(trees.tint&&trees.after?5:1):layer);gl.uniform1i(loc('pass'),0);
  const maxx=cam.span/2,maxy=h*sz/2;
  const visible=s.boxes.map((box,k)=>s.sizes[k]&&(field.on?inView(box,b):boxVisible(box,b,-maxx,maxx,-maxy,maxy)));
  function terrain(pass,buf,starts,sizes){
    gl.uniform1i(loc('pass'),pass);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,buf);
    // Coalesce adjacent visible tiles without decimating triangles.
    let offset=0,count=0;
    for(let k=0;k<=visible.length;k++){
      if(visible[k]){
        if(!count)offset=starts[k];
        count+=sizes[k];
      }else if(count){gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_INT,4*offset);count=0}
    }
  }
  terrain(0,s.solid,s.start,s.sizes);
  function special(pass,buf,n,type){
    gl.uniform1i(loc('pass'),pass);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,buf);
    gl.drawElements(type,n,gl.UNSIGNED_INT,0);
  }
  terrain(1,s.water,s.shore,s.waters);
  if(!s.isPast&&!field.on){
    if(mode==='water')paintWater();
    else if(network||(mode!=='storm'&&layer===3)||mode==='path'){
      gl.uniform1i(loc('pass'),4);gl.bindVertexArray(s.reservoir);
      gl.drawArrays(gl.TRIANGLES,0,s.waterFaces);gl.bindVertexArray(s.vao);
      special(2,s.lines,s.lineCount,gl.LINES);
    }
    if(mode==='path'&&route)special(3,route,path.length,gl.LINE_STRIP);
  }
  ctx.clearRect(0,0,w,h);
  if(selected>=0&&sitePin&&!field.on){
    const p=project(s.data.x[selected],s.data.y[selected],shown(s.data,selected),b);
    ctx.beginPath();ctx.arc(p[0],p[1],7,0,PI*2);
    ctx.strokeStyle='#071d27';ctx.lineWidth=5;ctx.stroke();
    ctx.strokeStyle='#ffd276';ctx.lineWidth=2.6;ctx.stroke();
    ctx.fillStyle='#fff5c9';ctx.beginPath();ctx.arc(p[0],p[1],1.9,0,PI*2);ctx.fill();
  }
  const limit=sz*(w<600?72:105);
  const decade=10**Math.floor(Math.log10(limit));
  const unit=[5,2,1].find(t=>t*decade<=limit)*decade;
  $('scaleText').textContent=unit>=1000?(unit/1000)+' km':unit+' m';
  $('scale').lastElementChild.style.width=(unit/sz)+'px';
  $('north').style.transform='rotate('+(-cam.yaw)+'deg)';
  if(mode==='section'&&!field.on)cutPaint(b);
  if(mode==='path')profile();
  if(mode==='water')waterChart();
  $('north').title='Face north · current bearing '+number((cam.yaw%360+360)%360)+'°';
}
function focus(i,span){
  stopField(false);
  if(!(i>=0&&i<scene.data.x.length))return;
  const a=scene.data;
  selected=i;sitePin=true;
  cam.x=a.x[i];cam.y=a.y[i];cam.z=shown(a,i);
  if(span)cam.span=clamp(span,mode==='storm'?4:80,Math.max(36500,homeSpan*1.2));
  readout();schedule();
}
function zoom(f,x=w/2,y=h/2){
  if(field.on){resite(cam.x,cam.y,field.above/f);return}
  const newSpan=clamp(cam.span*f,mode==='storm'?4:80,Math.max(36500,homeSpan*1.2));
  const anchor=pick(x,y),b=basis();
  if(anchor){
    const sx=(x-w/2)*newSpan/w,sy=(h/2-y)*newSpan/w;
    cam.x=anchor.x-b.right[0]*sx-b.up[0]*sy;
    cam.y=anchor.y-b.right[1]*sx-b.up[1]*sy;
    cam.z=anchor.z-b.up[2]*sy;
  }
  cam.span=newSpan;schedule();
}
function pan(dx,dy){
  if(field.on){fieldMove(-dx*field.above/lens(),dy*field.above/lens());return}
  const b=basis(),k=sz/Math.max(.25,Math.sin(cam.elev*rad));
  cam.x=clamp(cam.x-dx*b.right[0]*sz+dy*k*Math.sin(cam.yaw*rad),-19200,19200);
  cam.y=clamp(cam.y-dx*b.right[1]*sz+dy*k*Math.cos(cam.yaw*rad),-19200,19200);
  schedule();
}
function updateFrame(i){
  const past=M.history,n=320*320,grid=319*319,off=i*n;
  frame=i;
  const a={sea:past.sea[i],x:new Float32Array(n),y:new Float32Array(n),z:new Float32Array(n),
    ice:new Float32Array(n),state:new Uint8Array(n),a:new Uint32Array(2*grid),b:new Uint32Array(2*grid),c:new Uint32Array(2*grid)};
  const queue=new Int32Array(n);let j=0,end=0;
  const flood=k=>{
    if(!a.state[k]&&a.z[k]<a.sea&&a.ice[k]<1.12*(a.sea-a.z[k])){a.state[k]=3;queue[end++]=k}
  };
  for(let k=0;k<n;k++){
    const x=k%320,y=Math.floor(k/320);
    a.x[k]=(x-159.5)*80;a.y[k]=(y-159.5)*80;
    a.z[k]=D.paleo[off+k]*.2;a.ice[k]=D.frozen[off+k]*.2;
    if(x===0||y===0||x===319||y===319)flood(k);
    if(x===319||y===319)continue;
    a.a[j]=k;a.b[j]=k+1;a.c[j++]=k+321;
    a.a[j]=k;a.b[j]=k+321;a.c[j++]=k+320;
  }
  for(let q=0;q<end;q++){
    const k=queue[q];
    if(k%320>0)flood(k-1);if(k%320<319)flood(k+1);
    if(k>=320)flood(k-320);if(k<n-320)flood(k+320);
  }
  release(scene);scene=makeScene(a,true);$('time').value=i;
  $('age').textContent=ageText(past.year[i]);$('level').textContent='Sea '+mText(a.sea);
  if(selected>=0){cam.z=shown(a,selected)}
  readout();schedule();
}

function makePath(node){
  if(D.state[node]===3){note('Pick a point on land to trace drainage.');return}
  path=[node];
  let i=node;
  while(orderHead[i]>=0){
    let donor=orderHead[i];
    for(let j=prev[donor];j>=0;j=prev[j])if(D.flow[j]>D.flow[donor])donor=j;
    i=donor;path.push(i);
  }
  path.reverse();station=path.length-1;i=node;
  while(D.state[i]!==3){i=D.rec[i];path.push(i)}
  distances=[0];
  for(let j=1;j<path.length;j++){
    const a=path[j-1],b=path[j];
    if(D.rec[a]!==b)throw Error('Gap in trace');
    distances.push(distances[j-1]+Math.hypot(D.x[a]-D.x[b],D.y[a]-D.y[b]));
  }
  gl.bindVertexArray(modern.vao);
  if(route)gl.deleteBuffer(route);
  route=buffer(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(path));
  $('distance').max=path.length-1;
  $('reach').textContent=lengthText(distances.at(-1))+' route';
  schedule();
}
function visit(j,span){
  station=clamp(j,0,path.length-1);
  const i=path[station];$('distance').value=station;
  $('along').textContent=lengthText(distances[station])+' from first donor';
  $('riverQ').textContent=D.state[i]===3?'Ocean receiver':flowText(D.flow[i])+' mean';
  focus(i,span);
}
function profile(){
  const c=$('profile'),p=c.getContext('2d'),width=c.clientWidth,height=c.clientHeight;
  c.width=Math.floor(width*ratio);c.height=Math.floor(height*ratio);p.scale(ratio,ratio);
  const hi=path.reduce((max,i)=>Math.max(max,D.z[i]+D.ice[i],D.z[i]+D.pond[i]),1);
  const scale=(height-12)/hi,xx=j=>distances[j]/distances.at(-1)*width;
  function chart(getY,color,fill){
    p.beginPath();
    for(let j=0;j<path.length;j++)p.lineTo(xx(j),height-5-scale*Math.max(0,getY(path[j])));
    p.strokeStyle=color;p.lineWidth=1.4;p.stroke();
    if(fill){p.lineTo(width,height);p.lineTo(0,height);p.closePath();p.fillStyle=fill;p.fill()}
  }
  chart(i=>D.z[i]+D.ice[i]+D.pond[i],'#84d9ec','#37788799');
  chart(i=>D.z[i],'#c4cead','#657869');
  const sx=xx(station);
  p.beginPath();p.moveTo(sx,0);p.lineTo(sx,height);p.strokeStyle='#ffce71';p.lineWidth=2;p.stroke();
  const label=mText(D.z[path[station]]);
  p.font='11px system-ui';p.fillStyle='#fff';p.textAlign=sx>width*.5?'right':'left';
  p.fillText(label,sx+(sx>width*.5?-6:6),12);
}
function setMode(value,node){
  stopField(false);
  if(value==='water'&&!M.hydro||value==='storm'&&!M.storm)value='land';
  if(mode==='storm'&&value==='storm')return;
  if(mode==='storm')leaveStorm();
  $('field').disabled=value==='past'||value==='section';
  if(M.section)$('cuts').hidden=value!=='section';
  pauseWater();
  stopClock();
  const old=mode;mode=value;document.body.dataset.mode=value;
  for(let b of all('[data-mode]'))b.classList.toggle('active',b.dataset.mode===mode);
  $('context').hidden=mode==='land';$('journey').hidden=mode!=='path';$('timeline').hidden=mode!=='past';
  $('season').hidden=mode!=='water';$('storm').hidden=mode!=='storm';
  $('layers').hidden=['past','water','storm'].includes(mode);$('flow').disabled=mode==='past'||mode==='water';
  if(mode==='water')setLayer(0);
  if(M.section&&mode!=='section')cut.pending=null;
  $('review').disabled=$('pin').disabled=mode==='past'||mode==='storm';
  if(mode==='storm'){
    if(old==='past'){release(scene);scene=modern;selected=-1}
    enterStorm();return;
  }
  if(mode==='past'){
    selected=-1;
    $('time').max=M.history.year.length-1;
    updateFrame(frame<0?M.history.year.indexOf(-2700000):frame);
    home();
  }else{
    if(old==='past'){release(scene);scene=modern;selected=-1;home()}
    if(mode==='path'){
      const start=node??(selected>=0&&D.state[selected]!==3?selected:M.outlet);
      makePath(start);visit(station,node===undefined?Math.min(10000,homeSpan*.64):Math.min(2500,cam.span));
    }else if(mode==='water'){
      const fitWater=node==null&&selected<0&&cam.span>=homeSpan*.98&&cam.elev>=50;
      if(node!=null)focus(node);
      else if(selected<0||dailyAt(selected,calendarState.day)===null){selected=M.outlet;sitePin=true}
      setWaterDay(calendarState.day);
      if(fitWater)waterOverview();
    }else if(mode==='section')enterCuts();
    else if(old==='path')home();
  }
  layerKey();readout();schedule();
}
function setLayer(j){
  if(mode==='past')setMode('land');
  layer=j;
  for(const button of all('[data-layer]'))button.classList.toggle('active',Number(button.dataset.layer)===layer);
  if(field.on)resite(cam.x,cam.y,field.above);
  else if(selected>=0&&sitePin)cam.z=shown(D,selected);
  layerKey();schedule();
}
function layerKey(){
  if(mode==='storm'){treeKey();return}
  if(mode==='water'){
    $('key').hidden=false;
    $('key').innerHTML='Blue · daily mean ≥ 30 L/s at gauges<br>Teal · stored water up to the sill';
    return;
  }
  const key=$('key'),hide=mode==='past'||(layer===0&&!network&&mode!=='path');
  key.hidden=hide;
  if(hide)return;
  const rock=['#89918e','#ab8568','#b9a994','#d49962','#bfcca9','#6a6c73','#bc8177'];
  const text=['','Terrain beneath ice · no exaggeration',
    '<div class="swatches">'+M.rock_names.map((v,i)=>'<span><i style="background:'+rock[i]+'"></i>'+v+'</span>').join('')+'</div>',
    'Surface catchments ≥ 0.1 km² · muted smaller outlets. Teal marks potential ponding.',
    'Peak ice thickness · ochre to blue at 5 m, pale above 200 m.'][layer];
  key.innerHTML=[text,(network||layer===3||mode==='path')?'Blue lines · annual flow ≥ 30 L/s<br>Teal water · potential spill level':'',
    mode==='path'?'Gold · full route to the first ocean vertex':''].filter(Boolean).join('<br>');
}
function metric(v,name){return '<div><b>'+v+'</b><small>'+name+'</small></div>'}
function readout(){
  if(mode==='section'){cutReadout();return}
  if(mode==='storm'){treeReadout();return}
  if(mode==='water'){monitor();return}
  const i=selected,old=mode==='past',a=scene.data;
  let cap,summary,hint;
  if(i<0){
    cap=old?'Formation record':'Present day';
    summary=old?metric(ageText(M.history.year[frame]),'Snapshot')+metric(mText(a.sea),'Sea level'):
      metric(number(M.land_km2,1)+' km²','Nonmarine area')+metric(number(D.z[M.crest])+' m','Summit');
    hint=old?'80 m observations of bed and ice. Sea connectivity is estimated in the cropped window.':'Select terrain to inspect a site. Drag to turn, shift-drag to pan.';
  }else{
    const state=a.state[i];
    cap=(old?'History sample':state===3?'Seabed':state===2?'Potential pond':state===1?'Ice surface':'Survey point')+' · '+i;
    summary=metric(mText(a.z[i]),'Bed elevation')+metric(old?mText(a.ice[i]):state===3?mText(Math.max(0,-a.z[i])):flowText(D.flow[i]),old?'Ice thickness':state===3?'Water depth':'Annual flow');
    hint=number(a.x[i]+19200,1)+' E · '+number(a.y[i]+19200,1)+' N  (m)';
    if(!old&&state!==3)hint+=' · '+M.rock_names[D.rock[i]];
  }
  $('caption').textContent=cap;$('stats').innerHTML=summary;$('hint').textContent=hint;
  $('more').textContent=i<0?'Details':'Inspect';
}
function stopClock(){
  clearInterval(playing);playing=null;$('play').textContent='Play';
}
function legend(title,html){
  $('inside').innerHTML='<h2>'+title+'</h2>'+html;
  if(!$('info').open)$('info').showModal();
  $('info').scrollTop=0;
}
function dl(rows){return '<dl>'+rows.map(([label,v])=>'<dt>'+label+'</dt><dd>'+v+'</dd>').join('')+'</dl>'}
function coordinates(){
  return '<h3>Visit a coordinate</h3><div class="coords"><input id="east" type="number" min="0" max="38400" placeholder="East (m)" aria-label="East in metres"><input id="northing" type="number" min="0" max="38400" placeholder="North (m)" aria-label="North in metres"><button id="go">Go</button></div><p>Coordinates are measured from the southwest corner. The marker goes to the nearest native sample.</p>';
}
function locate(x,y){
  let d=Infinity,j=-1;
  for(let i=0;i<M.n;i++){
    const q=(D.x[i]-x)**2+(D.y[i]-y)**2;
    if(q<d){d=q;j=i}
  }
  return j;
}
function coordsListener(){
  $('go').onclick=()=>{
    const x=$('east').valueAsNumber,y=$('northing').valueAsNumber;
    if(!(x>=0&&x<=38400&&y>=0&&y<=38400)){$('east').focus();return}
    const i=locate(x-19200,y-19200);
    $('info').close();setMode('land');focus(i,1200);
  };
}
function details(){
  if(mode==='storm'){treeNotes();return}
  const i=selected;
  if(mode==='past'){
    legend('Formation record','<p>Each dated observation covers the central 25.6 km square. The historical surface uses a spacing of 80 m and elevation increments of 0.2 m. The youngest frame is a sample of the native present-day mesh.</p><p>Playback steps through stored observations. The intervals vary. A four-neighbor flood in this window estimates the sea. Use Explore for the full present-day domain.</p>');
    return;
  }
  if(i<0){
    legend('Survey '+M.seed,dl([['Formation time','11 million years'],['Model updates','865'],['Domain','38.4 × 38.4 km'],['Native vertices',number(M.n)],['Triangles',number(M.faces)],['Finest nominal spacing','20 m'],['Largest flow at outlet',flowText(M.q_main)],['Surface basin',number(M.area_main_km2,2)+' km²']])+
      '<button class="go" id="summit">Visit summit</button><button id="mainriver">Trace main river</button>'+coordinates()+'<h3>Identity</h3><p>Development survey. Bed SHA-256 begins '+M.bed.slice(0,16)+'.</p>');
    $('summit').onclick=()=>{$('info').close();focus(M.crest,2300)};
    $('mainriver').onclick=()=>{$('info').close();setMode('path',M.outlet);visit(station,6500)};
    coordsListener();return;
  }
  const size=v=>number(v,v<1?3:1)+' m',s=key=>Math.expm1(D[key][i]/4500),t=key=>Math.sinh(D[key][i]/3100);
  const land=D.state[i]!==3,root=basins[i];
  let body='<div class="eyebrow">Vertex '+i+' · island '+M.seed+'</div>'+dl([
    ['East',mText(19200+D.x[i])],['North',mText(19200+D.y[i])],['Bed elevation',mText(D.z[i])],
    ['Lumped area',number(D.area[i],1)+' m²'],['Material below cover',M.rock_names[D.rock[i]]],
    ['Loose cover',size(s('sed'))],['Weathered rock',size(s('rot'))],
    ['Relative erodibility',number(s('erode'),2)]]);
  if(land)body+='<button id="trace" class="go">Trace through here</button>';
  body+='<button id="saveSite">Bookmark</button>';
  if(land)body+='<h3>Water balance</h3>'+dl([
    ['Rain',number(D.rain[i])+' mm/yr'],['Annual mobile-aquifer flow',flowText(D.flow[i])],['Inherited routing flow',flowText(D.run[i])],
    ['Local quick contribution',flowText(D.fast[i])],['Local groundwater return',flowText(D.returnQ[i])],
    ['Water table depth',size(s('depth'))],['Potential spill depth',size(D.pond[i])],
    ['Surface outlet',root],['Whole surface basin',number(mainBasins[root]/1e6,3)+' km²'],['Receiver',D.rec[i]]
  ])+'<h3>Potential habitat</h3>'+dl(['forest','shrub','grass','wet'].map(k=>[k[0].toUpperCase()+k.slice(1),number(D[k][i]/2.55,1)+'%']));
  body+='<h3>Formation history</h3>'+dl([['Net uplift',mText(t('cum'))],['River term, net lowering',mText(t('river'))],
    ['Recorded slide removal',mText(s('slid'))],['Ice erosion',mText(s('glac'))],['Wave wear',mText(s('wear'))],
    ['Marine term, net rise',mText(t('marine'))],['Peak ice thickness',mText(s('peakice'))],['Present ice above 5 m',mText(D.ice[i])]])+
    '<p>Process histories overlap. Wave wear contributes to marine change. Regridding mixes earlier control volumes. Do not sum these numbers to reconstruct a height.</p>';
  legend('Field reading',body);
  if(land)$('trace').onclick=()=>{$('info').close();setMode('path',i)};
  $('saveSite').onclick=saveBookmark;
}

function sites(){
  let html='<p>Visit coordinates chosen before viewing the island. Each marker identifies the nearest survey vertex.</p>'+coordinates();
  const rows=[];
  if(M.slope||M.section){
    const catalogue=M.section||M.slope;
    html+='<h3>Prominent summits</h3><p>These '+catalogue.summits.length+' summits on the main island have a drop of at least 150 m to the key pass or the sea. Select a summit or its pass on the original terrain.</p>';
    function visit(title,id,z){
      return '<button class="listing" data-summit="'+id+'"><span>'+title+'</span><small>'+mText(z)+'</small></button>';
    }
    catalogue.summits.forEach((p,k)=>{
      html+=visit('Summit '+(k+1)+' · '+mText(p.drop_m)+' prominence',p.id,p.height_m);
      if(p.col)html+=visit('Pass for summit '+(k+1),p.col.id,p.col.height_m);
    });
    html+='<p>Inspection sites below are the original sample. The summit inventory above is a separate whole-island measurement.</p>';
  }
  for(const [key,title] of [['area','Area draws'],['stratified','Environments'],['worst','Largest diagnostic values'],['prior','Earlier investigations']]){
    html+='<h3>'+title+'</h3>';
    for(const item of M.sites[key]){
      if(item.node===null){html+='<p>'+item.label+' · no eligible point</p>';continue}
      rows.push(item);
      html+='<button class="listing" data-row="'+(rows.length-1)+'"><span>'+item.label+'</span><small>'+item.node+' · '+mText(item.z_m)+'</small></button>';
    }
    if(key==='stratified'&&M.sites.missing.length)html+='<p>Missing strata · '+M.sites.missing.join(', ')+'</p>';
  }
  legend('Inspection sites',html);
  coordsListener();
  for(const elem of all('[data-summit]'))elem.onclick=()=>{
    $('info').close();setMode('land');focus(Number(elem.dataset.summit),1350);
  };
  for(const elem of all('[data-row]'))elem.onclick=()=>{
    $('info').close();setMode('land');focus(rows[Number(elem.dataset.row)].node,1350);
  };
}
const bookKey='island-field-'+M.bed;
let bookmarks=[];
function saveBookmark(){
  if(selected<0||mode==='past'){note('Select a modern site first.');return}
  const entry={id:selected,x:cam.x,y:cam.y,z:cam.z,yaw:cam.yaw,elev:cam.elev,span:cam.span,layer,east,
               view:field.on?field.above:0,day:mode==='water'?calendarState.day:null};
  bookmarks=bookmarks.filter(b=>b.id!==selected);bookmarks.unshift(entry);
  let stored=false;
  try{localStorage.setItem(bookKey,JSON.stringify(bookmarks));stored=true}catch{}
  $('info').close();
  note(stored?'Saved vertex '+selected+' on this device.':'Saved for this tab. Browser storage is unavailable.');
}
function pins(){
  let html='<p>Bookmarks belong to this local file and browser. Record the vertex number to revisit a location on another device.</p>';
  if(selected>=0)html+='<button class="go" id="saveSite">Save vertex '+selected+'</button>';
  html+='<h3>Go to a vertex</h3><div class="coords"><input id="id" type="number" min="0" max="'+(M.n-1)+'" aria-label="Vertex number"><button id="goto">Visit</button></div>';
  if(bookmarks.length)html+='<h3>Saved places</h3>';
  bookmarks.forEach((b,j)=>{
    html+='<button class="listing" data-pin="'+j+'">Vertex '+b.id+'<small>'+mText(D.z[b.id])+'</small></button>';
  });
  legend('Bookmarks',html);
  if(selected>=0)$('saveSite').onclick=saveBookmark;
  $('goto').onclick=()=>{
    const i=$('id').valueAsNumber;
    if(Number.isInteger(i)&&i>=0&&i<M.n){$('info').close();setMode('land');focus(i,1000)}
  };
  for(const button of all('[data-pin]'))button.onclick=()=>{
    const b=bookmarks[Number(button.dataset.pin)];
    $('info').close();setMode('land');setLayer(b.layer);
    focus(b.id,b.span);
    if(b.view&&Number.isFinite(b.view)){
      startField();cam.elev=b.elev;cam.yaw=b.yaw;resite(b.x,b.y,b.view);
    }else for(let k of Object.keys(cam))cam[k]=b[k];
    if(M.hydro&&Number.isInteger(b.day)&&b.day>=0&&b.day<M.hydro.count){
      setMode('water',b.id);setWaterDay(b.day);
      for(let k of Object.keys(cam))cam[k]=b[k];
    }
    east=b.east;schedule();
  };
}
function help(){
  legend('Using the field atlas',
    '<h3>Move across the island</h3><p>Drag to orbit. Use Shift and drag, right-drag or the arrow keys to pan. Scroll or pinch to zoom. On a touch screen use two fingers to pan. Click a point to read the nearest vertex of its triangle. Double-click for a closer view. The north arrow resets the bearing. H fits the island, T switches to plan view, L switches the light and R toggles rivers.</p>'+
    '<h3>Ground view · F</h3><p>Enter at a selected vertex, or the summit if none is selected. Drag to look around, move with WASD or the arrow pad, hold Shift for speed and scroll to change height. Map returns to the current position from above. The eye follows the displayed survey triangles. Relief and bedrock remove ice. Water overlays are hidden in ground view. Vegetation colors are fractions. Individual plants and fine terrain are unresolved.</p>'+
    (M.slope?'<h3>Soil</h3><p>Compare two separate responses on the same island. Wind follows a year of uprooting. Slope failure follows loose material under the water table at the end of year three. Before and After share a mesh within each comparison. Change colors excavation blue and deposits amber. The daily water view stays on the original terrain. Inspection sites include the measured summits and their passes.</p>':M.storm?'<h3>Wind and soil</h3><p>Wind opens a paired survey before and after one year of sampled uprooting. Change colors cuts blue and deposits amber. The slider visits locations across the complete sample. The history and daily calendar describe the parent island. Use the eye to stand on the selected surface.</p>':'')+
    '<h3>Read the landscape</h3><p>Habitat colors represent modeled fractional cover with wind exposure, mobile groundwater and mean river supply. They do not show individual plants. Relief removes ice and exposes the ground under two lighting directions. Bedrock shows the geological unit beneath loose material. Ice history shows peak thickness, with different maxima occurring at different times.</p>'+
    '<h3>Follow a river</h3><p>River starts at the outlet with the highest mean supply, or at your selected site. Upstream, each junction follows the branch carrying more water. Downstream, the trace follows every surveyed receiver to the sea. Click the profile or use its slider. The gold line includes small trickles and possible ponding. Blue lines use a 30 L/s display threshold. The profile shows terrain with a separate vertical scale.</p>'+
    '<p>Colored lines indicate modeled routes. Teal planes show potential ponding at the spill level. '+number(modern.conflicts)+' faces with ice, marine or incompatible levels are excluded. The survey does not establish actual lake volume, continuous flow or free flight. Fixed ice and lake masks can conceal seasonal rerouting.</p>'+
    '<h3>Scale and limits</h3><p>All coordinates use metres. North is positive Y. The 3D view has equal horizontal and vertical scale. Present-day coordinates are float32 relative to the centre. The adaptive triangular mesh has a nominal finest spacing of 20 m. A closer view reveals those triangles. Individual rocks, bank undercuts and centimetre detail remain unresolved.</p>'+
    '<p>Terrain and water come from one development run. This is a research map. Formation snapshots are coarser than the present-day survey. Historical colors show elevation and ice. The scale bar measures the horizontal direction at screen centre.</p>');
}
function events(){
  fieldEvents();seasonEvents();stormEvents();
  if(M.section)cutEvents();
  $('home').onclick=home;$('review').onclick=sites;$('more').onclick=()=>mode==='section'?cutNotes():details();
  $('help').onclick=help;$('pin').onclick=pins;
  $('plus').onclick=()=>zoom(.62);$('minus').onclick=()=>zoom(1.6);
  $('light').onclick=()=>{east=!east;note(east?'Northeast light':'Northwest light');schedule()};
  $('north').onclick=()=>{cam.yaw=0;schedule()};
  $('top').onclick=()=>{stopField();cam.elev=cam.elev>89?46:90;schedule()};
  $('flow').onclick=()=>{network=!network;$('flow').setAttribute('aria-pressed',String(network));layerKey();schedule()};
  for(const elem of all('[data-mode]'))elem.onclick=()=>setMode(elem.dataset.mode);
  for(const elem of all('[data-layer]'))elem.onclick=()=>setLayer(Number(elem.dataset.layer));
  $('play').onclick=()=>{
    if(playing){stopClock();return}
    if(frame===M.history.year.length-1)updateFrame(0);
    $('play').textContent='Pause';
    playing=setInterval(()=>{if(frame+1>=M.history.year.length){stopClock();return}updateFrame(frame+1)},925);
  };
  $('time').oninput=()=>{stopClock();updateFrame(Number($('time').value))};
  $('primary').onclick=()=>{makePath(M.outlet);visit(station,Math.min(homeSpan*.6,9800))};
  $('source').onclick=()=>visit(0,1500);$('mouth').onclick=()=>visit(path.length-2,1800);
  $('distance').oninput=()=>visit(Number($('distance').value),Math.min(cam.span,2600));
  $('back').onclick=()=>visit(station-1,Math.min(cam.span,1800));$('next').onclick=()=>visit(station+1,Math.min(cam.span,1800));
  function scrub(e){
    const r=$('profile').getBoundingClientRect(),d=(e.clientX-r.left)/r.width*distances.at(-1);
    let j=0;for(let k=1;k<path.length;k++)if(Math.abs(distances[k]-d)<Math.abs(distances[j]-d))j=k;
    visit(j,Math.min(cam.span,2600));
  }
  $('profile').onpointerdown=e=>{$('profile').setPointerCapture(e.pointerId);scrub(e)};
  $('profile').onpointermove=e=>{if(e.buttons)scrub(e)};
  $('info').onclick=e=>{if(e.target===$('info')&&e.clientX<$('info').getBoundingClientRect().left)$('info').close()};
  const pointers=new Map();
  let moved=false;
  V.oncontextmenu=e=>e.preventDefault();
  V.onpointerdown=e=>{
    V.setPointerCapture(e.pointerId);
    V.focus({preventScroll:true});pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY});
    moved=pointers.size>1;
  };
  V.onpointermove=e=>{
    const p=pointers.get(e.pointerId);
    if(!p)return;
    const dx=e.clientX-p.x,dy=e.clientY-p.y;
    if(Math.hypot(e.clientX-p.startX,e.clientY-p.startY)>4)moved=true;
    if(pointers.size>1){
      const second=Array.from(pointers.values()).find(q=>q!==p);
      const dist=Math.hypot(p.x-second.x,p.y-second.y),d=Math.hypot(e.clientX-second.x,e.clientY-second.y);
      if(d>8&&dist>8){
        if(field.on)resite(cam.x,cam.y,field.above*dist/d);
        else cam.span=clamp(cam.span*dist/d,mode==='storm'?4:80,Math.max(36500,homeSpan*1.2));
        pan(dx*.5,dy*.5)
      }
    }else if(moved){
      if(e.shiftKey||e.buttons!==1)pan(dx,dy);
      else if(field.on){
        cam.yaw=(cam.yaw-dx*57.296/lens())%360;
        cam.elev=clamp(cam.elev-dy*57.296/lens(),-75,86);schedule()
      }else{cam.yaw=(cam.yaw-dx*.31)%360;cam.elev=clamp(cam.elev+dy*.22,8,90);schedule()}
    }
    p.x=e.clientX;p.y=e.clientY;
  };
  V.onpointercancel=e=>pointers.delete(e.pointerId);
  V.onpointerup=e=>{
    pointers.delete(e.pointerId);
    if(moved||e.button!==0)return;
    const hit=pick(e.clientX,e.clientY);
    if(!hit){note('Outside the surveyed surface.');return}
    if(mode==='section'){cutPick(hit);return}
    if(field.on){
      selected=hit.i;sitePin=true;readout();
      const planar=Math.hypot(hit.x-cam.x,hit.y-cam.y);
      note(lengthText(planar)+' across · '+mText(hit.z-(cam.z-field.above))+' rise · vertex '+hit.i);
      return;
    }
    if(mode==='path'){
      if(D.state[hit.i]===3){note('Choose a river or land vertex.');return}
      makePath(hit.i);visit(station);
    }else{selected=hit.i;sitePin=true;readout();schedule()}
  };
  V.ondblclick=e=>{
    const hit=pick(e.clientX,e.clientY);
    if(mode==='section')return;
    if(hit&&field.on)resite(hit.x,hit.y,field.above);
    else if(hit)focus(hit.i,cam.span*.28);
  };
  V.addEventListener('wheel',e=>{
    e.preventDefault();zoom(Math.exp(clamp(e.deltaY*(e.deltaMode===1?.04:.0017),-.58,.58)),e.clientX,e.clientY)
  },{passive:false});
  window.onkeydown=e=>{
    if($('info').open||e.target.tagName==='INPUT'||e.ctrlKey||e.metaKey||e.altKey)return;
    const key=e.key.toLowerCase();
    const mapping={h:'home',t:'top',l:'light',r:'flow','+':'plus','=':'plus','-':'minus','?':'help'};
    if(mapping[key]){$(mapping[key]).click();e.preventDefault()}
    if(key.startsWith('arrow')){
      pan(key==='arrowleft'?55:key==='arrowright'?-55:0,key==='arrowup'?55:key==='arrowdown'?-55:0);e.preventDefault();
    }
  };
  window.addEventListener('resize',resize);
}
async function start(){
  document.title='Island Skeleton · '+M.seed;
  $('edition').textContent=(M.section?M.section.model+' · ':'Survey ')+M.seed+' · 20 m';
  try{bookmarks=JSON.parse(localStorage.getItem(bookKey)||'[]').filter(v=>Number.isInteger(v.id)&&v.id>=0&&v.id<M.n&&Object.keys(cam).every(k=>Number.isFinite(v[k]))&&[0,1,2,3,4].includes(v.layer))}catch{}
  initGL();
  await unpack();
  status('Tracing the river network…',.75);await waitFrame();hydro();
  status('Assembling '+number(M.faces)+' faces…',.86);await waitFrame();
  D.sea=0;
  modern=makeScene(D,false);scene=modern;
  events();resize();home();
  $('load').hidden=true;$('ui').hidden=false;
  await waitFrame();
  if(gl.getError()!==gl.NO_ERROR)throw Error('Graphics initialization failed');
  document.body.dataset.ready='yes';
}
start().catch(failure);
