"use strict";
const $=id=>document.getElementById(id);
const raw=JSON.parse($("dataset").textContent);
$("dataset").remove();
const names=["Before rivers","After slopes","After waves","At river mouths","Inherited spread","Wet map","Redirected river","Coupled waves","Finite bar"];
const nfmt=(a,n=2)=>a.toLocaleString("en-US",{minimumFractionDigits:n,maximumFractionDigits:n});
const sign=v=>v>0?"+":v<0?"−":"";
const val=v=>sign(v)+nfmt(Math.abs(v));
const option=(v,name)=>new Option(name,v);
for(const k of Object.keys(raw[321492].dates))$("date").add(option(k,(11-Number(k)*.025).toFixed(3)+" Ma · "+k));
for(const id of ["a","b"])names.forEach((title,i)=>$(id).add(option(i,title)));
$("a").value=5;$("b").value=8;$("date").value=320;
const scene=$("scene"),ctx=scene.getContext("2d",{alpha:false}),marks=$("marks"),ink=marks.getContext("2d");
let data=null,epoch=0,focus=0,split=.53,zoom=1,cx=19200,cy=19200;
let W,H,dp,scale,pair=[],pending=0;
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
async function decompress(str){
 const bytes=Uint8Array.from(atob(str),c=>c.charCodeAt(0));
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
 return new Response(stream).arrayBuffer()
}

async function load(){
 const stamp=++epoch,source=raw[$("seed").value],state=source.dates[$("date").value];
 $("note").textContent="Reading the saved mesh…";
 try{
  const [m,a]=await Promise.all([decompress(source.mesh),decompress(state.data)]);
  if(stamp!==epoch)return;
  const n=source.n;
  const xy=new Float32Array(m,0,2*n),area=new Float32Array(m,8*n,n),tri=new Uint16Array(m,12*n,3*source.nt);
  let offset=0;
  function read(T,count=n){
   const r=new T(a,offset,count);offset+=r.byteLength;return r
  }
  const base=read(Int32Array);
  const z=names.map(()=>Float64Array.from(read(Int32Array),(v,i)=>(base[i]+v)/100));
  const q=read(Float32Array),river=read(Float32Array),wave=read(Float32Array),rec=read(Uint16Array);
  const ice=read(Uint16Array),flag=read(Uint16Array),eligible=read(Uint8Array);
  const ocean=Array.from({length:5},()=>read(Uint8Array));
  if(offset!==a.byteLength)throw Error("Incorrect archive length");
  let flow=0;
  for(let i=0;i<n;i++)if(eligible[i])flow+=q[i];
  state.details.forEach((d,k)=>{
   let count=0,w=0;
   for(let i=0;i<n;i++)if(flag[i]&(1<<k)){count++;w+=q[i]}
   if(count!==d.bad||Math.abs(100*w/flow-d.pct)>.0001)throw Error("Incorrect warning archive")
  });
  data={n,xy,area,tri,z,q,river,wave,rec,ice,flag,eligible,ocean,st:state};
  focus=state.focus;
  $("note").textContent="";
  document.body.dataset.ready="1";
  fit()
 }catch(e){
  $("note").textContent="Could not open this dataset. "+e.message;
  document.body.dataset.ready="error";
  throw e
 }
}

