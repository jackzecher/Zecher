"""Conservative supermesh remap. Integrate products of basis functions on each
old/new triangle intersection. Piecewise linear bed uses one lumped-mass
defect correction which preserves planes. Stocks are positivity-preserving."""
import ctypes as ct
from pathlib import Path
import numpy as np
from form import v,d,W
def transfer(M,o,fields):
    lib=ct.CDLL(str(Path(__file__).with_name('project.so')))
    new=M.carry(o,fields)
    names=[k for k in ('bed','sed','pend','onice','gw','iceprev','overbank','dune') if k in fields]
    src=[np.ascontiguousarray(fields[k],dtype='f8') for k in names]
    dst=[np.empty(M.N) for k in names]
    ptr=lambda arrays:(ct.c_void_p*len(arrays))(*(a.ctypes.data for a in arrays))
    n=int(max(30,np.sqrt(o.N)))
    lib.project(n,d(W/n),len(o.tri),v(o.xy),v(o.tri),len(M.tri),v(M.xy),v(M.tri),M.N,len(names),ptr(src),ptr(dst))
    for key,z in zip(names,dst):
        if key=='bed':
            q=new[key]; f=M.tri; a,b,c=M.xy[f[:,0]],M.xy[f[:,1]],M.xy[f[:,2]]
            area=((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))*.5
            vals=q[f]
            # M_consistent q integrated per triangle, row sums = lumped mass.
            z-=np.bincount(f.ravel(),((vals.sum(axis=1)[:,None]+vals)*(area/12.)[:,None]).ravel(),minlength=M.N)
            new[key]=q+z/M.area
        else:
            new[key]=z/M.area
        res=np.sum(new[key]*M.area)-np.sum(fields[key]*o.area)
        if abs(res)>max(.001,2.e-10*np.sum(abs(fields[key])*o.area)):
            raise ArithmeticError(f'nonconservative {key} transfer, residual {res}')
    return new
