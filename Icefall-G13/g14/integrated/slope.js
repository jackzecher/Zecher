'use strict';
// Share the scene and route survey code, never the physical values or indices.
let slopeData;
function soilInfo(){return trees.slope?M.slope:M.storm}
function soilData(){return trees.slope?slopeData:D}
function soilTabs(){
  const on=trees.slope,m=soilInfo();
  $('windCheck').setAttribute('aria-pressed',String(!on));
  $('slipCheck').setAttribute('aria-pressed',String(on));
  $('tree').max=m.count-1;
  $('treeLabel').textContent='';
  $('treeLong').textContent=on?'Deepest fill':'Farthest';
  $('treeMax').textContent=on?'Largest':'Most soil';
  $('treeFlow').hidden=!m.link;
  $('soilPitch').textContent=on?'1 m release test':'1 year of wind';
  const key=on?'unstable patch':'uprooting';
  $('treePrev').setAttribute('aria-label','Previous '+key);
  $('treeNext').setAttribute('aria-label','Next '+key);
  $('tree').setAttribute('aria-label','Visit '+(on?'an ':'a sampled ')+key);
}
function changeSurvey(on){
  if(mode!=='storm'||trees.slope===on)return;
  stopField(false);
  const t=trees;
  t.positions[Number(t.slope)]=t.event;
  t.slope=on;
  t.event=t.positions[Number(on)];
  t.pool=false;t.special=null;t.tint=true;
  network=false;$('flow').setAttribute('aria-pressed','false');
  release(scene);scene=modern;t.mesh=null;
  selected=-1;sitePin=false;
  soilTabs();treeScene(true);visitTree(t.event);
}
function slopeReadout(){
  const m=M.slope,i=selected,a=scene.data;
  $('treeLabel').textContent='Patch '+(trees.event+1)+' / '+m.count;
  $('eventStats').textContent=trees.special===m.high?'Largest height gain':trees.special===m.link?
    'Extra ponding':number(eventStat('area'))+' m² unstable';
  $('groundAtTree').textContent=i<0?'Select terrain':signedGround(a.delta[i])+' change';
  $('caption').textContent=i<0?'Whole island · slopes':(trees.after?'After':'Before')+' · vertex '+i;
  $('stats').innerHTML=i<0?metric(number(m.cut)+' m³','Excavation')+metric(number(m.retained)+' m³','Deposits'):
    metric(mText(a.z[i]),'Bed')+metric(signedGround(a.delta[i]),'Final change');
  $('hint').textContent=i<0?'Matched surfaces under year-three groundwater pressure.':
    number(a.x[i]+19200,1)+' E · '+number(a.y[i]+19200,1)+' N · '+flowText(a.flow[i])+' annual';
  $('more').textContent='Inspect';
}
function slopeNotes(){
  const m=M.slope,t=trees,i=selected,d=slopeData;
  const local=i<0?'':'<h3>Selected vertex '+i+'</h3>'+dl([
    ['Change of height',signedGround(d.gDelta[i])],
    ['Depth to spill, before',number(d.gBeforePond[i],3)+' m'],
    ['Depth to spill, after',number(d.gAfterPond[i],3)+' m'],
    ['Annual supply, before',flowText(d.gBeforeFlow[i])],
    ['Annual supply, after',flowText(d.gAfterFlow[i])],
    ['Downstream vertex',d.gBeforeRec[i]+' → '+d.gAfterRec[i]]]);
  const sample=dl([
    ['Unstable area',number(eventStat('area'),1)+' m²'],
    ['Water above slip plane',number(eventStat('head'),3)+' m'],
    ['Potential forest',number(100*eventStat('forest'),1)+'%'],
    ['Basal surplus before side forces',number(eventStat('surplus'),1)+' kN'],
    ['Representative cell to pin',number(eventStat('offset'),2)+' m']]);
  legend('Slopes and deposits',local+
    '<h3>Patch '+(t.event+1)+' of '+number(m.count)+'</h3>'+sample+
    '<p>Each patch is a connected part of a slope where the model can release soil. The slider visits a survey point near a central cell of each patch. A clicked vertex can be elsewhere. These patches are sensitive to the mesh and some were unstable even without groundwater.</p>'+
    '<p>Largest selects the greatest flagged area. Deepest fill visits the greatest local rise. Pool selects the strongest annual flow with over 1 mm more depth to spill. For both shortcuts the patch shown is the nearest indexed site. The material may come from several sites.</p>'+
    '<h3>All slopes</h3>'+dl([['Flagged at 1 m depth',number(m.flagged)+' m³'],
      ['Net excavation',number(m.cut)+' m³'],['Net land deposits',number(m.retained)+' m³'],
      ['Pending at wet or icy margins',number(m.exported)+' m³'],['Total triangles',number(m.new_faces)]])+
    '<p>Before and After use the same triangles. Ground responds to sustained day 1,095 pressure with nominal 5 m spacing where material moves. Shading uses a fixed light with 10 m elevation contours on the map. Blue shows cuts, amber shows fill. Gravity acts on limited soil stock. No fresh rock is removed.</p>'+
    '<p>R shows the annual supply routed separately on each surface. Pools show capacity at spill. This is a sensitivity test, with neither dated failures nor measured water levels. The Water and Wind views use the original island.</p>');
}
function slopeEvents(){
  const m=M.slope;
  slopeData={};
  for(const key in D)if(/^sl[A-Z]/.test(key))slopeData['g'+key.slice(2)]=D[key];
  const d=slopeData;
  if(m.id!==M.id||m.n!==M.n||m.total!==M.n+d.gX.length||d.gDelta.length!==m.total||
     d.gAnchor.length!==m.count||d.gStats.length!==m.count*m.columns.length||
     d.gGroups.length!==m.count)throw Error('Slope survey mismatch');
  for(const key of ['gBeforeRec','gAfterRec']){
    const r=d[key];
    if(r.length!==m.total)throw Error('Slope receiver count');
    for(let i=0;i<r.length;i++){
      r[i]+=i;
      if(r[i]<0||r[i]>=r.length)throw Error('Slope receiver');
    }
  }
  for(const v of d.gAnchor)if(v<0||v>=m.total)throw Error('Slope index');
  trees.slope=false;trees.positions=[M.storm.first,m.first];
  $('stormMode').textContent='Soil';$('soilTabs').hidden=false;
  $('windCheck').onclick=()=>changeSurvey(false);
  $('slipCheck').onclick=()=>changeSurvey(true);
  document.body.dataset.soil='yes';
  soilTabs();
}