const palette=[
 [-4000,9,34,55],[-1000,21,64,91],[-220,33,103,127],[-35,57,155,162],[-1,130,198,180],
 [0,216,202,152],[30,189,185,127],[115,135,160,100],[280,93,137,86],[510,59,103,75],
 [720,69,95,75],[960,135,131,99],[1200,171,156,132],[1500,227,218,202],[1750,255,252,242]
];
const ramp=new Uint8ClampedArray(6001*3);
for(let v=-4000,i=0;v<=2000;v++){
 while(i+2<palette.length&&palette[i+1][0]<=v)i++;
 const a=palette[i],b=palette[i+1],t=clamp((v-a[0])/(b[0]-a[0]),0,1);
 for(let k=0;k<3;k++)ramp[(v+4000)*3+k]=a[k+1]*(1-t)+b[k+1]*t
}
const camera=()=>($("tilt").checked?[.76,.649923,4]:[1,0,1]);
function render(key){
 const canvas=document.createElement("canvas");canvas.width=W;canvas.height=H;
 const c=canvas.getContext("2d");
 const {n,xy,z,tri,st}=data,b=z[key];
 const [ct,sn,ex]=camera();
 const cap=st.sea;
 const x=new Float32Array(n),y=new Float32Array(n),depth=new Float32Array(n);
 const shade=new Float32Array(n),nx=new Float32Array(n),ny=new Float32Array(n),nz=new Float32Array(n);
 for(let i=0;i<n;i++){
  const h=b[i]-cap,alt=h<0?h*.125:h;
  x[i]=(xy[2*i]-cx)*scale+W/2;
  y[i]=H/2-((xy[2*i+1]-cy)*ct+alt*ex*sn)*scale;
  depth[i]=-(xy[2*i+1]-cy)*sn+alt*ex*ct
 }
 for(let t=0;t<tri.length;t+=3){
  const i=tri[t],j=tri[t+1],k=tri[t+2];
  const dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1],u=xy[2*k]-xy[2*i],v=xy[2*k+1]-xy[2*i+1];
  const r=(b[j]-b[i]),s=(b[k]-b[i]),den=dx*v-u*dy;
  if(Math.abs(den)<1.e-8)continue;
  const ix=(r*v-s*dy)/den,iy=(dx*s-u*r)/den;
  for(const p of [i,j,k]){nx[p]+=ix;ny[p]+=iy;nz[p]++}
 }
 for(let i=0;i<n;i++){
  const slope=(b[i]<cap?.95:3.6)/Math.max(1,nz[i]);
  const a=nx[i]*slope,h=ny[i]*slope;
  shade[i]=clamp(.51+(.54*a-.64*h+.52)/Math.sqrt(1+a*a+h*h),.42,1.5)
 }
 const pixels=c.createImageData(W,H),rgb=pixels.data;
 const depthAt=new Float32Array(W*H).fill(-Infinity);
 const closest=new Int32Array(W*H).fill(-1);
 for(let t=0;t<tri.length;t+=3){
  const i=tri[t],j=tri[t+1],k=tri[t+2];
  const ax=x[i],ay=y[i],bx=x[j],by=y[j],dx=x[k],dy=y[k];
  const l=Math.max(0,Math.ceil(Math.min(ax,bx,dx))),r=Math.min(W-1,Math.floor(Math.max(ax,bx,dx)));
  const top=Math.max(0,Math.ceil(Math.min(ay,by,dy))),bot=Math.min(H-1,Math.floor(Math.max(ay,by,dy)));
  if(r<l||bot<top)continue;
  const det=(by-dy)*(ax-dx)+(dx-bx)*(ay-dy);
  if(Math.abs(det)<1e-9)continue;
  const ux=(by-dy)/det,uy=(dx-bx)/det,vx=(dy-ay)/det,vy=(ax-dx)/det;
  for(let row=top;row<=bot;row++){
   let u=ux*(l-dx)+uy*(row-dy),v=vx*(l-dx)+vy*(row-dy);
   for(let col=l;col<=r;col++,u+=ux,v+=vx){
    const w=1-u-v;
    if(Math.min(u,v,w)<-1.e-6)continue;
    const p=row*W+col,depth0=u*depth[i]+v*depth[j]+w*depth[k];
    if(depth0<=depthAt[p])continue;
    depthAt[p]=depth0;
    closest[p]=u>v?(u>w?i:k):(v>w?j:k);
    const h=u*b[i]+v*b[j]+w*b[k]-cap;
    const level=3*clamp(Math.floor(h)+4000,0,6000);
    let f=u*shade[i]+v*shade[j]+w*shade[k];
    if(h<0)f=.62+.38*f;
    rgb[4*p]=ramp[level]*f;rgb[4*p+1]=ramp[level+1]*f;
    rgb[4*p+2]=ramp[level+2]*f;rgb[4*p+3]=255
   }
  }
 }
 c.putImageData(pixels,0,0);

 function links(bad){
  const {eligible,flag,rec,q}=data,limit=1<<key;
  c.lineCap="round";
  for(let bucket=0;bucket<4;bucket++){
   c.beginPath();
   for(let i=0;i<n;i++){
    if(!eligible[i]||(bad&&!(flag[i]&limit)))continue;
    const cat=q[i]>1e7?3:q[i]>1e6?2:q[i]>1e5?1:0;
    if(bucket!==cat)continue;
    const j=rec[i],p=Math.round(y[i])*W+Math.round(x[i]);
    if(sn&&x[i]>0&&x[i]<W&&depth[i]+25<depthAt[p])continue;
    c.moveTo(x[i],y[i]);c.lineTo(x[j],y[j]);
   }
   c.lineWidth=dp*((bad?1.6:.38)+bucket*.45)*Math.min(2,Math.sqrt(zoom));
   if(bad){c.lineWidth+=dp;c.strokeStyle="#623014ba";c.stroke();c.lineWidth-=dp}
   c.strokeStyle=bad?"#ff9e45":bucket===0?"#a4e9eb7a":"#a3eff5dc";c.stroke();
  }
 }
 if($("net").checked)links(false);
 if($("warn").checked)links(true);
 return {canvas,key,closest,x,y}
}

