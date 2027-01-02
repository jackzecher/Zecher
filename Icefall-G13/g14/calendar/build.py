"""Build a single offline page including images and the variable-flow archive."""
import base64,json,hashlib,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent

def build(study,rasters,seed,out):
    p=study/str(seed)
    j=json.loads((p/'meta.json').read_text())
    r=rasters/str(seed)
    if j['raster']!=json.loads((r/'raster.json').read_text()) or j['seed']!=seed:
        raise ValueError('unpaired terrain')
    with (p/'days.gz').open('rb') as h:
        if hashlib.file_digest(h,'sha256').hexdigest()!=j['identity']:raise ValueError('daily archive')
    template=(HERE/'calendar.html').read_text().replace('/*STYLE*/',(HERE/'style.css').read_text())
    template=template.replace('/*SCRIPT*/',(HERE/'rivers.js').read_text())
    first,last=template.replace('__SEED__',str(seed)).replace('__META__',json.dumps(j,separators=(',',':'),allow_nan=False)).split('<!--PACK-->')
    out.mkdir(parents=True,exist_ok=True)
    dest=out/f'Icefall-River-Years-{seed}.html'
    with dest.with_suffix('.tmp').open('wb') as f:
        f.write(first.encode())
        for k,path in [('terrain',r/'nw.webp'),('cover',r/'habitat.webp'),('data',p/'days.gz')]:
            with path.open('rb') as h:
                while chunk:=h.read(393216):
                    f.write(f'<script type="application/octet-stream" data-id="{k}">'.encode()+base64.b64encode(chunk)+b'</script>\n')
        f.write(last.encode())
    dest.with_suffix('.tmp').replace(dest)
    print(dest,dest.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('study','rasters'):p.add_argument(k,type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    build(**vars(p.parse_args()))
