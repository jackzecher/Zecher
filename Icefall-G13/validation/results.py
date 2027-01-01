"""Build a local comparison and searchable ledger, with grids and rows from the evidence pack."""
import numpy as np,json,re,base64,csv,sys,html
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ev=root/'evidence'
def report(src):
    out=[]
    lines=iter(src.splitlines())
    def txt(v):return re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',html.escape(v.strip()))
    in_list=False;tab=False
    for s in [*lines,'']:
        if in_list and not s.startswith('- '):out.append('</ul>');in_list=False
        if tab and not s.startswith('|'):out.append('</tbody></table></div>');tab=False
        if not s:continue
        if s.startswith('# '):continue
        if s.startswith('- '):
            if not in_list:out.append('<ul>');in_list=True
            out.append('<li>'+txt(s[2:])+'</li>')
        elif s.startswith('## '):out.append('<h2>'+txt(s[3:])+'</h2>')
        elif s.startswith('### '):out.append('<h3>'+txt(s[4:])+'</h3>')
        elif s.startswith('|'):
            if re.fullmatch('[| :–-]+',s):continue
            t='td' if tab else 'th'
            if not tab:out.append('<div class="table"><table><tbody>');tab=True
            out.append('<tr>'+''.join(f'<{t}>'+txt(v)+f'</{t}>' for v in s.strip('|').split('|'))+'</tr>')
        else:out.append('<p>'+txt(s)+'</p>')
    return ''.join(out)
data={}
for seed in ('281115','321492'):
    maps=[]
    for directory in [ev/'validation'/'g12',ev/'validation']:
        src=np.load(directory/f'{seed}-grid.npz')
        z=src['z']; assert z.shape==(384,384) and src['dx']==60 and np.isfinite(z).all()
        q=np.round(np.maximum(0,z)*10)
        assert q.max()<32767
        maps.append(base64.b64encode(q.astype('<u2').tobytes()).decode())
    data[seed]=maps
inventory=ev/'controls'/'inventory.csv'
if '--test' in sys.argv:
    sys.path.insert(0,str(root/'engine'))
    from inventory import specification
    records=[dict(island=s,id=i,requirement=n,section=c,evidence_required=r,observation='No data in layout test.',evidence_status='MISSING') for s in ('281115','321492') for i,(c,n,r) in specification().items()]
    output=Path('/tmp/review-layout.html')
else:
    records=list(csv.DictReader(inventory.open()))
    output=Path(sys.argv[1])
    assert len(records)==368 and all(r['verdict']=='UNVERIFIED' for r in records)
for s in data:
    ids=[r['id'] for r in records if r['island']==s]
    assert ids==list(map(str,range(1,169)))+[f'A{n:02}' for n in range(1,17)]
records=[{k:r[k] for k in ('island','id','requirement','section','observation','evidence_status','evidence_required')} for r in records]
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
doc=Path(__file__).with_name('results.html').read_text()
doc=doc.replace('/*MAPS*/',js(data)).replace('/*ITEMS*/',js(records)).replace('<!--BODY-->',report((root/'RESULTS.md').read_text()))
for key in ('screens/3d','controls'):
    f=ev/key/'281115-river.jpg'
    doc=doc.replace('[[%s]]'%key,'data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode())
if '--test' not in sys.argv:
    from river_inspector import inspect
    base=Path(__file__).parent
    doc=doc.replace('<!--STREAMS-->',(base/'river_inspector.html').read_text()).replace('/*INSPECTOR*/',(base/'river_inspector.js').read_text().replace('/*RIVERS*/',js(inspect(ev))))
else:doc=doc.replace('refreshRivers()','void 0')
output.write_text(doc);print(output,output.stat().st_size)
