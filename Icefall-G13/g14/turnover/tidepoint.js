function inspect(i){
 const {xy,version,state,states,which,band,all}=data;
 const heights=all.map(a=>(a[i]+data.bed0[i])/100);
 put("where","Point "+i+" · "+fmt(xy[2*i]/1000,3)+" E · "+fmt(xy[2*i+1]/1000,3)+" N km");
 $("side").innerHTML=rows([["Bed relative to datum",signed(heights[version])+" m"],
   ["Boundary − early",signed(heights[1]-heights[0])+" m"]]);
 put("selection","Largest absolute change between boundary and early timing on the early route. "+(band[i]?"The drop exposes this location.":""));
 put("swap",version?"See early":"Compare");
 const labels=["Early drop","At boundary","Cold held"];
 const land=states.map(s=>s.states[which].land);
 $("causes").innerHTML='<div class="ledger head"><span>Timing</span><span>Bed · m</span><span>Land · km²</span></div>'+
   labels.map((name,k)=>'<div class="ledger '+(k===version?"picked":"")+'"><span>'+name+'</span><b>'+signed(heights[k])+'</b><b>'+fmt(land[k])+'</b></div>').join("")+
   '<div class="ledger head values"><span>Final step</span><span>Wave cut</span><span>Ice left</span></div>'+
   labels.map((name,k)=>'<div class="ledger '+(k===version?"picked":"")+'"><span>'+name+'</span><b>'+fmt(states[k].rock,1)+'</b><b>'+fmt(states[k].ice,1)+'</b></div>').join("")+
   '<p>Wave rock removed and ice volume in millions of m³. The selected update used a sea level of '+signed(state.forcing)+' m. The waterline switch only changes the survey.</p>';
}
function remember(){
 const code=[data.st.seed,data.version,$("moment").value,route[station],data.which];
 location.hash=code.join("-");
 put("pin","Pinned");setTimeout(()=>put("pin","Pin station"),1350);
}
function restorePoint(){
 const h=location.hash.slice(1).split("-").map(Number);
 if(h.length===5&&h.every(Number.isInteger)&&archive[h[0]]&&h[1]>=0&&h[1]<=2&&h[2]>=0&&h[2]<3&&h[3]>=0&&h[3]<archive[h[0]].n&&[0,1].includes(h[4])){
  $("seed").value=h[0];$("model").value=h[1];$("moment").value=h[2];reading=h[3];$("sea").value=h[4]
 }
}
$("sea").onchange=()=>hold();
