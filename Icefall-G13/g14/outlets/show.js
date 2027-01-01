'use strict';
const $=s=>document.getElementById(s), all=s=>[...document.querySelectorAll(s)], clip=(v,a,b)=>Math.max(a,Math.min(b,v));
const colors=['#c46827','#087b77','#7e59b2'];
const bytes=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0));
const fmt=(x,n=3)=>x===0?'0':x.toLocaleString('en-US',{maximumSignificantDigits:n});
const units=x=>x===0?'0 L/s':x<1?fmt(x*1000)+' L/s':fmt(x)+' m³/s';
const mm=x=>x>=1?fmt(x)+' m':fmt(x*1000)+' mm';
let data,seed,sites,b,mode=0,day=54,series,flags,img,loc=[],timer;
const val=(j,t=day)=>series[t*6+j];
const comb=(a,z,f)=>a.map((x,i)=>x+f*(z[i]-x));
const cross=(a,z,h)=>comb(a,z,(h-a[2])/(z[2]-a[2]));
function cut(poly,h){
 let out=[],line=[];
 for(let i=0;i<poly.length;i++){
  const a=poly[i],z=poly[(i+1)%poly.length];
  if(a[2]<=h)out.push(a);
  if((a[2]<=h)!==(z[2]<=h)){let c=cross(a,z,h);out.push(c);line.push(c)}
 }
 return [out,line];
}
function fit(id){
 const canvas=$(id),w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(2,devicePixelRatio||1),c=canvas.getContext('2d');
 if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)}
 c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,w,h);c.lineJoin='round';c.lineCap='round';c.font='11px system-ui';
 return [c,w,h];
}
function path(c,p,fill,line,width=1,loop=false){
 if(p.length<2)return;
 c.beginPath();c.moveTo(p[0][0],p[0][1]);for(let i=1;i<p.length;i++)c.lineTo(p[i][0],p[i][1]);
 if(loop)c.closePath();if(fill){c.fillStyle=fill;c.fill()}if(line){c.strokeStyle=line;c.lineWidth=width;c.stroke()}
}
function dot(c,x,y,r,color){
 c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
}
function island(){
 const [c,w,h]=fit('map'),d=Math.min(w,h)*1.13;
 c.save();c.globalAlpha=.62;c.drawImage(img,(w-d)/2,(h-d)/2,d,d);c.restore();
 loc=sites.map(m=>{let [x,y]=m.xyz[m.s];return [w/2+x*d/25600,h/2-y*d/25600]});
 for(let [x,y] of loc)dot(c,x,y,w<165?1:1.4,'#8cede7ae');
 const [x,y]=loc[sites.indexOf(b)];
 dot(c,x,y,7,'#102127');dot(c,x,y,5,'#fff');dot(c,x,y,3.5,'#f18837');
}
function nice(span){
 const q=Math.pow(10,Math.floor(Math.log10(span)));
 return [1,2,5,10].find(m=>q*m>=span)*q;
}
function pond(H){
 const [c,w,h]=fit('water'),D=b.xyz;
 const X=D.map(p=>p[0]),Y=D.map(p=>p[1]),Z=D.map(p=>p[2]);
 const minX=Math.min(...X),maxX=Math.max(...X),minY=Math.min(...Y),maxY=Math.max(...Y),minZ=Math.min(...Z),maxZ=Math.max(...Z);
 const k=Math.min((w-50)/(maxX-minX),(h-103)/(maxY-minY));
 const at=([x,y])=>[w/2+(x-(minX+maxX)/2)*k,h/2+7-(y-(minY+maxY)/2)*k];
 const scale=nice(42/k);
 for(let x=Math.floor((minX-w/k)/scale)*scale;x<maxX+w/k;x+=scale){
  let l=at([x,0])[0];path(c,[[l,0],[l,h]],null,'#c5f6f609');
 }
 for(let y=Math.floor((minY-h/k)/scale)*scale;y<maxY+h/k;y+=scale){
  let l=at([0,y])[1];path(c,[[0,l],[w,l]],null,'#c5f6f609');
 }
 const dz=nice((maxZ-minZ)/15);
 for(const f of b.faces){
  const a=f.map(i=>D[i]),[u,v,r]=a,A=a.map(at);
  const p=v[0]-u[0],q=v[1]-u[1],s=r[0]-u[0],t=r[1]-u[1];
  const dx=((v[2]-u[2])*t-(r[2]-u[2])*q)/(p*t-q*s),dy=((r[2]-u[2])*p-(v[2]-u[2])*s)/(p*t-q*s);
  const shade=(dx-dy+.12)/Math.hypot(.2,dx,dy);
  const col='hsl(41 20% '+clip(51+shade*18,24,83)+'%)';
  path(c,A,col,col,1,true);
  const [wet]=cut(a,H);
  if(wet.length>2){
   const grad=c.createLinearGradient(0,0,Math.max(1,w*.4),h);
   grad.addColorStop(0,'#56cec2');grad.addColorStop(1,'#147098');
   path(c,wet.map(at),grad,grad,1,true);
  }
 }
 let isolines=0;
 for(const f of b.faces){
  const a=f.map(i=>D[i]);
  for(let z=Math.ceil(minZ/dz)*dz;z<maxZ;z+=dz){
   const line=cut(a,z)[1].map(at);
   if(line.length===2){path(c,line,null,z>H?'#45372455':'#053e576b',.85);isolines++}
  }
  if($('mesh').checked)path(c,a.map(at),null,'#071c3299',.9,true);
  path(c,cut(a,H)[1].map(at),null,'#b6fff3',1.8);
 }
 let length=0;
 for(let [i,j] of b.rim){
  let a=D[i],r=D[j];if(a[2]>r[2])[a,r]=[r,a];
  path(c,[at(a),at(r)],null,'#ebe1cabb',1.15);
  if(H>a[2]){
   const v=r[2]<=H?r:cross(a,r,H);
   length+=Math.hypot(v[0]-a[0],v[1]-a[1]);
   path(c,[at(a),at(v)],null,'#ffad51',4);
  }
 }
 const [x,y]=at(D[b.s]);
 path(c,[[x,y-6],[x+6,y],[x,y+6],[x-6,y]],'#fff','#142934',1.6,true);
 c.fillStyle='#bed5d5';c.textAlign='center';c.fillText('N',w-26,16);
 path(c,[[w-26,21],[w-22,36],[w-26,33],[w-30,36]],'#e1f1ef',null);
 const a=16,l=scale*k;
 path(c,[[a,h-38],[a,h-34],[a+l,h-34],[a+l,h-38]],null,'#e1f1ef',1.3);
 c.fillText(fmt(scale)+' m',a+l/2,h-41);
 $('alt').innerHTML='+'+mm(H)+'<small>above spill · '+fmt(length)+' m open</small>';
 $('foot').textContent=fmt(dz)+' m contours  ·  '+b.faces.length+' triangles';
 return {length,isolines};
}
function profile(H){
 const [c,w,h]=fit('profile'),s=b.xyz[b.s];
 const arms=b.rim.filter(k=>k.includes(b.s)).map(k=>b.xyz[k[0]===b.s?k[1]:k[0]]).sort((a,z)=>a[2]-z[2]);
 const [l,r]=arms.map(a=>Math.hypot(a[0]-s[0],a[1]-s[1]));
 const top=Math.max(1.e-4,1.3*H,Math.min(.8,Math.max(arms[0][2],arms[1][2])));
 const ax=p=>5+(w-10)*(l+p)/(l+r),ay=z=>h-19-(h-36)*z/top;
 c.save();c.beginPath();c.rect(4,13,w-8,h-31);c.clip();
 c.fillStyle='#c8f1ed';c.fillRect(5,ay(H),w-10,h-19-ay(H));
 path(c,[[ax(-l),h],[ax(-l),ay(arms[0][2])],[ax(0),ay(0)],[ax(r),ay(arms[1][2])],[ax(r),h]],'#d9d2bd','#776b52',1.5,true);
 path(c,[[ax(-l),ay(H)],[ax(r),ay(H)]],null,'#007f85',1.45);
 c.restore();dot(c,ax(0),ay(0),3,'#14394a');
 c.fillStyle='#526569';c.fillText('+'+mm(top),5,11);
 c.textAlign='right';c.fillText(fmt(l+r)+' m span',w-4,h-3);
 c.textAlign='left';c.fillText('Sill 0',4,h-3);
 $('detail').textContent=(arms.length>2?'Two lowest of '+arms.length+' edges. ':'Two adjoining edges. ')+'Height and distance use different scales. The capacity test includes all '+b.rim.length+' rim edges.';
}
function hydro(){
 const [c,w,h]=fit('series'),W=w-70,x=t=>64+t*W/364,cols=b.groups===1?[1,2,5]:[5],v=[];
 for(let j of cols)for(let t=0;t<365;t++)if(val(j,t)>0)v.push(val(j,t)*1000);
 const lo=v.length?Math.floor(Math.log10(Math.min(...v))):0,hi=Math.max(lo+1,v.length?Math.ceil(Math.log10(Math.max(...v))):1);
 const y=r=>r<=0?h-7:10+(h-31)*(hi-Math.log10(r*1000))/(hi-lo);
 c.fillStyle='#e9edec';c.fillRect(x(0),6,x(29.5)-x(0),h-12);
 c.fillStyle='#536970';c.textAlign='right';c.font='10px system-ui';
 const step=Math.ceil((hi-lo)/4);
 for(let j=hi;j>=lo;j-=step){
  let Y=y(10**j/1000);path(c,[[x(0),Y],[x(364),Y]],null,'#dbe5e2');
  c.fillText((j>4||j< -2?'1e'+j:fmt(10**j))+' L/s',57,Y+3);
 }
 c.fillText('0',57,h-4);
 for(let j of cols){
  let line=[];for(let t=0;t<365;t++)line.push([x(t),y(val(j,t))]);
  path(c,line,null,colors[[1,2,5].indexOf(j)],1.3);
 }
 path(c,[[x(day),5],[x(day),h-5]],null,'#092733',1.4);
 for(let j of cols){dot(c,x(day),y(val(j)),4.2,'white');dot(c,x(day),y(val(j)),3,colors[[1,2,5].indexOf(j)])}
}
function draw(){
 const single=b.groups===1,fail=single&&flags[day],q=val(1),ideal=val(2),trial=val(5);
 if(!single)mode=4;
 const H=val(mode);
 for(let btn of all('#switch button')){
  btn.disabled=!single&&btn.dataset.mode!=='4';btn.classList.toggle('on',Number(btn.dataset.mode)===mode);
  btn.setAttribute('aria-pressed',btn.classList.contains('on'));
 }
 $('date').textContent='Day '+String(day).padStart(3,'0');$('day').value=day;
 $('verdict').textContent=!single?'Trial only':!q?'No release':fail?'Shortfall':'Within limit';
 $('verdict').className=fail?'warn':'';
 const Q=[q,ideal,trial],labels=['S1 rated','Ideal at S1 head','S5 trial'];
 $('amt').innerHTML=labels.map((l,i)=>'<div class="row"><span>'+l+'</span><b>'+(!single&&i!==2?'—':units(Q[i]))+'</b></div><div class="track"><div style="background:'+colors[i]+';width:'+(100*Q[i]/Math.max(1e-50,...Q))+'%"></div></div>').join('');
 $('ratio').innerHTML=!single?'This basin has '+b.groups+' original groups. A unique S1 level cannot be recovered.':!q?'S1 reports no release. The zero excess plane shows spill level.':fail?'<strong>'+fmt(q/ideal)+'× the limit.</strong> Even ideal outflow needs at least '+mm(val(3)-val(0))+' more head.':'<strong>Within the upper bound.</strong> Friction, backwater or a blocked path could still limit outflow.';
 $('annual').textContent=!single?'No unique S1 comparison.':b.fail+' of '+b.days+' days at ≥30 L/s exceed the ideal limit after day 29.';
 pond(H);profile(H);hydro();
}
function select(id){
 b=sites.find(p=>p.id===Number(id));if(!b)throw Error('unknown site');
 $('basin').value=b.id;series=new Float64Array(bytes(b.series).buffer);flags=bytes(b.flags);
 $('code').textContent='Basin '+b.id;
 $('info').innerHTML=[['Spill',fmt(b.level,5)+' m'],['Area at spill',fmt(b.area)+' m²'],['Storage',fmt(b.vol)+' m³'],['S1 groups',b.groups]].map(([k,v])=>'<div class="row"><span>'+k+'</span><b>'+v+'</b></div>').join('');
 $('down').disabled=b.next==='sea';$('down').textContent=b.next==='sea'?'Drains to sea':'Downstream → '+b.next;
 mode=b.groups===1?0:4;island();draw();
}
async function openIsland(key,id){
 const image=new Image();image.src='data:image/jpeg;base64,'+data[key].img;await image.decode();
 seed=String(key);img=image;sites=data[key].sites;
 for(let btn of all('#seeds button')){btn.classList.toggle('on',btn.dataset.seed===seed);btn.setAttribute('aria-pressed',btn.dataset.seed===seed)}
 $('listing').textContent=sites.length+' basins';
 $('basin').replaceChildren(...sites.map(p=>new Option(p.id,p.id)));select(id||(+key===281115?93173:193556));
}
function setDay(t){day=clip(Math.round(t),0,364);draw()}
function stop(){clearInterval(timer);timer=null;$('play').textContent='▶';$('play').setAttribute('aria-label','Animate year')}
async function start(){
 const gz=bytes($('bundle').textContent);$('bundle').remove();
 const raw=new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'));
 data=await new Response(raw).json();
 $('load').hidden=true;$('all').hidden=false;
 await openIsland('281115');
 $('basin').onchange=e=>select(e.target.value);
 for(let btn of all('[data-seed]'))btn.onclick=()=>openIsland(btn.dataset.seed);
 for(let btn of all('[data-mode]'))btn.onclick=()=>{mode=+btn.dataset.mode;draw()};
 for(let btn of all('[data-date]'))btn.onclick=()=>{stop();setDay(+btn.dataset.date)};
 for(let btn of all('[data-find]'))btn.onclick=async()=>{stop();await openIsland(...btn.dataset.find.split('/'));setDay(54);$('top').scrollIntoView()};
 $('down').onclick=()=>{if(b.next!=='sea')select(b.next)};
 $('prev').onclick=()=>select(sites[(sites.indexOf(b)-1+sites.length)%sites.length].id);
 $('next').onclick=()=>select(sites[(sites.indexOf(b)+1)%sites.length].id);
 $('play').onclick=()=>{if(timer)stop();else{$('play').textContent='Ⅱ';$('play').setAttribute('aria-label','Pause animation');timer=setInterval(()=>setDay((day+1)%365),180)}};
 $('day').oninput=e=>{stop();setDay(+e.target.value)};
 $('mesh').onchange=draw;
 $('series').onpointerdown=e=>{stop();const w=e.currentTarget.clientWidth;setDay(364*(e.offsetX-64)/(w-70))};
 $('map').onclick=e=>{let j=0,best=Infinity;for(let i=0;i<loc.length;i++){
  const d=Math.hypot(e.offsetX-loc[i][0],e.offsetY-loc[i][1]);if(d<best){best=d;j=i}
 }select(sites[j].id)};
 let frame;window.onresize=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{island();draw()})};
 document.documentElement.dataset.ready='true';
}
start().catch(e=>{$('load').hidden=false;$('load').textContent='The survey could not open. Use a current desktop browser with offline gzip support. '+e;console.error(e)});
