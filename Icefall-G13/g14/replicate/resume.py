"""Keep full precision but split large Chromium transfers, restart only matching pairs."""
import sys,hashlib,numpy as np
from pathlib import Path
import feasible,banks
orig=banks.survey
dest=Path(sys.argv[1]).parent/'chunks'
dest.mkdir(exist_ok=True)
prefix=hashlib.sha256()
for path in (sys.argv[2:5]+[banks.__file__,feasible.__file__]):
 with open(path,'rb') as f:prefix.update(hashlib.file_digest(f,'sha256').digest())
count=0
def cached(p,xy):
 global count
 if len(xy)>165:return np.concatenate([cached(p,xy[j:j+125]) for j in range(0,len(xy),125)])
 h=prefix.copy();h.update(p.url.encode());h.update(np.asarray(xy.shape).tobytes());h.update(np.ascontiguousarray(xy,'f8').tobytes())
 path=dest/(h.hexdigest()+'.npy')
 if path.exists():
  z=np.load(path,allow_pickle=False).astype(float)
  if not np.isfinite(z).all() or z.shape!=xy.shape[:-1]+(3,):raise ArithmeticError('cache')
 else:
  z=orig(p,xy)
  v=z.astype('f4')
  if not np.array_equal(z,v):raise ValueError('conversion')
  tmp=path.with_suffix('.tmp.npy');np.save(tmp,v);tmp.replace(path)
 count+=1
 if count%20==0:print('blocks',count,'viewer',p.url.split('/')[-1],flush=True)
 return z
feasible.survey=cached
feasible.main(*sys.argv[1:])