function redraw(){
 if(!data)return;
 const box=scene.getBoundingClientRect();
 dp=Math.min(1.65,Math.max(1,devicePixelRatio),Math.sqrt(1350000/Math.max(1,box.width*box.height)));
 W=Math.round(box.width*dp);H=Math.round(box.height*dp);
 if(W<=0||H<=0)return;
 scene.width=marks.width=W;scene.height=marks.height=H;
 const [ct]=camera();
 scale=Math.min(W,H/ct)*zoom/38400;
 pair=[render(+$("a").value),render(+$("b").value)];
 const metres=[100,200,500,1000,2000,5000,10000].filter(m=>m*scale/dp<box.width*.21).pop()||100;
 $("scale").textContent=metres>=1000?metres/1000+" km":metres+" m";
 $("scale").title=$("tilt").checked?"4× above sea level and 0.5× below. The ruler measures east to west.":"East to west distance.";
 $("scale").style.width=metres*scale/dp+"px";
 paint();inspect()
}

function paint(){
 if(!pair.length)return;
 const cut=Math.round(W*split);
 ctx.fillStyle="#0b2f40";ctx.fillRect(0,0,W,H);
 ink.clearRect(0,0,W,H);
 for(let k=0;k<2;k++){
  const r=pair[k],start=k?cut:0,size=k?W-cut:cut;
  ctx.drawImage(r.canvas,start,0,size,H,start,0,size,H);
  const x=r.x[focus],y=r.y[focus];
  if(x>=start&&x<start+size){
   ink.beginPath();ink.arc(x,y,8*dp,0,2*Math.PI);
   ink.strokeStyle="#18363e";ink.lineWidth=4*dp;ink.stroke();
   ink.strokeStyle="#fffef2";ink.lineWidth=2*dp;ink.stroke();
   ink.beginPath();ink.arc(x,y,2.3*dp,0,2*Math.PI);
   ink.fillStyle="#ffdf63";ink.fill();
  }
 }
 $("grip").style.left=100*split+"%";
 $("handle").setAttribute("aria-label","Comparison boundary at "+Math.round(split*100)+"%. Use left or right arrows.");
}

