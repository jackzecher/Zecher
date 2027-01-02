'use strict';
const $=x=>document.getElementById(x),meta=JSON.parse($('meta').textContent);
const A={}, M=$('map'), g=M.getContext('2d'), L=$('line'), h=L.getContext('2d');
const fmt=(x,n=1)=>Number(x.toFixed(n)).toLocaleString('en',{maximumFractionDigits:n});
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const cuts=meta.cuts, n=meta.n, imgs={}, donors=new Int32Array(n).fill(-1);
const threshold=t=>{let k=cuts.indexOf(t);if(k<0)throw Error('class');return k+1};
const min8=threshold(.008),colors=['#9d7e7a','#7298ac','#64c8db','#8eecea','#ffcd80','#fff5d0'];
const bounds=[threshold(.008),threshold(.03),threshold(.1),threshold(1)];
const classes=['No flow','Under 8 L/s','8–30','30–100','100–1,000','≥1,000 L/s'];
const persistence=['Never','<20%','20–50%','50–80%','80–99%','Every day'];
const offset=Math.floor(Date.UTC(2001,3,1)/86400000);
function when(t){
 const dt=new Date((offset+t%365)*86400000);
 const m=dt.getUTCMonth();
 return [Math.floor(t/365)+1,dt.toLocaleDateString('en-GB',{month:'long',day:'numeric',timeZone:'UTC'}),['Summer','Autumn','Winter','Spring'][Math.floor(((m+1)%12)/3)]];
}
const display=v=>(v<=0?'0':v<.00001?'&lt;0.01':fmt(v<1?v*1000:v,2))+' <em>'+(v<1?'L/s':'m³/s')+'</em>';
function interval(c){
 if(c===0)return '0 <em>L/s</em>';
 const a=cuts[c-1],b=cuts[c];
 if(b<=.00001)return '&lt;0.01 <em>L/s</em>';
 const f=a<1?1000:1, digits=a*f<.1?4:a*f<1?3:a*f<10?2:a*f<100?1:0;
 return fmt(a*f,digits)+'–'+fmt(b*f,digits)+' <em>'+(f===1?'m³/s':'L/s')+'</em>';
}
let i=meta.source,t=0,ready=false,layer='today',base='terrain',cx=0,cy=0,hx,hy,scale=1,home=1,sw,sh,timer=0,redraw=0;
let selected=[],byId,seq=[],chartMax,chartMin,chartW,chartH,chartLeft=54;
function rate(j=i,time=t){return A.rates[n*time+j]}
function rgb(value){return !value?0:value<bounds[0]?1:value<bounds[1]?2:value<bounds[2]?3:value<bounds[3]?4:5}
function color(j){
 if(layer==='today')return rgb(rate(j));
 const a=A.annual[j],d=A.days[j];
 if(layer==='usual')return a===0?0:a<.008?1:a<.03?2:a<.1?3:a<1?4:5;
 return d===0?0:d<219?1:d<548?2:d<876?3:d<1095?4:5;
}
const sx=x=>sw/2+(x-cx)*scale, sy=y=>sh/2+(cy-y)*scale;
function fit(c,ctx){
 const r=Math.min(2,window.devicePixelRatio||1),w=c.clientWidth,H=c.clientHeight;
 if(c.width!==Math.round(w*r)||c.height!==Math.round(H*r)){c.width=Math.round(w*r);c.height=Math.round(H*r)}
 ctx.setTransform(r,0,0,r,0,0);return [w,H];
}
function size(){
 const f=scale/home;
 [sw,sh]=fit(M,g);[chartW,chartH]=fit(L,h);
 home=Math.min((sw-18)/(meta.width||21600),(sh-22)/(meta.height||21600));scale=home*f;
 if(ready){invalidate();plot()}
}
function fitIsland(){cx=hx;cy=hy;scale=home;invalidate()}
function confine(){scale=clamp(scale,home,home*100);cx=clamp(cx,-12800,12800);cy=clamp(cy,-12800,12800)}
function zoom(f,x=sw/2,y=sh/2){const old=scale;scale*=f;confine();cx+=(x-sw/2)*(1/old-1/scale);cy-=(y-sh/2)*(1/old-1/scale);confine();invalidate()}
function locate(){cx=A.x[i];cy=A.y[i];scale=Math.max(scale,home*9);confine();invalidate()}
function invalidate(){if(!redraw&&ready)redraw=requestAnimationFrame(draw)}
function draw(){
 redraw=0;const r=meta.raster,w=r.world*scale,x=sx(-r.world/2),y=sy(r.world/2);
 g.fillStyle='#062334';g.fillRect(0,0,sw,sh);
 g.globalAlpha=base==='terrain'?.59:.76;
 g.drawImage(imgs[base],x,y,w,w);g.globalAlpha=1;
 const groups=Array.from({length:6},()=>new Path2D()),z=Math.pow(scale/home,.29);
 const other=new Path2D();
 for(let j=0;j<n;j++){
  const x=sx(A.x[j]),y=sy(A.y[j]);
  if(x< -80||x>sw+80||y< -80||y>sh+80)continue;
  const p=A.mode[j]?other:groups[color(j)];p.moveTo(x,y);p.lineTo(sx(A.ex[j]),sy(A.ey[j]));
 }
 g.lineCap='round';g.lineJoin='round';
 const line=(p,c,l)=>{g.lineWidth=l;g.strokeStyle=c;g.stroke(p)};
 for(let k=0;k<6;k++)line(groups[k],colors[k],[.73,.76,.94,1.18,1.64,2.18][k]*z);
 g.setLineDash([3,2]);line(other,'#eee9df',z);g.setLineDash([]);
 const track=new Path2D();for(let j of selected){track.moveTo(sx(A.x[j]),sy(A.y[j]));track.lineTo(sx(A.ex[j]),sy(A.ey[j]))}
 line(track,'#071820ae',4*z);g.setLineDash([1,5]);line(track,'#fffaf0',Math.min(2.2,1.6*z));g.setLineDash([]);
 const X=sx(A.x[i]),Y=sy(A.y[i]);g.beginPath();g.arc(X,Y,7,0,Math.PI*2);
 g.fillStyle='#101b29';g.fill();g.strokeStyle='#fff';g.lineWidth=1.6;g.stroke();
 g.fillStyle='#ffca79';g.beginPath();g.arc(X,Y,4,0,Math.PI*2);g.fill();
 const a=Math.log10(94/scale),b=10**Math.floor(a),k=b*([1,2,5].filter(v=>v*b*scale<95).pop()||1);
 $('scale').style.setProperty('--bar',k*scale+'px');$('scale').textContent=(k>=1000?fmt(k/1000)+' km':fmt(k)+' m')+'   N ↑';
}
function tickX(d){return chartLeft+d*(chartW-chartLeft-9)/1094}
function plot(){
 if(!ready)return;
 const floor=chartH-23,top=10;
 const yy=j=>j===0?floor:floor-5-(floor-5-top)*clamp((Math.log10(Math.max(.0001,cuts[j-1]))+4)/(chartMax+4),0,1);
 h.clearRect(0,0,chartW,chartH);h.font='11px system-ui';h.textAlign='right';
 const grid=(x,y,a,b,c,w=1)=>{h.strokeStyle=c;h.lineWidth=w;h.beginPath();h.moveTo(x,y);h.lineTo(a,b);h.stroke()};
 const ticks=[.001,.008,.1,1,10,100].filter(v=>v<=10**chartMax);
 for(const v of ticks){
   const y=yy(threshold(v));grid(chartLeft,y,chartW-9,y,v===.008?'#427568':'#28424c');
   h.fillStyle=v===.008?'#9fe5c5':'#a3bdc3';
   h.fillText(v<1?String(v*1000)+' L/s':String(v)+' m³/s',chartLeft-6,y+4);
 }
 h.textAlign='left';
 for(let j of [0,365,730]){
  let x=tickX(j);grid(x,top,x,floor,'#415963');h.fillStyle='#a9c4c9';h.fillText('Year '+(j/365+1),x+3,chartH-5)
 }
 const col=h.createLinearGradient(0,top,0,floor);
 col.addColorStop(0,'#70f8e6ac');col.addColorStop(1,'#60eacc0b');
 h.beginPath();h.moveTo(chartLeft,floor);
 for(let j=0;j<1095;j++)h.lineTo(tickX(j),yy(seq[j]));
 h.lineTo(tickX(1094),floor);h.closePath();h.fillStyle=col;h.fill();h.strokeStyle='#91ddcc';h.lineWidth=.92;h.stroke();
 grid(tickX(t),3,tickX(t),floor,'#ffc571',1.4);h.fillStyle='#ffd28d';h.beginPath();h.arc(tickX(t),yy(seq[t]),3,0,2*Math.PI);h.fill();
}
function update(day){
 t=clamp(day,0,1094);$('day').value=t;
 const [year,date,season]=when(t);
 $('clock').textContent='Day '+(t+1)+' of 1,095';$('ith').textContent='Year '+year+'   /   '+season;
 $('date').textContent=date;
 $('place').textContent=date+'   ·   Y'+year+'   ·   '+(layer==='today'?'Daily':layer==='usual'?'Annual':'Persistence');
 for(let [id,x] of [['rain',A.precip[t]],['melt',A.snowmelt[t]]])$(''+id).innerHTML=fmt(1000*x/meta.land,2)+' <em>mm</em>';
 $('ocean').innerHTML=display(A.ocean[t]/86400);
 $('net').textContent=fmt(A.length[t]/1e3)+' km ≥8 L/s today';
 $('q').innerHTML=interval(rate());
 plot();invalidate();
}
function choose(j,focus=false){
 if(!(j>=0&&j<n))return;
 i=j;selected=[];
 for(let k=i;k>=0;k=donors[k]){selected.push(k);if(selected.length>n)throw Error('upstream cycle')}
 for(let k=A.rc[i];k>=0;k=A.rc[k]){selected.push(k);if(selected.length>n)throw Error('cycle')}
 seq=Array.from({length:1095},(_,u)=>rate(i,u));
 chartMax=Math.max(-1,Math.ceil(Math.log10(A.peak[i]||.01)));
 let name='Node '+A.id[i];$('who').textContent=name;
 $('custom').textContent=name;$('sites').value=String(j);
 if($('sites').value==='')$('sites').value='current';
 $('type').textContent=['Surface','Ice link','Pond link'][A.mode[j]]||'Link';
 $('siteid').textContent='Bed '+fmt(A.z[i])+' m  ·  '+fmt(A.area[i],3)+' km² upstream';
 $('avg').innerHTML=display(A.mean[i]);$('annual').innerHTML=display(A.annual[i]);$('peak').innerHTML=display(A.peak[i]);
 $('zero').textContent=fmt(A.zero[i],0);
 $('persist').textContent=fmt(A.days[i],0)+' days at or above 8 L/s ('+fmt(100*A.days[i]/1095)+'%)';
 $('reach').style.width=A.days[i]/1095*100+'%';
 $('up').disabled=donors[i]<0;$('down').disabled=A.rc[i]<0;
 $('msg').textContent='';update(t);if(focus)locate();
}
function setLayer(id){
 layer=id;for(let k of ['today','usual','freq'])$(k).setAttribute('aria-pressed',String(k===id));
 $('key').replaceChildren(...(id==='freq'?persistence:classes).map((v,i)=>{let a=document.createElement('span');a.style.setProperty('--c',colors[i]);a.textContent=v;return a}));
 invalidate()
}
function stop(){clearInterval(timer);timer=0;$('play').textContent='▶ Play'}
function play(){stop();$('play').textContent='Ⅱ Pause';timer=setInterval(()=>update((t+1)%1095),1000/Number($('speed').value))}
function seek(j){stop();update(j)}
function pick(px,py){
 const x=cx+(px-sw/2)/scale,y=cy-(py-sh/2)/scale;
 let best=Infinity,id=-1;
 for(let k=0;k<n;k++){
   const ax=A.x[k],ay=A.y[k],vx=A.ex[k]-ax,vy=A.ey[k]-ay;
   const f=clamp(((x-ax)*vx+(y-ay)*vy)/Math.max(1e-9,vx*vx+vy*vy),0,1);
   const dist=(ax+f*vx-x)**2+(ay+f*vy-y)**2;
   if(dist<best){best=dist;id=k}
 }
 choose(id);
 if(Math.sqrt(best)*scale>14)$('msg').textContent='Nearest observation is '+fmt(Math.sqrt(best),0)+' m from the tap.';
}
function pointer(){
 let pair=new Map(),drag=0,pinched=false;
 function pt(e){const r=M.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
 function distance(){const [a,b]=[...pair.values()];return Math.hypot(a[0]-b[0],a[1]-b[1])}
 M.onpointerdown=e=>{M.setPointerCapture(e.pointerId);pair.set(e.pointerId,pt(e));drag=0;pinched=pair.size>1};
 M.onpointermove=e=>{
  if(!pair.has(e.pointerId))return;
  const [x,y]=pt(e),[a,b]=pair.get(e.pointerId),old=pair.size===2?distance():0;
  pair.set(e.pointerId,[x,y]);
  if(old>0){const [u,v]=[...pair.values()];zoom(distance()/old,(u[0]+v[0])/2,(u[1]+v[1])/2)}
  else if(pair.size===1){cx-=(x-a)/scale;cy+=(y-b)/scale;confine();invalidate()}
  drag+=Math.hypot(x-a,y-b)
 };
 M.onpointerup=e=>{if(pair.size===1&&drag<5&&!pinched)pick(...pt(e));pair.delete(e.pointerId)};
 M.onpointercancel=e=>pair.delete(e.pointerId);
 M.onwheel=e=>{e.preventDefault();zoom(Math.exp(-clamp(e.deltaY,-100,100)*.003),...pt(e))};
 M.onkeydown=e=>{
  if(!['ArrowUp','ArrowDown','ArrowRight','ArrowLeft','+','-','=','Home','Enter'].includes(e.key))return;
  e.preventDefault();if(e.key==='Enter')pick(sw/2,sh/2);
  else if(e.key==='Home')fitIsland();
  else if(e.key.startsWith('Arrow')){
   cx+=((e.key==='ArrowRight')-(e.key==='ArrowLeft'))*54/scale;
   cy+=((e.key==='ArrowUp')-(e.key==='ArrowDown'))*54/scale;confine();invalidate()
  }else zoom(e.key==='-'?.8:1.25)
 };
 const scrub=e=>seek(Math.round((e.clientX-L.getBoundingClientRect().left-chartLeft)*1094/(chartW-chartLeft-9)));
 L.onpointerdown=e=>{L.setPointerCapture(e.pointerId);scrub(e)};
 L.onpointermove=e=>{if(L.hasPointerCapture(e.pointerId))scrub(e)};
}
function connect(){
 for(let k of ['today','usual','freq'])$(k).onclick=()=>setLayer(k);
 $('relief').onclick=()=>{base=base==='terrain'?'cover':'terrain';$('relief').textContent=base==='terrain'?'Land cover':'Relief';invalidate()};
 $('add').onclick=()=>zoom(1.6);$('sub').onclick=()=>zoom(1/1.6);$('home').onclick=fitIsland;
 $('day').oninput=e=>seek(Number(e.target.value));$('back').onclick=()=>seek(t-1);$('next').onclick=()=>seek(t+1);
 $('biggest').onclick=()=>seek(A.ocean.indexOf(Math.max(...A.ocean)));
 $('speed').onchange=()=>{if(timer)play()};$('play').onclick=()=>timer?stop():play();
 $('locate').onclick=locate;$('low').onclick=()=>seek(seq.indexOf(Math.min(...seq)));$('top').onclick=()=>seek(A.peakdate[i]);
 $('nextwet').onclick=()=>{
  stop();for(let k=1;k<1095;k++){
   let u=(t+k)%1095;if(u!==0&&seq[u]>=min8&&seq[u-1]<min8){$('msg').textContent='';return update(u)}
  }$('msg').textContent='No other upward crossing of 8 L/s in these three years.'
 };
 $('up').onclick=()=>choose(donors[i],true);$('down').onclick=()=>choose(A.rc[i],true);
 $('sites').onchange=e=>{if(e.target.value!=='current')choose(Number(e.target.value))};
 $('find').onsubmit=e=>{e.preventDefault();const v=$('node').value.trim(),id=byId.get(Number(v));if(!/^\d+$/.test(v)||id===undefined)return $('msg').textContent='This node has no archived daily record.';choose(id,true)};
 $('about').onclick=()=>{stop();$('help').showModal()};$('close').onclick=()=>$('help').close();
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
 pointer();new ResizeObserver(size).observe($('space'));window.addEventListener('resize',size)
}
function blob(id,t){
 const src=[];
 for(let elem of document.querySelectorAll('script[data-id="'+id+'"]')){
  let s=atob(elem.textContent);let b=new Uint8Array(s.length);
  for(let j=0;j<b.length;j++)b[j]=s.charCodeAt(j);src.push(b);elem.remove();
 }
 return new Blob(src,{type:t})
}
async function run(){
 if(!window.DecompressionStream)throw Error('Use a current offline browser with gzip decompression.');
 for(let k of ['terrain','cover'])imgs[k]=await createImageBitmap(blob(k,'image/webp'));
 const gz=blob('data','application/gzip');
 const buffer=await new Response(gz.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 if(buffer.byteLength!==meta.bytes)throw Error('The archive was truncated.');
 for(let [key,[p,k,kind]] of Object.entries(meta.entries))A[key]=new ({'<f4':Float32Array,'<i4':Int32Array,'u1':Uint8Array})[kind](buffer,p,k);
 if(A.rates.length!==n*1095)throw Error('Date mismatch');
 byId=new Map();
 for(let j=0;j<n;j++){
  byId.set(A.id[j],j);const k=A.rc[j];
  if(k>=0&&(donors[k]<0||A.annual[j]>A.annual[donors[k]]))donors[k]=j
 }
 let range=b=>[Math.min(...b),Math.max(...b)], [l,r]=range(A.x),[s,u]=range(A.y);
 hx=(l+r)/2;hy=(s+u)/2;meta.width=(r-l)*1.11;meta.height=(u-s)*1.11;
 const option=(v,str)=>{let x=new Option(str,v);$('sites').add(x);return x};
 option(i,'Largest flow at a mapped start');if(meta.maximum!==i&&!meta.outlets.includes(meta.maximum))option(meta.maximum,'Largest daily station flow');
 for(let [k,j] of meta.outlets.entries())option(j,'Outlet '+(k+1)+'   /   Node '+A.id[j]+(j===meta.maximum?'   ·   peak':''));
 option('current','Other station').id='custom';
 $('nobs').textContent=fmt(n,0);$('hash').textContent=meta.raster.identity;
 setLayer('today');size();ready=true;
 t=Math.min(1094,Math.max(0,A.peakdate[i]-2));fitIsland();choose(i);
 connect();$('loading').style.display='none'
}
run().catch(e=>{$('loading').textContent='Unable to load. '+e.message;console.error(e)});
