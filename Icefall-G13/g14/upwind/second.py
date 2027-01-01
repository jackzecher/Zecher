"""R2 hooks repeated with C2 in place. Run one process per compiler target."""
from pathlib import Path
import sys,json
import history
from locate import OBS

SAMPLE=(230,235,236,237,238,239,240,241,245)


def run(build,reference,linear,work,out,draw):
    base=history.setup
    results={}
    def tapped(b,r,n):
        np,form,folder=base(b,r,n)
        replay=np.load(work/f'h{n}'/'bed.npy',mmap_mode='r')
        assert replay.shape==(333,37881)
        advance=form.Island.advance
        clock=0
        def step(m,dt):
            nonlocal clock
            clock+=1
            live=clock in SAMPLE
            if live:
                data={}
                def record(frame,event,arg):
                    if frame.f_code is not advance.__code__:return None
                    if event=='line' and frame.f_lineno in OBS:
                        tag=OBS[frame.f_lineno]
                        data[tag]=m.f['bed'].copy()
                        data['sed_'+tag]=m.f['sed'].copy()
                        if tag=='supply':
                            for k in ('Q','rec','mode','w','ln','run'):
                                data[k]=frame.f_locals[k].copy()
                    return record
                sys.settrace(record)
            try:ret=advance(m,dt)
            finally:
                if live:sys.settrace(None)
            if not np.array_equal(m.f['bed'],replay[clock]):raise ValueError(('lost replay',n,clock))
            if live:
                assert all(k in data for k in OBS.values())
                np.testing.assert_array_equal(data['before'],replay[clock-1])
                np.testing.assert_array_equal(data['end'],replay[clock])
                first=out/'probes0'/f'{clock}.npz'
                if n==0:np.savez(first,**data)
                else:
                    with np.load(first) as z:original=dict(z)
                    stat=results[clock]=dict()
                    for k in OBS.values():
                        h=original[k]-data[k]
                        soil=original['sed_'+k]-data['sed_'+k]
                        v=abs(h)
                        spot=int(np.argmax(v))
                        a=[original,data]
                        stat[k]=dict(vertex=spot,location=m.mesh.xy[spot].tolist(),
                            max_m=float(v[spot]),mean_m=float(v.mean()),
                            above_cm=int((v>.01).sum()),above_m=int((v>1.).sum()),
                            max_rock_m=float(abs(h-soil).max()),max_sed_m=float(abs(soil).max()),
                            incoming=[float(x['before'][spot]) for x in a],local=[float(x[k][spot]) for x in a],
                            sediment=[float(x['sed_'+k][spot]) for x in a],
                            receiver=[int(x['rec'][spot]) for x in a],Q=[float(x['Q'][spot]) for x in a],
                            mode=[int(x['mode'][spot]) for x in a])
                    stat['network']={k:int((original[k]!=data[k]).sum()) for k in ('mode','rec')}
                    for k in ('Q','w','ln','run'):
                        stat['network'][k]=float(abs(original[k].astype(float)-data[k]).max())
                    peak=max(OBS.values(),key=lambda k:stat[k]['max_m'])
                    print('sample',clock,peak,stat[peak]['max_m'],flush=True)
            return ret
        form.Island.advance=step
        return np,form,folder
    history.setup=tapped
    history.run(build,reference,out/f'probes{draw}',linear,draw,281115,'original',1,max(SAMPLE))
    if draw==1:
        assert set(results)==set(SAMPLE)
        (out/'second.json').write_text(json.dumps(results,allow_nan=False,indent=1)+'\n')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