function inspect(){
 if(!data||!pair.length)return;
 const {z,area,q,rec,st,xy,ice,eligible,wave,river,flag}=data;
 const i=focus,a=pair[0].key,b=pair[1].key;
 const diff=z[b][i]-z[a][i];
 $("number").textContent="#"+i;
 $("change").textContent=(Math.abs(diff)<.005?"0.00":val(diff))+" m";
 $("coordinates").textContent="B minus A · "+nfmt(xy[2*i]/1000,3)+" km east, "+nfmt(xy[2*i+1]/1000,3)+" km north";
 $("read").innerHTML=pair.map(({key},j)=>'<div><span class="tag '+(j?'b':'')+'">'+(j?'B':'A')+'</span>'+nfmt(z[key][i])+' m</div>').join("");
 const magnitude=Math.max(1,...z.map(x=>Math.abs(x[i]-st.sea)));
 $("sequence").replaceChildren();
 $("treatments").replaceChildren();

 names.forEach((name,k)=>{
  const row=document.createElement("button");
  const level=z[k][i];
  row.title="Show "+name+" on the right";
  row.className=k===b?"b":k===a?"a":"";
  row.innerHTML='<span>'+name+'</span><b>'+nfmt(level)+' m</b><em style="width:'+100*Math.abs(level-st.sea)/magnitude+'%"></em>';
  row.onclick=()=>{$("b").value=k;redraw()};
  $(k<5?"sequence":"treatments").appendChild(row)
 });
 const lines=["End sea level "+val(st.sea)+" m. Cell area "+nfmt(area[i],0)+" m²."];
 if(ice[i])lines.push("Ice thickness "+nfmt(ice[i]/100)+" m.");
 if(eligible[i]){
  lines.push("Opening receiver #"+rec[i]+" carries the route from this point. Upstream discharge "+nfmt(q[i]/31560000,3)+" m³/s.");
  lines.push("B "+((flag[i]&(1<<b))?"fails":"passes")+" the 8 cm test. Receiver minus donor "+val(z[b][rec[i]]-z[b][i])+" m.")
 }else{
  lines.push("Outside the original inland link test.")
 }
 if(river[i]+wave[i]>.00001)lines.push("Inherited input at this point included "+nfmt(river[i],0)+" m³ from rivers and "+nfmt(wave[i],0)+" m³ from waves.");
 $("packet").textContent=lines.join(" ");
 $("stats").innerHTML=pair.map(({key},j)=>{
  const d=st.details[key];
  return '<div><span class="tag '+(j?'b':'')+'">'+(j?'B':'A')+'</span><strong>'+nfmt(d.pct)+'% uphill</strong><small>'+nfmt(d.bad,0)+' of '+nfmt(d.eligible,0)+' links · peak '+nfmt(d.peak,0)+' m</small></div>'
 }).join("")
}

function schedule(){
 if(!pending)pending=requestAnimationFrame(()=>{pending=0;redraw()})
}
function fit(){
 if(!data)return;
 const {n,z,st,xy}=data,box=scene.getBoundingClientRect();
 let left=38400,right=0,low=38400,high=0;
 for(let i=0;i<n;i++){
  if(z[4][i]<=st.sea)continue;
  left=Math.min(left,xy[2*i]);right=Math.max(right,xy[2*i]);
  low=Math.min(low,xy[2*i+1]);high=Math.max(high,xy[2*i+1])
 }
 if(left>=right||low>=high){cx=cy=19200;zoom=1}
 else{
  cx=(left+right)/2;cy=(low+high)/2;
  const pad=Math.min(box.width/(right-left),box.height/(high-low));
  zoom=clamp(.80*38400*pad/Math.min(box.width,box.height),1,5.5);
  if($("tilt").checked){zoom*=.77;cy+=1800}
 }
 redraw()
}

