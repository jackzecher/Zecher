"""Build without remote content or a network runtime."""
from pathlib import Path
import json,sys,base64
HERE=Path(__file__).resolve().parent
def build(dest,seed):
    items=[base64.b64encode((dest/f'{seed}-{j}-{name}.webp').read_bytes()).decode()
           for name in ['relief','mantle'] for j in range(2)]
    template=(HERE/'index.html').read_text()
    for name,data in [('CSS',(HERE/'style.css').read_text()),('META',(dest/f'{seed}-index.json').read_text()),
                      ('JS',(HERE/'divides.js').read_text()),('IMGS',json.dumps(items)),('GRAPH',(dest/f'{seed}-graph').read_text())]:
        assert template.count('@@'+name+'@@')==1
        template=template.replace('@@'+name+'@@',data)
    (dest/f'Icefall-Divides-{seed}.html').write_text(template)
if __name__=='__main__':build(Path(sys.argv[1]),int(sys.argv[2]))
