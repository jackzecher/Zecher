const $=id=>document.getElementById(id);
const meta=JSON.parse($('metadata').textContent);
const map=$('map'), ctx=map.getContext('2d'), plot=$('plot'), chart=plot.getContext('2d');
const km=m=>(m/1000).toLocaleString('en',{maximumFractionDigits:2})+' km';
const pretty=(x,d=2)=>(Math.abs(x)<.5*10**(-d)?0:x).toLocaleString('en',{maximumFractionDigits:d});
const pct=(u,v)=>v<=0?'—':u<=0?'0%':u/v<.0005?'<0.1%':pretty(100*u/v,1)+'%';
const flow=v=>v<=0?['0','L/s']:v<1?[v<.00001?'<0.01':pretty(v*1000,2),'L/s']:[pretty(v,3),'m³/s'];
const area=v=>v<1e5?[pretty(v,0),'m²']:[pretty(v/1e6,2),'km²'];
const value=([q,u])=>q+' <span>'+u+'</span>';
const clip=(v,a,b)=>Math.max(a,Math.min(v,b));
const palette=meta.raster.palette;
const layers={habitat:Object.entries(palette).map(([name,rgb])=>[name==='wet'?'Wetland':name[0].toUpperCase()+name.slice(1),'rgb('+rgb+')']),
 nw:[['Sea level','#88978d'],['250 m','#bebea3'],['700 m','#c6b094'],['1,300 m','#d9cfbb']],
 sediment:[['Exposed','#454b58'],['0.5 m','#98846d'],['2 m','#cfa56a'],['10 m','#e9c991'],['50 m','#f4e5bb'],['150 m','#fcf8df']]};
