"""Build a standalone requirement browser. Reference links point at one fixed draft."""
import base64,hashlib,io,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
G=HERE.parent
sys.path.insert(0,str(G/'fabric'))
from film import load,relief

PIN='ae89771d706e9be4231d36300c3695731fbfefe3'
FROZEN='df741c641682c8d0f444b61c13eb0078b00f6c5dc180f1f89a5cd70925ee1963'


def main(before,after,out):
    out.mkdir(parents=True,exist_ok=True)
    def read(name):
        return json.loads((G/'coverage'/f'{name}.json').read_bytes())
    def css(name):return (HERE/name).read_text()
    manifest=G/'coverage'/'manifest.json'
    assert hashlib.sha256(manifest.read_bytes()).hexdigest()==FROZEN
    inv,ev,gates=read('inventory'),read('evidence'),read('gates')
    rows=[dict(**r,**ev[r['id']]) for r in inv]
    assert len(rows)==184 and len(gates)==64 and len({r['id'] for r in rows+gates})==248
    images={}
    for seed in [281115,321492]:
        for key,d in [('G13',before),('F1',after)]:
            name=f'{key}-{seed}'
            a=load(d,seed,G/'fabric'/'evidence'/(name+'.json'))
            b=io.BytesIO()
            relief(a['b'][-1],a['h'][-1],a['sea'][-1],n=640).save(b,'WEBP',quality=95)
            images[name]='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
    data=json.dumps(dict(pin=PIN,images=images,tables=[rows,gates]),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    html=css('index.html').replace('/*DESK_CSS*/',css('layout.css')).replace('/*DESK_JS*/',css('app.js')).replace('/*DESK_DATA*/',data)
    file=out/'Icefall-Review.html'
    file.write_text(html)
    print(file,len(html),hashlib.sha256(file.read_bytes()).hexdigest())


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
