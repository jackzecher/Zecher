"""One-sided C4 exclusion. Same rule as g14/regolith/water.py, without worker limits."""
from pathlib import Path
import sys
import numpy as np
from inland import run


def exclude(c,f,form):
    n=len(c['bed'])
    v,d=form.v,form.d
    ocean=np.empty(n,np.uint8)
    h=np.empty(n)
    ice=f['l_H']
    rim=f['rim']
    assert ice.flags.c_contiguous and rim.flags.c_contiguous
    result=form.lib.route(n,v(c['p']),v(c['nb']),v(c['L']),v(c['bed']),v(ice),v(rim),d(0.),
                          v(ocean),v(h),v(np.empty(n,np.int32)),v(np.empty(n)),v(np.empty(n,np.int32)))
    assert result==n
    water=h-c['bed']
    assert np.all(water[ocean==0]>=-1.e-8)
    grounded=(ocean==0)&(ice>0.)
    dry=(ocean==0)&(ice==0.)&(water<=.05)&~c['zone']
    assert dry.dtype==bool
    c['fw']=np.where(np.repeat(grounded,np.diff(c['p']))|grounded[c['nb']],0.,c['fw'])
    result=dict(dry_mobile=int(np.sum(dry&(c['mob']>0.))),grounded=int(grounded.sum()),
                dry_mobile_m2=float(c['area'][dry&(c['mob']>0.)].sum()))
    c['mob'][dry|grounded]=0.
    return result


if __name__=='__main__':
    run(*map(Path,sys.argv[1:-1]),sys.argv[-1],exclude=exclude)
