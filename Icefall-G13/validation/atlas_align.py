"""Independent registration check between shipping atlas, WebGL data and 60 m grading bed."""
from pathlib import Path
import numpy as np, json, base64, gzip,struct
p=Path('out');ev=Path('evidence')
src=Path('viewer/atlas.html').read_text()
a,b=src.split('/*DATA*/')
f=(p/'Icefall-G13-Atlas.html').read_text()
assert f.startswith(a) and f.endswith(b)
obs={}
for d in json.loads(f[len(a):-len(b)]):
 n=d['n'];seed=str(d['seed'])
 raw=gzip.decompress(base64.b64decode(d['blob']))
 t=np.frombuffer(raw,'u1',2*n*n).reshape(2,n,n).astype('u2')
 z=(t[0]*256+t[1]).cumsum(axis=0).cumsum(axis=1).astype('u2').view('i2')*.25
 buf=gzip.decompress((p/f'controls/{seed}.bin').read_bytes())
 head=json.loads(buf[4:4+struct.unpack_from('<I',buf)[0]])
 assert d['origin']==head['origin']
 grid=np.load(ev/f'validation/{seed}-grid.npz')['bed']
 x,y=map(int,d['origin']);u=(7680-x)//20;v=(7680-y)//20
 # The viewer follows the land centroid, the grading window the model centre.
 # Compare all 60 m footprints fully inside both. Count any omitted land separately.
 ul=max(0,(-u+2)//3);ur=min(384,(n-u)//3);vl=max(0,(-v+2)//3);vr=min(384,(n-v)//3)
 sub=z[v+3*vl:v+3*vr,u+3*ul:u+3*ur]
 assert sub.shape==(3*(vr-vl),3*(ur-ul))
 overlap=np.zeros_like(grid,bool);overlap[384-vr:384-vl,ul:ur]=True
 ref=grid[384-vr:384-vl,ul:ur]
 delta=np.abs(sub[::-1,:].reshape(vr-vl,3,ur-ul,3).mean((1,3))-ref)
 memo=dict(seed=seed,three_and_atlas_origin_m=[x,y],survey_cells=delta.size,land_omitted=int(((grid>0)&~overlap).sum()),max_m=float(delta.max()),mean_absolute_m=float(delta.mean()),above_half_quantization=int((delta>.125001).sum()))
 print(memo,flush=True)
 assert memo['above_half_quantization']==0
 obs[seed]=memo
(ev/'atlas-registration.json').write_text(json.dumps(obs,indent=2))
