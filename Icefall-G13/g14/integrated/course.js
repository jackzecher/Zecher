'use strict';
const mainCourse=__COURSE_RECORD__;
let reachIndex=-1;
function reachRow(){return mainCourse.stations[reachIndex]}
function reachWidth(x){return x===null?'unmeasured':number(x,1)+' m'}
function reachShow(chosen,i){
  const river=chosen===mainCourse.preset;
  $('reachPanel').hidden=!river;
  reachIndex=river?i:-1;
  $('reachSelect').value=String(reachIndex);
  const s=reachRow(),last=mainCourse.stations.length-1;
  $('reachDown').disabled=reachIndex===0;
  $('reachUp').disabled=reachIndex===last;
  const status=$('reachStatus');
  if(!s){
    status.textContent='Choose a station';
    return;
  }
  const q=s.icy?'Ice':s.water_m>0?number(s.water_m,2)+' m water':number(s.q_ls,1)+' L/s';
  const width=s.widths_m[1];
  status.textContent=q+' · '+(width==null?'No +40 m span':number(width,0)+' m at +40 m');
}
function reachGo(i){
  const s=mainCourse.stations[i];
  if(!s)return cutPreset(mainCourse.preset);
  if(s.skip){note('No cross section at this bend.');return false}
  const end=sign=>s.xy.map((x,j)=>x-19200+sign*720*s.left_unit[j]);
  const ok=cutSet([end(1),end(-1)],mainCourse.preset,720,i);
  if(!ok)$('reachSelect').value=String(reachIndex);
  return ok;
}
function reachEvents(){
  const select=$('reachSelect');
  const rows=mainCourse.stations;
  select.add(new Option('Along river…','-1'));
  rows.forEach((s,i)=>{
    const opt=new Option(number(s.position_m/1000,2)+' km upstream',String(i));
    opt.disabled=!!s.skip;
    select.add(opt);
  });
  select.onchange=()=>reachGo(Number(select.value));
  $('reachDown').onclick=()=>reachGo(reachIndex<0?rows.length-1:Math.max(0,reachIndex-1));
  $('reachUp').onclick=()=>reachGo(Math.min(rows.length-1,reachIndex+1));
}
function reachLines(g,X,Y,up){
  const s=reachRow();
  if(!s)return;
  g.save();
  g.strokeStyle='#fff2b8';
  g.lineWidth=1.4*up;
  const x=X(720);
  g.beginPath();g.moveTo(x,Y(s.bed_m));g.lineTo(x,Y(s.bed_m)-6*up);g.stroke();
  if(s.widths_m[1]!==null){
    const a=X(720-s.left.intercepts_m[1]),b=X(720+s.right.intercepts_m[1]),y=Y(s.bed_m+40);
    g.beginPath();g.moveTo(a,y-4*up);g.lineTo(a,y+4*up);g.moveTo(b,y-4*up);g.lineTo(b,y+4*up);g.stroke();
    g.setLineDash([4*up,3*up]);
    g.beginPath();g.moveTo(a,y);g.lineTo(b,y);g.stroke();
  }
  g.restore();
}
function reachDetails(){
  const s=reachRow();
  if(!s)return '';
  return '<h3>River station · '+number(s.position_m/1000,3)+' km upstream</h3>'+
    '<p>The station stays at midsection when the cursor moves. A is on the left looking downstream. '+
    'The dashed line measures the valley 40 m above this point. A gap in the measurements means a bank did not reach that height within 720 m or before the coast.</p>'+
    dl([['Ground elevation',number(s.bed_m,2)+' m'],['Annual mean water supply',number(s.q_ls,2)+' L/s'],
      ['Stored water',number(s.water_m,3)+' m'],['Peak ice thickness',number(s.peak_m,1)+' m'],
      ['Accumulated ice erosion',number(s.ice_cut_m,1)+' m'],
      ...s.widths_m.map((v,j)=>['Valley width at +'+[20,40,80][j]+' m',reachWidth(v)]),
      ['Width ratio, +20 / +80 m',s.ratio===null?'unmeasured':number(s.ratio,3)],
      ['Section limits',s.flags.join(' · ')||'Full support']])+
    '<p>Valley width differs from water width. Supply is an annual mean and may include a route under standing water. Ice history alone cannot identify what shaped this profile.</p>';
}
