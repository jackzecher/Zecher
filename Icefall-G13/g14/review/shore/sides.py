"""The one constant of 'cut from every side': the share that lets a straight cliff go back as fast as in the engine, on the engine's kind of mesh."""
import sys;sys.argv=['x',sys.argv[1]];src=open(__file__.replace('sides.py','test_shore.py')).read().split('# 1  with')[0];exec(compile(src.replace('__file__',repr(__file__)),'t','exec'))
def back(sp,m,own,c=.75,seed=1,turn=0.):
    L2.sides(d(c));q=Patch(400,160,sp,seed);x=q.xy[:,0]+np.tan(turn)*(q.xy[:,1]-80);q.start(np.where(x<100,-8.,20.));q.m[:]=m;q.all=own;A0=q.A[q.bed>0].sum()
    for t in range(12):q.step(500.,bool(own))
    return (A0-q.A[q.bed>0].sum())/160
for sp,m in((5.,4),(2.,10)):
    for turn in(0.,.5):
        e=np.mean([back(sp,m,0,seed=s,turn=turn) for s in(1,2)]);r=[np.mean([back(sp,m,1,c,s,turn) for s in(1,2)]) for c in(.6,.7)];c=.6+.1*(e-r[0])/(r[1]-r[0]);print('%g m, shore turned %2.0f deg: engine %.1f m, share .60 -> %.1f, .70 -> %.1f | equal at %.3f'%(sp,np.degrees(turn),e,*r,c),flush=True)
