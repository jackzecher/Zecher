"""Add tributary navigation to an I7 section + river map. The arrays stay byte-identical."""
from pathlib import Path
import argparse,json
from audit import digest,SEEDS

D=Path(__file__).resolve().parent

def extend(src,out,s):
    text=src.read_text()
    def part(t,key):
        return t.split('<script id="'+key+'" type="',1)[1].split('>',1)[1].split('</script>',1)[0]
    meta=json.loads(part(text,'index'))
    course=json.loads((D/'i7'/f'{s}-course.json').read_text())
    if not (meta['seed']==s and meta['id']==course['terrain'] and meta['outlet']==course['outlet']
            and meta['section']['id']==meta['id'] and 'const mainCourse=' in text):
        raise ValueError('input island')
    def replace(a,b):
        nonlocal text
        if text.count(a)!=1:raise ValueError(a)
        text=text.replace(a,b)
    replace('</style>',(D/'sources.css').read_text()+'\n</style>')
    replace('function hydro(){',(D/'sources.js').read_text()+'\nfunction hydro(){')
    replace('<span id="riverQ">','<button id="supplyTrace">Water sources</button><span id="riverQ">')
    replace('function events(){',"function events(){\n  $('supplyTrace').onclick=showSources;")
    replace('Trace through here</button>','Trace through here</button><button id="pointSupply">Water sources</button>')
    replace("if(land)$('trace').onclick","if(land)$('pointSupply').onclick=()=>sourcePanel(i);\n  if(land)$('trace').onclick")
    original=src.read_text()
    for key in ('index','pack'):
        if part(original,key)!=part(text,key):raise ValueError(key)
    with out.open('x') as f:f.write(text)
    print(s,digest(src),digest(out),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    extend(**vars(p.parse_args()))