layers.ne=layers.nw;
let M,d,site,cx=19200,cy=19200,bound=22000,homeX=cx,homeY=cy;
let W=0,H=0,scale=.02,ratio=1,base=0,frame=0,selected=0,plotXY=[],toastTimer;
const img={}, layersOn={rivers:true,origin:true};
const legend=()=>{
  const parts=[...layers[$('layer').value]];
  if(layersOn.origin)parts.push(['Catchment','#92edcf'],['Imported','#ffc254']);
  $('legend').replaceChildren(...parts.map(([label,c])=>{
    const s=document.createElement('span'),dot=document.createElement('i');
    dot.style.background=c;s.append(dot,label);return s;
  }));
};
function notify(t){
  clearTimeout(toastTimer); $('toast').textContent=t; $('toast').style.display='block';
  toastTimer=setTimeout(()=>$('toast').style.display='none',2800);
}
function fit(canvas,g){
  const w=canvas.clientWidth,h=canvas.clientHeight;
  const r=Math.min(devicePixelRatio||1,2);
  if(canvas.width!==Math.round(w*r)||canvas.height!==Math.round(h*r)){
    canvas.width=Math.round(w*r);canvas.height=Math.round(h*r);
  }
  g.setTransform(r,0,0,r,0,0);return [w,h,r];
}
function reflow(){
  const zoom=base?scale/base:1;
  [W,H,ratio]=fit(map,ctx);
  base=Math.min((W-26)/bound,(H-35)/bound);
  scale=base*zoom;
  if(site){renderProfile();invalidate()}
}
const sx=x=>W/2+(x-cx)*scale,sy=y=>H/2+(cy-y)*scale;
function screen(i){return [sx(d.x[i]),sy(d.y[i])]}
function goHome(){cx=homeX;cy=homeY;scale=base;invalidate()}
function keepInFrame(){
  cx=clip(cx,M.C,M.C+M.S);cy=clip(cy,M.C,M.C+M.S);
  scale=clip(scale,base,Math.max(1.25,base*24));
}
function zoom(k,u=W/2,v=H/2){
  const a=scale;scale*=k;keepInFrame();
  cx+=(u-W/2)*(1/a-1/scale);cy-=(v-H/2)*(1/a-1/scale);
  keepInFrame();invalidate();
}
function focus(i=site.index,min=.16){
  cx=d.x[i];cy=d.y[i];scale=Math.max(scale,min);keepInFrame();invalidate();
}
function invalidate(){
  if(!frame)frame=requestAnimationFrame(()=>{frame=0;if(site)paint()});
}
let sourceLayer;
function source(){
  // An occupancy map of actual native samples, not a filled elevation contour.
  const span=M.S, pixels=1536, res=pixels/span;
  const grid=sourceLayer||document.createElement('canvas');
  grid.width=grid.height=pixels;
  const gpu=grid.getContext('2d');
  const active=[];

  for(let i=0;i<M.n;i++){
    const local=site.hit[i];
    const share=i<M.active&&d.src[i]>0?site.delivery[i]:0;
    if((!local||d.type[i]===3) && share<1e-5)continue;
    const x=(d.x[i]-M.C)*res,y=(M.C+span-d.y[i])*res;
    if(local){
      gpu.fillStyle='rgba(128,251,208,.35)';
      const size=Math.max(1,Math.sqrt(d.cell[i])*res);
      gpu.fillRect(x-size/2,y-size/2,size,size);

    } else active.push([x,y,share]);
  }
  gpu.fillStyle='#ffb639';
  for(const [x,y,p] of active){
    gpu.globalAlpha=Math.min(1,Math.pow(p,.45));gpu.fillRect(x-.9,y-.9,1.8,1.8);
  }
  gpu.globalAlpha=1;
  sourceLayer=grid;

}
function rivers(){
  const buckets=Array.from({length:4},()=>new Path2D());
  const a=cx-W/(2*scale)-100,b=cx+W/(2*scale)+100,c=cy-H/(2*scale)-100,e=cy+H/(2*scale)+100;
  for(const i of M.draw){
    if(d.x[i]<a||d.x[i]>b||d.y[i]<c||d.y[i]>e)continue;
    const q=d.q[i], j=d.rec[i];
    const p=buckets[q<.03?0:q<.1?1:q<.5?2:3];
    p.moveTo(sx(d.x[i]),sy(d.y[i]));p.lineTo(sx(d.x[j]),sy(d.y[j]));
  }
  const r=clip(Math.sqrt(scale/.036),.8,2.2);
  ctx.lineCap='round';ctx.lineJoin='round';
  for(let k=0;k<4;k++){
    ctx.strokeStyle='#14465a';ctx.globalAlpha=[.42,.66,.8,.94][k];
    ctx.lineWidth=[.75,1.2,1.9,2.7][k]*r;ctx.stroke(buckets[k]);
  }
  for(let k=0;k<4;k++){
    ctx.strokeStyle='#8ce0e8';ctx.globalAlpha=[.72,.9,1,1][k];
    ctx.lineWidth=[.42,.68,1.14,1.7][k]*r;ctx.stroke(buckets[k]);
  }
  ctx.globalAlpha=1;
}
function line(ids){
  ctx.beginPath();
  for(let k=0;k<ids.length;k++){
    const i=ids[k],x=sx(d.x[i]),y=sy(d.y[i]);
    if(k)ctx.lineTo(x,y);else ctx.moveTo(x,y);
  }
  ctx.strokeStyle='#143d42';ctx.lineWidth=4;ctx.stroke();
  ctx.strokeStyle='#ffdfa0';ctx.lineWidth=2.15;ctx.stroke();
}
function paint(){
  ctx.setTransform(ratio,0,0,ratio,0,0);
  ctx.fillStyle='#0c1f2f';ctx.fillRect(0,0,W,H);
  const x=sx(M.C),y=sy(M.C+M.S),l=M.S*scale;
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(img[$('layer').value],x,y,l,l);
  if(layersOn.origin){
    ctx.imageSmoothingEnabled=scale<.13;
    ctx.drawImage(sourceLayer,x,y,l,l);
  }
  if(layersOn.rivers)rivers();
  if(layersOn.origin)line(site.profile);
  const [xx,yy]=screen(site.index);
  ctx.lineWidth=2;ctx.strokeStyle='#143e45';ctx.fillStyle='#fff8dc';
  ctx.beginPath();ctx.arc(xx,yy,8,0,2*Math.PI);ctx.fill();ctx.stroke();
  ctx.fillStyle='#b8591c';ctx.beginPath();ctx.arc(xx,yy,4,0,2*Math.PI);ctx.fill();
  const m=[10,20,50,100,200,500,1000,2000,5000,10000].filter(m=>m*scale<Math.min(150,W*.32)).pop()||10;
  $('scale').style.width=m*scale+'px';$('scale').textContent=m>=1000?km(m):m+' m';
}
function renderProfile(){
  const [w,h]=fit(plot,chart);
  if(!site||w<60||h<20)return;
  const p=site.profile, total=M.dist[p[0]],pad=9;
  let zMin=0,zMax=1;
  for(const k of p){zMax=Math.max(zMax,d.z[k]);zMin=Math.min(zMin,d.z[k])}
  const X=k=>total>0?pad+(w-pad*2)*(1-M.dist[k]/total):w/2,
        Y=k=>h-pad-(h-2*pad-15)*(d.z[k]-zMin)/(zMax-zMin);
  chart.clearRect(0,0,w,h);
  chart.fillStyle='#536e6d';chart.font='11px ui-monospace,monospace';
  chart.fillText(pretty(zMax,0)+' m',pad,11);
  const grad=chart.createLinearGradient(0,0,0,h);
  grad.addColorStop(0,'#83c3a7cc');grad.addColorStop(1,'#83c3a72e');
  chart.beginPath();chart.moveTo(pad,h-pad);
  plotXY=[];
  for(const k of p){chart.lineTo(X(k),Y(k));plotXY.push(X(k))}
  chart.lineTo(w-pad,h-pad);chart.closePath();chart.fillStyle=grad;chart.fill();
  chart.beginPath();chart.moveTo(X(p[0]),Y(p[0]));
  for(const k of p)chart.lineTo(X(k),Y(k));
  chart.strokeStyle='#207063';chart.lineWidth=1.6;chart.stroke();
  const j=site.index;
  chart.beginPath();chart.moveTo(X(j),1);chart.lineTo(X(j),h-pad);
  chart.strokeStyle='#c8802a';chart.lineWidth=1.2;chart.stroke();
  chart.beginPath();chart.arc(X(j),Y(j),4,0,Math.PI*2);
  chart.fillStyle='#bd6621';chart.fill();chart.strokeStyle='#fffaf2';chart.stroke();
}
function setSite(i,move=false){
  if(!(i>=0&&i<M.n)){notify('No matching node on this island');return}
  site=M.query(i);
  if(Math.abs(site.error)>meta.stats.limit_m3s+.001*site.q)throw Error('Flow mismatch');
  if(move)focus(i,base);selected=site.profile.indexOf(i);
  const t=site, marine=d.type[i]===3;
  const alias=$('gauge').options[0];
  alias.textContent=['River','Ice','Inland water','Shore'][d.type[i]]+' · '+t.i;
  if(!marine&&t.q<.008&&d.type[i]===0)alias.textContent='Terrain · '+t.i;
  $('gauge').value=M.sites.includes(i)?String(i):'selected';
  $('flow').innerHTML=value(flow(t.q));$('area').innerHTML=value(area(t.area));
  const sum=t.fast+t.slow;
  $('quick').style.width=(sum?100*t.fast/sum:0)+'%';
  $('quick').parentNode.style.opacity=sum?1:.22;
  $('qPct').textContent=pct(t.fast,sum);$('sPct').textContent=pct(t.slow,sum);
  $('extra').textContent=pct(t.outside,sum);$('cross').textContent=pct(t.cross,sum);
  $('directrow').style.display=marine?'flex':'none';
  $('direct').textContent=flow(t.direct).join(' ');
  $('prior').textContent=flow(d.old[i]).join(' ');
  $('chain').textContent=km(M.dist[t.profile[0]])+' total';
  $('address').textContent='#'+t.i;
  $('bed').textContent=pretty(t.z,1)+' m'; $('sed').textContent=pretty(d.sed[i])+' m';
  $('table').textContent=marine||d.type[i]===2?'Water surface':pretty(d.water[i])+' m';
  $('high').disabled=t.far===i;$('mouth').disabled=marine;
  const cover=Object.keys(palette).sort((k,l)=>d[l][i]-d[k][i]);
  $('ground').replaceChildren(...cover.map(key=>{
    const el=document.createElement('span');el.style.width=d[key][i]*100+'%';
    el.style.backgroundColor='rgb('+palette[key]+')';el.title=key+' '+pct(d[key][i],1);
    return el;
  }));
  $('ground').style.display=d.type[i]===0?'flex':'none';
  const description=d.type[i]===0
    ?cover.filter(k=>d[k][i]>.005).map(k=>k+' '+pct(d[k][i],1)).join(' · ')
    :['','Modeled ice','Inland water','First marine receiver'][d.type[i]];
  $('notice').textContent=description.charAt(0).toUpperCase()+description.slice(1)+
    '. '+km(t.down)+' to sea. Farthest surface donor '+km(t.farthest)+' upstream. Approx. 20 m native support.';
  source();renderProfile();invalidate();
}
function code(){
  return [meta.seed,site.i,$('layer').value,Math.round(cx),Math.round(cy),
    (scale/base).toFixed(4),+layersOn.rivers,+layersOn.origin,+$('snap').checked].join('/');
}
function restore(s){
  const parts=s.trim().replace(/^#/,'').split('/');
  if(parts.length===1&&/^\d+$/.test(parts[0])){
    const i=M.byID[Number(parts[0])];
    if(i==null || i<0)return false;
    setSite(i,true);focus(i,.14);return true;
  }
  const [seed,id,layer,x,y,zoom,r,o,snap]=parts;
  const node=M.byID[Number(id)];
  if(parts.length!==9 || +seed!==meta.seed || !(node>=0) || !Object.hasOwn(layers,layer)
     || ![x,y,zoom].every(v=>v.length&&Number.isFinite(+v)) || +zoom<=0
     || ![r,o,snap].every(v=>v==='0'||v==='1'))return false;
  cx=+x;cy=+y;scale=+zoom*base;keepInFrame();
  $('layer').value=layer;$('snap').checked=!!+snap;
  for(const [key,flag] of [['rivers',r],['origin',o]]){
    layersOn[key]=!!+flag;$(key).setAttribute('aria-pressed',String(!!+flag));
  }
  legend();setSite(node);return true;
}
function goSample(u,v){
  const radius=Math.max(25,($('snap').checked?16:8)/scale);
  const i=M.closest(cx+(u-W/2)/scale,cy-(v-H/2)/scale,radius,$('snap').checked);
  if(i===-1)notify('Select land or a coastal outlet');
  else setSite(i);
}
function bind(){
  $('layer').onchange=()=>{legend();invalidate()};
  for(const k of ['rivers','origin'])$(k).onclick=()=>{
    layersOn[k]=!layersOn[k];$(k).setAttribute('aria-pressed',String(layersOn[k]));
    legend();invalidate();
  };
  $('gauge').onchange=()=>{
    const k=$('gauge').value;
    if(k!=='selected')setSite(+k,scale>base*1.05);
  };
  $('open').onclick=()=>{
    const expanded=document.body.classList.toggle('expanded');
    $('open').setAttribute('aria-expanded',String(expanded));
    if(!expanded)$('reading').scrollTop=0;
  };
  $('in').onclick=()=>zoom(1.6);$('out').onclick=()=>zoom(.625);
  $('fit').onclick=goHome;$('focus').onclick=()=>focus();
  $('mouth').onclick=()=>setSite(M.terminal[site.index],true);
  $('high').onclick=()=>setSite(site.far,true);
  $('about').onclick=$('explain').onclick=()=>$('guide').showModal();
  $('close').onclick=()=>$('guide').close();
  $('bookmark').onclick=async()=>{
    const s=code();
    try{await navigator.clipboard.writeText(s);notify('Observation code copied')}
    catch{
      $('goto').parentNode.open=true;$('jump').value=s;$('jump').focus();$('jump').select();
      notify('Observation code ready to copy');
    }
  };
  $('goto').onsubmit=e=>{
    e.preventDefault();
    if(!restore($('jump').value)){notify('Check the node ID or observation code');return}
    $('jump').blur();$('reading').scrollTop=0;
  };
  let touches=new Map(), drag=false, start;
  function pos(e){
    const b=map.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top];
  }
  const length=([x,y],[a,b])=>Math.hypot(x-a,y-b);
  map.onpointerdown=e=>{
    if(e.button!==0)return;
    map.setPointerCapture(e.pointerId);
    const p=pos(e);
    if(!touches.size){drag=false;start=p}else drag=true;
    touches.set(e.pointerId,p);
  };
  function move(u,v){
    cx-=u/scale;cy+=v/scale;keepInFrame();invalidate();
  }
  map.onpointermove=e=>{
    if(!touches.has(e.pointerId))return;
    const prev=touches.get(e.pointerId), curr=pos(e);
    if(!drag&&length(curr,start)<4)return;
    drag=true;map.classList.add('drag');
    if(touches.size===1)move(curr[0]-prev[0],curr[1]-prev[1]);
    else if(touches.size===2){
      const q=[...touches].find(([k])=>k!==e.pointerId)[1];
      zoom(length(curr,q)/Math.max(.1,length(prev,q)),(q[0]+prev[0])/2,(q[1]+prev[1])/2);
      move((curr[0]-prev[0])/2,(curr[1]-prev[1])/2);
    }
    touches.set(e.pointerId,curr);
  };
  function end(e){
    touches.delete(e.pointerId);
    if(!touches.size)map.classList.remove('drag');
  }
  map.onpointerup=e=>{
    if(touches.has(e.pointerId)&&!drag)goSample(...pos(e));
    end(e);
  };
  map.onpointercancel=map.onlostpointercapture=end;
  map.addEventListener('wheel',e=>{
    e.preventDefault();zoom(Math.exp(-clip(e.deltaY*(e.deltaMode?15:1)*.002,-.9,.9)),...pos(e));
  },{passive:false});
  map.onkeydown=e=>{
    switch(e.key){
      case '+':case '=':zoom(1.5);break;
      case '-':zoom(2/3);break;
      case 'ArrowRight':move(-70,0);break;
      case 'ArrowLeft':move(70,0);break;
      case 'ArrowDown':move(0,-70);break;
      case 'ArrowUp':move(0,70);break;
      case 'Home':goHome();break;
      case 'Enter':goSample(W/2,H/2);break;
      default:return;
    }e.preventDefault();
  };
  function near(e){
    const x=e.clientX-plot.getBoundingClientRect().left;
    let j=0;
    for(let k=1;k<plotXY.length;k++)if(Math.abs(plotXY[k]-x)<Math.abs(plotXY[j]-x))j=k;
    return site.profile[j];
  }
  plot.onpointermove=e=>{
    const i=near(e);
    $('tip').textContent=pretty(d.z[i],1)+' m  ·  '+flow(d.q[i]).join(' ');
    $('tip').style.display='block';
  };
  plot.onpointerleave=()=>$('tip').style.display='none';
  plot.onclick=e=>{setSite(near(e),true);$('tip').style.display='none'};
  plot.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
    const j=clip(selected+(e.key==='ArrowRight'?1:-1),0,site.profile.length-1);
    setSite(site.profile[j],true);e.preventDefault();
  };
  const observer=new ResizeObserver(reflow);
  observer.observe(map);observer.observe(plot);
}
function unpack(id,mime){
  const parts=[];
  for(const node of document.querySelectorAll('script[data-part="'+id+'"]')){
    const bytes=atob(node.textContent);
    const data=new Uint8Array(bytes.length);
    for(let i=0;i<bytes.length;i++)data[i]=bytes.charCodeAt(i);
    parts.push(data);node.remove();
  }
  return new Blob(parts,{type:mime});
}
async function main(){
  const maps=Object.keys(layers).map(async k=>{
    const el=new Image();
    const url=URL.createObjectURL(unpack(k,'image/webp'));
    el.src=url;await el.decode();URL.revokeObjectURL(url);img[k]=el;
  });
  M=await decodeModel(unpack('model','application/gzip'),meta);
  d=M.d;
  await Promise.all(maps);
  const [[x0,y0],[x1,y1]]=meta.stats.bounds_m;
  homeX=cx=(x0+x1)/2;homeY=cy=(y0+y1)/2;
  bound=Math.max(x1-x0,y1-y0)*1.13;
  const sel=$('gauge');
  sel.add(new Option('Current point','selected'));
  for(const [index,i] of M.sites.entries()){
    const name='Outlet '+String(index+1).padStart(2,'0')+' · '+flow(d.q[i]).join(' ');
    sel.add(new Option(name,String(i)));
  }
  $('fingerprint').textContent='Island '+meta.seed+' · State '+meta.input_sha256.slice(0,16)+
    ' · '+pretty(M.n)+' nodes · '+pretty(M.active)+' active groundwater cells.';
  reflow();bind();legend();
  if(!location.hash||!restore(location.hash))setSite(M.sites[0]??M.outlets[0]??0);
  $('loading').hidden=true;
  window.atlas={M,meta,get reading(){return site},setSite,code,restore,screen};
}
main().catch(e=>{$('loading').textContent='Cannot open the map. '+e.message;console.error(e)});
