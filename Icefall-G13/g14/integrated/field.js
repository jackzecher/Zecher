'use strict';
// Positions are metres, with positive Y north. The map and hand survey share
// all vertices. A free inspection camera can cross a cliff or the sea.
const field={on:false,above:1.7,keys:new Set(),save:null,time:0,raf:0};
function lens(){return Math.max(h*.79,w*.62)}
function inView(box,b){
  const dx=(box[3]-box[0])/2,dy=(box[4]-box[1])/2,dz=(box[5]-box[2])/2;
  const o=[box[0]+dx-cam.x,box[1]+dy-cam.y,box[2]+dz-cam.z];
  const ext=v=>Math.abs(v[0])*dx+Math.abs(v[1])*dy+Math.abs(v[2])*dz;
  const depth=vec(b.fwd,o)+ext(b.fwd);
  if(depth<.24)return false;
  return Math.abs(vec(b.right,o))<=ext(b.right)+depth*w/(2*lens()) &&
         Math.abs(vec(b.up,o))<=ext(b.up)+depth*h/(2*lens());
}
function crosses(o,d,box,best){
  let lo=0,hi=best;
  for(let i=0;i<3;i++){
    if(Math.abs(d[i])<1e-13){if(o[i]<box[i]-.01||o[i]>box[i+3]+.01)return false;continue}
    const a=(box[i]-.01-o[i])/d[i],b=(box[i+3]+.01-o[i])/d[i];
    lo=Math.max(lo,Math.min(a,b));hi=Math.min(hi,Math.max(a,b));
    if(lo>hi)return false;
  }
  return true;
}
// Ray length parameter is axial depth for a field click. Intersect the
// plane of the true triangle, then check its barycentric footprint.
function cast(o,d,near=.24){
  const s=scene,D=s.data,{x,y,state}=D,idx=s.ids;
  let best=Infinity,hit=null;
  for(let k=0;k<s.sizes.length;k++){
    if(!s.sizes[k]||!crosses(o,d,s.boxes[k],best))continue;
    for(let t=s.start[k],end=t+s.sizes[k];t<end;t+=3){
      const a=idx[t],b=idx[t+1],c=idx[t+2];
      const u=x[b]-x[a],v=y[b]-y[a],r=x[c]-x[a],q=y[c]-y[a],det=u*q-v*r;
      const px=o[0]-x[a],py=o[1]-y[a];
      const B0=(px*q-py*r)/det,C0=(py*u-px*v)/det;
      const B1=(d[0]*q-d[1]*r)/det,C1=(d[1]*u-d[0]*v)/det;
      if(!d[0]&&!d[1]&&(B0< -1e-8||C0< -1e-8||B0+C0>1.00000001))continue;
      const za=height(D,a),zb=height(D,b),zc=height(D,c);
      const dz=zb-za,dw=zc-za;
      const coast=state[a]===3||state[b]===3||state[c]===3;
      for(let water=0;water<=+coast;water++){
        const den=water?d[2]:d[2]-B1*dz-C1*dw;
        if(Math.abs(den)<1e-13)continue;
        const range=((water?D.sea:za+B0*dz+C0*dw)-o[2])/den;
        if(range<near||range>=best)continue;
        const B=B0+range*B1,C=C0+range*C1,A=1-B-C;
        if(Math.min(A,B,C)< -1e-8)continue;
        const bed=A*za+B*zb+C*zc;
        const wet=((state[a]===3?A:0)+(state[b]===3?B:0)+(state[c]===3?C:0))>=.00001;
        if(water?(!wet||bed>D.sea+.001):(wet&&bed<D.sea))continue;
        best=range;
        hit={i:A>B?(A>C?a:c):(B>C?b:c),x:o[0]+range*d[0],y:o[1]+range*d[1],
             z:water?D.sea:bed,bed,water,range};
      }
    }
  }
  return hit;
}
function fieldPick(x,y){
  const b=basis();
  const d=b.fwd.map((v,i)=>v+b.right[i]*(x-w/2)/lens()+b.up[i]*(h/2-y)/lens());
  return cast([cam.x,cam.y,cam.z],d);
}
function resite(x,y,above){
  const hit=cast([x,y,30000],[0,0,-1]);
  if(!hit)return false;
  field.above=clamp(above,1.7,1500);
  cam.x=x;cam.y=y;cam.z=hit.z+field.above;
  $('eyeLevel').textContent=number(field.above,field.above<10?1:0)+' m above '+(hit.water?'sea':'terrain');
  $('groundAt').textContent=number(x+19200)+' E · '+number(y+19200)+' N · '+mText(hit.z)+' ASL';
  schedule();return true;
}
function startField(){
  if(field.on||mode==='past')return;
  if(mode==='water'){setMode('land');note('Ground view · water overlays off')}
  const D=scene.data,target=selected>=0?selected:M.crest;
  field.save={...cam};
  field.on=true;
  cam.elev=mode==='storm'?47:9;
  if(selected<0){
    // Point away from the summit along the most open local sightline.
    let low=Infinity,angle=0;
    for(let k=0;k<24;k++){
      const a=k*15*rad;
      const v=cast([D.x[target]+450*Math.sin(a),D.y[target]+450*Math.cos(a),30000],[0,0,-1]);
      if(v&&v.z<low){low=v.z;angle=k*15}
    }
    cam.yaw=angle;
  }
  selected=target;sitePin=false;
  document.body.dataset.field='yes';
  $('walker').hidden=$('move').hidden=false;
  $('field').setAttribute('aria-pressed','true');
  if(!resite(D.x[target],D.y[target],1.7)){stopField();return}
  $('plus').title='Raise observer';$('minus').title='Lower observer';
  readout();note('Drag to look · WASD to move · Scroll for height · F for map');
}
function stopMove(){
  field.keys.clear();cancelAnimationFrame(field.raf);field.raf=field.time=0;
}
function stopField(reset=true){
  if(!field.on)return;
  stopMove();
  field.on=false;
  document.body.dataset.field='no';
  $('walker').hidden=$('move').hidden=true;
  $('field').setAttribute('aria-pressed','false');
  $('plus').title='Zoom in';$('minus').title='Zoom out';
  if(reset){
    const at=cast([cam.x,cam.y,30000],[0,0,-1]),yaw=cam.yaw;
    Object.assign(cam,field.save);
    if(at){
      cam.x=at.x;cam.y=at.y;cam.z=at.z;cam.yaw=yaw;
      cam.span=Math.min(Math.max(mode==='storm'?12:1200,field.above*5),homeSpan);
    }
    sitePin=selected>=0;
  }else Object.assign(cam,field.save);
  schedule();
}
function fieldMove(side,ahead){
  const a=cam.yaw*rad,s=Math.sin(a),c=Math.cos(a);
  const x=cam.x+c*side+s*ahead,y=cam.y-s*side+c*ahead;
  if(!resite(x,y,field.above)){stopMove();note('Edge of the simulated domain.')}
}
function walkTick(t){
  field.raf=0;
  if(!field.on||!field.keys.size||$('info').open){stopMove();return}
  const step=field.time?clamp((t-field.time)/1000,0,.15):.08;
  field.time=t;
  const k=s=>+field.keys.has(s);
  const speed=(field.fast?6:1)*Math.max(2.4,field.above*.7);
  const a=k('W')-k('S'),s=k('D')-k('A'),dist=speed*step/Math.max(1,Math.hypot(a,s));
  fieldMove(s*dist,a*dist);
  if(field.keys.size)field.raf=requestAnimationFrame(walkTick);
}
function pushStep(key,fast){
  field.keys.add(key);field.fast=fast;
  if(!field.raf)field.raf=requestAnimationFrame(walkTick);
}
function fieldEvents(){
  const move={w:'W',a:'A',s:'S',d:'D',arrowleft:'A',arrowright:'D',arrowup:'W',arrowdown:'S'};
  $('field').onclick=()=>field.on?stopField():startField();
  $('backMap').onclick=()=>stopField();
  $('stand').onclick=()=>resite(cam.x,cam.y,1.7);
  $('lift').onclick=()=>resite(cam.x,cam.y,field.above*2);
  $('lower').onclick=()=>resite(cam.x,cam.y,field.above/2);
  for(const element of all('[data-step]')){
    element.onpointerdown=e=>{
      e.preventDefault();element.setPointerCapture(e.pointerId);
      pushStep(element.dataset.step,e.shiftKey);
    };
    element.onlostpointercapture=()=>field.keys.delete(element.dataset.step);
  }
  window.addEventListener('keyup',e=>field.keys.delete(move[e.key.toLowerCase()]));
  window.addEventListener('blur',stopMove);
  document.addEventListener('visibilitychange',stopMove);
  window.addEventListener('keydown',e=>{
    if(e.target.tagName==='INPUT'||$('info').open||e.ctrlKey||e.metaKey||e.altKey)return;
    const k=e.key.toLowerCase();
    if(k==='f'&&!e.repeat){$('field').click();e.preventDefault()}
    if(!field.on)return;
    if(k==='escape'){stopField();e.preventDefault();return}
    if(move[k]){pushStep(move[k],e.shiftKey);e.preventDefault();e.stopImmediatePropagation()}
  },true);
}
