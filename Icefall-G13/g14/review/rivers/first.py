"""State of an island after each of its first steps, for comparing two builds.  first.py BUILD OUT.npz [STEPS]   |   first.py compare A.npz B.npz"""
import sys,os
if sys.argv[1]=='compare':
    import numpy as np
    a,b=[np.load(f) for f in sys.argv[2:4]];n=0
    for k in sorted(a.files,key=lambda k:(int(k.split('_')[0]),k)):
        if k not in b.files:print('missing',k);continue
        if a[k].shape!=b[k].shape:print('step',k,'shapes',a[k].shape,b[k].shape);n+=1
        elif a[k].tobytes()!=b[k].tobytes():d=np.abs(a[k].astype(float)-b[k].astype(float));print('step',k,'differs at',int((d>0).sum()),'of',d.size,'| largest',d.max(),'| values about',float(np.abs(a[k]).max()));n+=1
        if n>=8:break
    print('no difference in',len(a.files),'arrays' if n==0 else 'arrays compared, differences found');sys.exit()
from pathlib import Path
G=Path(os.environ['COAST_WORK'])/'gpt/Icefall-G13';sys.path.insert(0,str(G/'g14/integrated'));sys.path.insert(0,str(Path(__file__).resolve().parent))
import grow,coastal,trial,tempfile,numpy as np
cls,plan=grow.engine(Path(sys.argv[1]).resolve());import form,law7
coastal.Observer.mobile=True;coastal.Observer.mode='hydraulic';trial.Recorder=coastal.Observer;law7.use(sys.argv[1],trial)
N=int(sys.argv[3]) if len(sys.argv)>3 else 30;keep={};out=Path(tempfile.mkdtemp(dir=os.environ['COAST_WORK']))/'o';out.mkdir();isl=cls(281115,out,None);trial.attach(isl);real=isl.advance;n=[0]
def adv(dt,*a,**k):
    r=real(dt,*a,**k);n[0]+=1
    for q in isl.f:keep[f'{n[0]}_{q}']=isl.f[q].copy()
    keep[f'{n[0]}_xy']=isl.mesh.xy.copy()
    if n[0]>=N:raise StopIteration
    return r
isl.advance=adv
try:isl.run(plan[0])
except StopIteration:pass
np.savez(sys.argv[2],**keep);print(sys.argv[1].split('/')[-1],n[0],'steps, year',isl.t)
