"""Exact G13 fluvial ABI for a single selected diagnostic replay with C2."""
from pathlib import Path
import ctypes as ct,sys
import history

KEYS='rec length ord area ocean mode w q Kr Ks Kt qc m dt gl extra trap bed sed out book p nb L fast hist age freq floodlog'.split()
CONSTANT={'Kt','m','dt','trap'}
WRITES={'bed','sed','out','book','hist','age','freq','floodlog'}


def snapshot(np,n,args):
    assert len(args)==len(KEYS)
    result={}
    for k,ptr in zip(KEYS,args):
        if k in CONSTANT:
            result[k]=ptr.value
            continue
        size=dict(p=n+1,book=8,floodlog=6).get(k,n)
        if k in ('nb','L'):size=int(result['p'][-1])
        typ=ct.c_int if k in {'rec','ord','p','nb'} else ct.c_uint8 if k in {'ocean','mode'} else ct.c_double
        result[k]=np.ctypeslib.as_array(ct.cast(ptr,ct.POINTER(typ)),shape=(size,)).copy()
    return result


def run(build,reference,linear,work,dest,draw):
    setup=history.setup
    event=237
    def tapped(b,r,d):
        np,form,folder=setup(b,r,d)
        expected=np.load(work/f'h{d}'/'bed.npy',mmap_mode='r')
        advance=form.Island.advance
        old=form.lib.fluvial13
        step=0
        def track(island,dt):
            nonlocal step
            step+=1
            captured=[]
            def call(n,*args):
                a=snapshot(np,n,args)
                ret=old(n,*args)
                issued=snapshot(np,n,args)
                for k in KEYS:
                    if k in WRITES:a['post_'+k]=issued[k]
                    else:np.testing.assert_array_equal(a[k],issued[k])
                captured.append((a,ret))
                return ret
            if step==event:form.lib.fluvial13=call
            try:result=advance(island,dt)
            finally:
                if step==event:form.lib.fluvial13=old
            np.testing.assert_array_equal(expected[step],island.f['bed'])
            if step==event:
                (a,passes),=captured
                np.savez(dest/f'capture{draw}.npz',**a,passes=passes)
                print('saved',draw,passes,a['bed'][10120],a['post_bed'][10120],flush=True)
            return result
        form.Island.advance=track
        return np,form,folder
    history.setup=tapped
    history.run(build,reference,dest/f'native{draw}',linear,draw,281115,'original',1,event)


if __name__=='__main__':run(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
