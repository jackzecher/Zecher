import sys,base64
from pathlib import Path
P=Path(__file__).parent; r=lambda n:(P/n).read_text(); h=r('index.html').replace('/*COMMON*/',r('common.glsl').strip()).replace('/*VERT*/',r('terrain.vert')).replace('/*FRAG*/',r('terrain.frag'))
data=''.join(f'<script type="text/plain" id="d{Path(a).stem}">{base64.b64encode(Path(a).read_bytes()).decode()}</script>\n' for a in sys.argv[2:])
h=h.replace('<!--DATA-->',data).replace('/*APP*/',r('app.js')); Path(sys.argv[1]).write_text(h); print(sys.argv[1],len(h)//1000,'kB')
