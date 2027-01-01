'use strict';
const $=id=>document.getElementById(id), data=JSON.parse($('d').textContent);
const root='https://github.com/jackzecher/Zecher/blob/'+data.pin+'/';
const labels={measurement:'Measurement',experiment:'Experiment',inspection:'Visual inspection',proxy:'Indirect evidence',none:'No new evidence'};
let table=0, seed=281115, selected='1', current=[];
const make=(tag,c,t)=>{const e=document.createElement(tag);if(c)e.className=c;if(t!=null)e.textContent=t;return e};
function add(el,tag,c,t){let n=make(tag,c,t);el.append(n);return n}
function btn(el,t,fn,title){const b=add(el,'button','',t);b.onclick=fn;if(title)b.setAttribute('aria-label',title);return b}
function link(el,t,path){
 const a=add(el,'a','',t+' ↗');a.target='_blank';a.rel='noopener';a.href=root+path;a.title=path;
}
function map(){
 const other=seed===281115?321492:281115;
 $('seed').textContent=seed+' ⇆';$('other').textContent='Show '+other;
 $('dtitle').textContent='Island '+seed;
 for(let box of [$('strip'),$('pair')]){
  box.replaceChildren();
  for(const key of ['G13','F1']){
   const fig=add(box,'figure'),im=add(fig,'img');im.src=data.images[key+'-'+seed];
   im.alt=key+' shaded relief of island '+seed;im.width=640;im.height=640;add(fig,'figcaption','',key);
  }
 }
}
$('source').href=root+'Icefall-G13/g14/coverage/README.md';
$('seed').onclick=$('other').onclick=()=>{seed=seed===281115?321492:281115;map()};
$('compare').onclick=()=>$('dialog').showModal();$('close').onclick=()=>$('dialog').close();
function options(id,name,pairs){
 $(id).replaceChildren(new Option(name,''));
 for(let [v,t] of pairs)$(id).add(new Option(t,v))
}
function setup(t,id){
 table=t;selected=id||data.tables[t][0].id;
 $('search').value='';
 $('inventory').setAttribute('aria-pressed',!t);$('gates').setAttribute('aria-pressed',!!t);
 $('search').placeholder=t?'Find a criterion, ID or term':'Find a feature, ID or term';
 options('family','All groups',[...new Set(data.tables[t].map(r=>r.group))].map(v=>[v,v]));
 options('kind','All evidence',Object.entries(labels));
 filter();
}
function filter(){
 const q=$('search').value.trim().toLowerCase().split(/\s+/).filter(Boolean),f=$('family').value,k=$('kind').value;
 current=data.tables[table].filter(r=>{
  const text=Object.values(r).join(' ').toLowerCase();
  return (!k||r.kind===k)&&(!f||f===r.group)&&q.every(x=>x.startsWith('#')?r.id.toLowerCase()===x.slice(1):text.includes(x))
 });
 $('total').textContent=current.length+' of '+data.tables[table].length+' entries';
 const list=$('list');list.replaceChildren();list.scrollTop=0;let last='';
 for(const r of current){
  if(last!==r.group){last=r.group;add(list,'h3','',last)}
  const b=btn(list,'',()=>choose(r.id,true));b.dataset.row=r.id;add(b,'span','serial',r.id);
  const title=add(b,'span','',r.name);add(title,'span','mark '+(r.kind==='measurement'?'meas':''),labels[r.kind]);
 }
 if(current.length){
  choose(current.some(r=>r.id===selected)?selected:current[0].id,false);
 }else{
  add(list,'p','empty','No matching entries in this section.');
  const body=$('detail');body.replaceChildren();
  const el=add(body,'div','empty','Try another group or use # followed by an exact ID.');
  btn(el,'Show every entry in this section',()=>setup(table));
 }
}
function move(i,focus){if(current[i])choose(current[i].id,focus)}
function choose(id,focus){
 selected=id;
 const i=current.findIndex(r=>r.id===id),r=current[i],body=$('detail');
 const list=$('list');
 for(let b of list.querySelectorAll('button')){
  b.setAttribute('aria-current',b.dataset.row===id);
  if(b.dataset.row===id){
    const a=b.getBoundingClientRect(),l=list.getBoundingClientRect();
    if(a.top<l.top||a.bottom>l.bottom)list.scrollTop+=a.top-l.top;
  }
 }
 if(location.hash!=='#'+id)try{history.replaceState(null,'','#'+id)}catch(e){}
 body.replaceChildren();
 const nav=add(body,'div','detailnav');
 add(nav,'span','eyebrow',id+' / '+r.group);const moves=add(nav,'div','moves');
 btn(moves,'←',()=>move(i-1,true),'Previous entry').disabled=i===0;
 btn(moves,'→',()=>move(i+1,true),'Next entry').disabled=i===current.length-1;
 add(body,'h2','',r.name);
 const dl=add(body,'dl','original');
 const row=(name,text)=>{if(text){add(dl,'dt','',name);add(dl,'dd','',text)}};
 row('Expectation',r.expectation);if(r.measure!==r.expectation)row('Measure',r.measure);
 row(table?'Original requirement':'What to check',r.rule);
 const sec=add(body,'section','section'),lab=add(sec,'h3','label','G14 observation');
 add(lab,'span','badge '+r.kind,labels[r.kind]);
 add(sec,'p','',r.finding||'No new observation is recorded.');
 if(r.limit){let p=add(sec,'p','limit');add(p,'strong','','Limit. ');p.append(r.limit)}
 const prev=r.g13_class||r.g13_status||'';
 if(prev||r.g13_note||r.g13_path){
  const de=add(body,'details');de.open=true;
  add(de,'summary','','G13 record'+(prev?' · '+prev:''));
  if(r.g13_note)add(de,'p','',r.g13_note);
  if(r.g13_path)add(de,'span','hint',r.g13_path)
 }
 const links=add(body,'section','links');
 add(links,'h3','label','Sources on GitHub');
 const chips=add(links,'div','chips');
 const source=r.source||'Icefall-G13/SPEC.md';
 const anchor=n=>n?'#L'+n:'';
 link(chips,source.includes('README')?'Brief':'Specification',source+anchor(r.spec_line)+(r.spec_end>r.spec_line?'-L'+r.spec_end:''));
 if(r.check_line)link(chips,'G13 checklist','docs/Icefall-G13-Checklist.md'+anchor(r.check_line));
 if(r.result_line)link(chips,'G13 results','Icefall-G13/RESULTS.md'+anchor(r.result_line));
 for(let path of r.refs){
  const parts=path.split('/');link(chips,parts.slice(-2).join('/'),path);
 }
 const top=btn(body,'Back to entries',()=>{$('rail').scrollIntoView({block:'start'});list.querySelector('button[aria-current=true]').focus({preventScroll:true})});
 top.className='back';
 if(focus){body.focus({preventScroll:true});if(window.innerWidth<711||body.getBoundingClientRect().top<0)body.scrollIntoView({block:'start'})}
}
$('reset').onclick=()=>setup(table);
$('inventory').onclick=()=>setup(0);$('gates').onclick=()=>setup(1);
$('family').onchange=$('kind').onchange=$('search').oninput=filter;
document.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||$('dialog').open||['INPUT','SELECT'].includes(e.target.tagName))return;
 if(e.key==='/'){e.preventDefault();$('search').focus();return}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){
  e.preventDefault();move(current.findIndex(r=>r.id===selected)+(e.key==='ArrowLeft'?-1:1),true);
 }
});
function fragment(){const id=location.hash.slice(1);const t=data.tables.findIndex(a=>a.some(r=>r.id===id));if(t>=0)setup(t,id);else setup(0)}
map();fragment();window.addEventListener('hashchange',fragment);
