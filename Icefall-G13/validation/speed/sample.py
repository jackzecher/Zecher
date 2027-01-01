"""Recover cost-sensitive linear system inputs from a development checkpoint.
Call the regular engine on an independent load. Cache only isolated kernel data.
"""
import os,sys,time,numpy as np,ctypes as ct,tempfile,argparse
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'engine'))
from from_b import load_b
form=load_b()
def toarray(p,n,dt=ct.c_double):
    return np.ctypeslib.as_array(ct.cast(p,ct.POINTER(dt)),shape=(n,)).copy()

def sample(inp,outdir,pitch,step):
    orig=form.lib.spread
    if hasattr(form,'shoreface_original'): raise ValueError('Do not wrap a second time')
    old=form.shoreface
    sizes={}
    def face(M,src,bed,sea,zone,pitch):
        sizes['zone']=zone.copy()
        sizes['sea']=float(sea)
        ts=time.process_time()
        ret=old(M,src,bed,sea,zone,pitch)
        sizes['face_time_cpu']=time.process_time()-ts
        return ret
    def capture(N,p,nb,L,fw,A,mob,pot,dt,it,bed,sed):
        state=dict(shapes)
        state.update(sizes)
        for k,v in [('bed',bed),('sed',sed),('pot',pot),('mob',mob)]:state[k]=toarray(v,N)
        state.update(dt=dt.value,it=it)
        ts=time.process_time()
        nstep=orig(N,p,nb,L,fw,A,mob,pot,dt,it,bed,sed)
        state.update(cpu_s=time.process_time()-ts,iterations=nstep)
        state.update(bed_out=toarray(bed,N),sed_out=toarray(sed,N))
        file=outdir/f'{I.seed}_{int(pitch)}m.npz'
        np.savez(file,**state)
        print(file.name,'area',N,'iterations',nstep,'cpu',state['cpu_s'],'face',state['face_time_cpu'],flush=True)
        return nstep
    try:
        with tempfile.TemporaryDirectory(dir=outdir) as tmp:
            I=form.Island.load(inp,tmp)
            if I.pitch!=pitch:
                I.pitch=pitch
                I.remesh(pitch)
            M=I.mesh
            shapes=dict(p=M.p,nb=M.nb,L=M.L,fw=M.fw,A=M.area,xy=M.xy)
            form.shoreface=face;form.lib.spread=capture
            I.advance(step)
            I.log.close()
    finally:
        form.lib.spread=orig;form.shoreface=old

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--checkpoint',default='stage2')
    p.add_argument('--runs',type=Path,default=root/'runs')
    p.add_argument('--seeds',type=int,nargs='+',default=[281115,321492])
    p.add_argument('--pitch',type=float,default=60.)
    p.add_argument('--step',type=float,default=5000.)
    args=p.parse_args()
    args.folder.mkdir(exist_ok=True,parents=True)
    for seed in args.seeds:
        sample(args.runs/str(seed)/(args.checkpoint+'.npz'),args.folder,args.pitch,args.step)
