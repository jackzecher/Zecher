"""With 'mass', landslides see exactly the rock they saw before, and wear sees exactly the finer rock."""
import sys,os,numpy as np
from pathlib import Path
S=Path(os.environ['COAST_WORK']);G=S/'gpt/Icefall-G13';sys.path.insert(0,str(S/'code'));sys.path.insert(0,str(G/'g14/integrated'));sys.path.insert(0,str(Path(__file__).resolve().parent))
import grow,types
cls,plan=grow.engine(Path(sys.argv[1]).resolve());import form,world,finerock
g=np.random.default_rng(1);box=[18240.,15840.,20160.,17760.];xy=np.vstack([g.uniform([box[0],box[1]],[box[2],box[3]],(20000,2)),g.uniform([10000,10000],[30000,30000],(5000,2))]);m=np.r_[np.full(20000,4),np.ones(5000,int)].astype('i4');h=g.uniform(0,800,len(xy));cum=np.zeros(len(xy));form.FINE=dict(m=4,box=box,draw=0)
def go(what):
    geo=world.Geology(281115);isl=types.SimpleNamespace(geo=geo,mesh=types.SimpleNamespace(xy=xy,m=m,N=len(xy)))
    if what:finerock.install(isl,what,0)
    gg=geo.at(xy);R=[geo.rock(gg,h,cum) for _ in range(2)];assert all(np.array_equal(a,b) for a,b in zip(*R));return R[1]+(gg['rms'].copy(),gg['corr'].copy())
a,b,c=go(''),go('cracks,layers'),go('cracks,layers,mass')
print('wear: same as the finer rock',np.array_equal(b[0],c[0]),'| landslide cohesion, friction inputs: same as the plain rock',np.array_equal(a[1],c[1]),np.array_equal(a[3],c[3]),np.array_equal(a[4],c[4]));k=slice(0,20000);print('cohesion in the square, kPa, 5/50%%: plain %.0f/%.0f, finer rock %.0f/%.0f'%(*np.percentile(a[1][k],[5,50])/1e3,*np.percentile(b[1][k],[5,50])/1e3));assert np.array_equal(b[0],c[0]) and np.array_equal(a[1],c[1]) and np.array_equal(a[3],c[3]) and np.array_equal(a[4],c[4]);print('pass')
