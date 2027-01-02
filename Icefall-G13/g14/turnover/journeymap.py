"""Build one fully offline viewer from the two independently checked histories."""
from tidemap import replace_span
from pack11 import HERE,sys,Path,sha256


def templates():
    text = (HERE/'fieldmap.html').read_text()
    text = text.replace('Field atlas · Stage 1','Formation · 3.0 to 2.6 Ma').replace('Field atlas','Formation')
    text = text.replace('<option value="compare">Difference</option>',
      '<option value="compare">Timing effect</option><option value="resolution">Step effect</option>')
    text = replace_span(text,'<label for="model">','<button id="swap">','''<label for="model">Sea fall</label>
  <select id="model" aria-label="Time of sea change and length of step">
   <option value="0">Early · 3,125 yr</option>
   <option value="1" selected>Boundary · 3,125 yr</option>
   <option value="2">Early · 1,562.5 yr</option>
   <option value="3">Boundary · 1,562.5 yr</option>
  </select>''')
    text = text.replace('max="3" step="1" value="3" aria-label="Date"',
                        'max="6" step="1" value="6" aria-label="Date"')
    text = text.replace('4 survey dates</span><span>2.700 Ma','7 survey dates</span><span>2.600 Ma')
    text = text.replace('<div class="time">','''<div class="pair">
  <input type="checkbox" id="other" checked><label for="other" id="sister">Other main river</label></div>
  <div class="time">''')
    text = text.replace('What moved this point','Elevation across all four runs')
    text = text.replace('Largest shift','Step effect').replace('value="0">Island','value="0">Land')
    text = replace_span(text,'<h2>Reading the island','<h3>What the lines mean',
                        (HERE/'journeyguide.html').read_text())
    text = replace_span(text,'<h3>What changed','<p>Geometry comes','''<p>Old slopes marks the opening paths with a rise over 8 cm by the end of the selected step. River change includes banks and channel-adjacent failures. Coastal change includes cutting, deposition and spreading. These terms omit other processes. Their sum can differ from net change.</p>''')
    css = (HERE/'island.css').read_text()+'\n'+(HERE/'fieldmap.css').read_text()+'''
.pair{display:flex;gap:7px;align-items:center;margin-bottom:9px;font-size:13px}
.pair label{cursor:pointer}
.pair input{width:16px;height:16px;accent-color:#a14127}
.pair label:before{content:"";display:inline-block;width:17px;border-bottom:3px dashed #cb5c35;vertical-align:middle;margin-right:7px}
@media(max-width:590px){.pair{font-size:12px;margin-top:6px}.pair label:before{width:10px;margin-right:4px}}
'''
    js = (HERE/'fieldmap.js').read_text().replace('let alternate=4,reading','let reading')
    js = replace_span(js,' const atlas=src.frames',' document.body.dataset.ready="0"',''' const frames=src.frames[idx];
 const full=a=>a.length===2?[a[0],a[0],a[1],a[1]]:a;
 const states=full(frames),st=states[version],other=states[version^1];''')
    js = replace_span(js,'  if(!reference','  let offset=0','''  if(!reference||reference.key!==frames){
   const buffers=await Promise.all(frames.map(x=>unpack(x.data)));
   if(tick!==epoch)return;
   reference={key:frames,buffers}
  }
  const all=full(reference.buffers),bytes=all[version];''')
    js = replace_span(js,'  const fields=new Int32Array(proc)','  const change=cm()', '''  const fields=all.map(b=>new Int32Array(b,0,n));
  const fine=Float64Array.from(fields[version&2],(v,i)=>(fields[(version&2)+1][i]-v)/100);
  const offsets=Float64Array.from(fields[version%2],(v,i)=>(fields[version%2+2][i]-v)/100);''')
    js = replace_span(js,'  const sourceBed=new','  data={...meshCache','')
    js = js.replace('st,atlas,fields,version','st,states,other,fields,version')
    js = js.replace('st.k===332','st.k===336')
    js = js.replace('data.version?data.offsets:data.fine','mode==="resolution"?data.offsets:data.fine')
    js = js.replace('if(mode==="compare"){','if(mode==="compare"||mode==="resolution"){')
    js = js.replace('const key={relief:', 'const key={resolution:["−25 m","+25 m","#327a9f,#e0dac5,#c75225"],relief:')
    js = js.replace(' path(()=>true);',' drawOther(x,y,visible,stroke);\n path(()=>true);')
    js = replace_span(js,'const labels=["Uplift"','function remember()', (HERE/'journey.js').read_text())
    js = js.replace('h[1]<=4','h[1]<=3').replace('h[2]<4','h[2]<7')
    js = js.replace('data.version?0:alternate','data.version^1')
    js = replace_span(js,'$("jump").onclick=', 'restorePoint();',
                      '$("jump").onclick=locateDifference;\n$("other").onchange=queue;')
    assert 'alternate' not in js and 'atlas.' not in js
    return text.replace('@@STYLE@@',css).replace('@@SCRIPT@@',js)


def page(out,left,right):
    before,after = templates().split('@@ARCHIVE@@')
    with out.open('x') as f:
        f.write(before+'{"281115":')
        f.write(left.read_text())
        f.write(',"321492":')
        f.write(right.read_text())
        f.write('}'+after)
    print(out.name,out.stat().st_size,sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    page(*map(Path,sys.argv[1:]))
