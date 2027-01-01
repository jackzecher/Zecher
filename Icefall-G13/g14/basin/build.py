"""Assemble an offline atlas, avoiding a single giant string at runtime."""
import argparse,base64,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def build(source,output):
    j=json.loads((source/'metadata.json').read_text())
    r=json.loads((source/'raster.json').read_text())
    if j['seed']!=r['seed'] or j['input_sha256']!=r['identity']:
        raise ValueError('graph and rasters drawn from different archives')
    j['raster']=r
    template=(HERE/'atlas.html').read_text()
    for key,path in [('STYLE','atlas.css'),('GRAPH','graph.js'),('APP','app.js')]:
        template=template.replace('/*'+key+'*/',(HERE/path).read_text())
    template=template.replace('__SEED__',str(j['seed']))
    template=template.replace('__METADATA__',json.dumps(j,separators=(',',':'),allow_nan=False).replace('<',r'\u003c'))
    first,last=template.split('<!--PACK-->')
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=output.with_suffix('.tmp')
    with temp.open('wb') as f:
        f.write(first.encode())
        for key in ('habitat','nw','ne','sediment','model'):
            file='model.gz' if key=='model' else key+'.webp'
            with (source/file).open('rb') as piece:
                while b:=piece.read(384*1024):
                    f.write(f'<script data-part="{key}" type="application/octet-stream">'.encode())
                    f.write(base64.b64encode(b))
                    f.write(b'</script>\n')
        f.write(last.encode())
    temp.replace(output)
    print(output,output.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    build(**vars(p.parse_args()))
