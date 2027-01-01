let alternate=1,reading=null,reference=null;
async function load(reset=false){
 const tick=++epoch,seed=$("seed").value,src=archive[seed];
 const version=+$("model").value,idx=+$("moment").value,which=+$("sea").value;
 const states=src.frames[idx],state=states[version],st=state.states[which],atlas=states[0].states[which];
 if(version)alternate=version;
 document.body.dataset.ready="0";put("wait","Reading the terrain…");
 try{
  const n=src.n;
  if(!meshCache||meshCache.seed!==seed){
   const m=await unpack(src.mesh);
   if(tick!==epoch)return;
   let off=0;
   function take(T,k=n){const a=new T(m,off,k);off+=a.byteLength;return a}
   const xy=take(Float32Array,2*n),area=take(Float32Array),tri=take(Uint16Array,3*src.triangles);
   const bed0=take(Int32Array),sed0=take(Int32Array);
   if(off!==m.byteLength)throw Error("Mesh length");
   meshCache={seed,n,xy,area,tri,bed0,sed0}
  }
  if(!reference||reference.key!==states){
   const all=await Promise.all(states.map(o=>unpack(o.ground)));
   if(tick!==epoch)return;
   reference={key:states,all}
  }
  const ground=reference.all[version];
  const water=await unpack(st.data);
  if(tick!==epoch)return;
  let offset=0,bytes=ground;
  function read(T){const a=new T(bytes,offset,n);offset+=a.byteLength;return a}
  const cm=()=>Float64Array.from(read(Int32Array),v=>v*.01);
  const change=cm(),sed=cm(),uplift=cm(),coast=cm(),incision=cm(),ice=cm(),old=read(Uint16Array),band=read(Uint8Array);
  if(offset!==ground.byteLength)throw Error("Column length");
  offset=0;bytes=water;
  const q=read(Float32Array),basin=read(Float32Array),pond=cm(),capacity=cm();
  const rec=read(Uint16Array),bits=read(Uint8Array);
  const z=Float64Array.from(meshCache.bed0,(v,i)=>v*.01+change[i]);
  if(offset!==bytes.byteLength)throw Error("Terrain length");
  const drain=rec.slice(),donor=new Int32Array(n).fill(-1);
  let count=0,exposed=0;
  for(let i=0;i<n;i++){
   const j=rec[i];
   if(j>=n||old[i]>=n||((i===j)!==Boolean(bits[i]&1)))throw Error("Receiver");
   if(i!==j&&q[i]>0&&(donor[j]===-1||q[i]>q[donor[j]]))donor[j]=i;
   if(bits[i]&2)count++;
   if(band[i])exposed+=meshCache.area[i]
  }

  for(let k=1;k<n;k*=2)for(let i=0;i<n;i++)drain[i]=drain[drain[i]];
  if(count!==st.bad||drain.some(i=>rec[i]!==i)||Math.abs(exposed/1e6-state.added)>.0001)throw Error("Map integrity");
  const all=reference.all.map(u=>new Int32Array(u,0,n));
  const offsets=Float64Array.from(all[0],(v,i)=>(all[version][i]-v)/100);
  const fine=Float64Array.from(all[0],(v,i)=>(all[1][i]-v)/100);
  data={...meshCache,st,atlas,state,states,version,which,band,all,fine,offsets,change,sed,uplift,coast,incision,ice,q,basin,pond,capacity,rec,old,bits,z,drain,donor};
  frame=null;currentBasin=-1;
  if(reset)auto=true;
  computeExtent();
  if(reset)fit();
  if(reading!==null){selected=reading;auto=false;reading=null}
  choose(auto?st.source:selected,auto);
  if(auto&&route.join()!==st.path.join())throw Error("Stem changed");
  put("age",fmt(25000/state.n,state.n===16?1:0)+" yr / step");
  put("dateinfo",fmt(st.land,1)+" km² land · Sea "+signed(st.sea)+" m");
  put("release",fmt(state.added,2)+" km² exposed by the drop on this terrain");
  $("earlier").disabled=idx===0;$("later").disabled=idx===2;
  put("wait","");draw();document.body.dataset.ready="1"
 }catch(e){
  put("wait","Cannot display this state. "+e.message);document.body.dataset.ready="error";throw e
 }
}