function adjust(value,x=W/2,y=H/2){
 const next=clamp(value,.75,24),d=(1-zoom/next)/scale;
 cx=clamp(cx+(x-W/2)*d,0,38400);
 cy=clamp(cy-(y-H/2)*d/camera()[0],0,38400);
 zoom=next;schedule()
}
function jump(i){
 focus=i;cx=data.xy[2*i];cy=data.xy[2*i+1];
 zoom=3.7;split=.6;
 if($("tilt").checked)cy+=Math.max(0,data.z[+$("a").value][i]-data.st.sea)*4*camera()[1]/camera()[0];
 redraw()
}
$("feature").onclick=()=>{if(data){$("a").value=5;$("b").value=8;jump(data.st.focus)}};
$("river").onclick=()=>{
 if(!data)return;
 const bit=1<<Number($("b").value);
 let pick=-1,q=-1;
 for(let i=0;i<data.n;i++)if((data.flag[i]&bit)&&data.q[i]>q){q=data.q[i];pick=i}
 if(pick>=0){$("warn").checked=true;jump(pick)}
 else $("packet").textContent="No uphill links on the right-hand layer."
};
$("in").onclick=()=>adjust(zoom*1.5);
$("out").onclick=()=>adjust(zoom/1.5);
$("reset").onclick=fit;
$("swap").onclick=()=>{
 const k=$("a").value;
 $("a").value=$("b").value;$("b").value=k;redraw()
};
for(const key of ["a","b","net","warn","tilt"])$(key).onchange=redraw;
for(const key of ["seed","date"])$(key).onchange=()=>{
 document.body.dataset.ready="loading";pair=[];data=null;load()
};
const setCut=v=>{split=clamp(v,.035,.965);paint()};
const grip=$("handle");
grip.onpointerdown=e=>{grip.setPointerCapture(e.pointerId);e.preventDefault()};
grip.onpointermove=e=>{
 if(!grip.hasPointerCapture(e.pointerId))return;
 const rect=scene.getBoundingClientRect();
 setCut((e.clientX-rect.left)/rect.width)
};

grip.onkeydown=e=>{
 if(e.key==="ArrowLeft"||e.key==="ArrowRight"){
  setCut(split+(e.key==="ArrowRight"?.04:-.04));e.preventDefault()
 }
};
let pan=null;
scene.onpointerdown=e=>{
 if(!data||!pair.length)return;
 scene.setPointerCapture(e.pointerId);
 pan={id:e.pointerId,x:e.clientX,y:e.clientY,cx,cy,moved:false}
};
scene.onpointermove=e=>{
 if(!pan||e.pointerId!==pan.id)return;
 const u=e.clientX-pan.x,v=e.clientY-pan.y;
 if(Math.hypot(u,v)>4)pan.moved=true;
 if(pan.moved){
  cx=clamp(pan.cx-u*dp/scale,0,38400);
  cy=clamp(pan.cy+v*dp/(scale*camera()[0]),0,38400);
  schedule()
 }
};
scene.onpointerup=e=>{
 if(!pan||e.pointerId!==pan.id)return;
 if(!pan.moved&&pair.length){
  const rect=scene.getBoundingClientRect(),x=Math.floor((e.clientX-rect.left)*dp),y=Math.floor((e.clientY-rect.top)*dp);
  const side=pair[x<split*W?0:1];
  let near=side.closest[x+W*y];
  if(near>=0){
   let min=Infinity;
   for(let i=0;i<data.n;i++){
    const d=(x-side.x[i])**2+(y-side.y[i])**2;
    if(d<min&&(!$("tilt").checked||d<4)){near=i;min=d}
   }
   focus=near;paint();inspect()
  }
 }
 pan=null
};
scene.onpointercancel=()=>{pan=null};
scene.onwheel=e=>{
 if(!data)return;
 e.preventDefault();
 const rect=scene.getBoundingClientRect();
 adjust(zoom*Math.exp(-.0015*clamp(e.deltaY,-400,400)),(e.clientX-rect.left)*dp,(e.clientY-rect.top)*dp)
};

scene.onkeydown=e=>{
 if(!data)return;
 const jump=2200/zoom;
 switch(e.key){
 case "ArrowLeft":cx=Math.max(0,cx-jump);break;
 case "ArrowRight":cx=Math.min(38400,cx+jump);break;
 case "ArrowDown":cy=Math.max(0,cy-jump);break;
 case "ArrowUp":cy=Math.min(38400,cy+jump);break;
 case "+":case "=":adjust(zoom*1.4);break;
 case "-":adjust(zoom/1.4);break;
 default:return
 }
 e.preventDefault();schedule()
};
new ResizeObserver(schedule).observe($("frame"));
load();
