"""Intercept one historical fluvial input. Use independent buffer copies for every call."""
from pathlib import Path
import argparse,hashlib,shutil,tempfile,subprocess,ctypes as ct,json,sys
import numpy as np
from audit import SEEDS,digest,write
from sheetbuild import change,invoke,ptr,identify
import coastal,contact,trial,grow

HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def rawsha(a):return hashlib.sha256(a.tobytes()).hexdigest()

def prepare(w,dest):
    identify(w)
    dest.mkdir(parents=True,exist_ok=False)
    src=w/'c7/sheets.cpp'
    body=change(src.read_text(),'D rotten,D*report){','''D rotten,D*report,I budget,I flip,
     D*cutBeforeBank,D*affine,D*recovery,I*selected,I*changes){''')
    body=change(body,'pass<12','pass<budget')
    body=change(body,'if(pass<6)','if(pass<flip)')
    body=change(body,'    if(!chg)break;', '''    changes[pass]=chg;
    if(!chg)break;''')
    body=change(body,'    if(mode[i]==0 && dh<0.){','''    if(mode[i]==0){
        cutBeforeBank[i]=-dh;affine[i]=lastK[i];recovery[i]=lastPre[i];selected[i]=used[i];
    }
    if(mode[i]==0 && dh<0.){''')
    from pivot import patch
    body=patch(body)
    body=change(body,'I*selected,I*changes){','I*selected,I*changes,uint64_t*labels){')
    body=change(body,'    changes[pass]=chg;', '''    changes[pass]=chg;
    uint64_t label=14695981039346656037ULL;
    for(I i=0;i<N;i++)if(!ocean[i]&&mode[i]==0){
        label^=uint64_t(used[i]+2);label*=1099511628211ULL;
    }
    labels[pass]=label;''')
    target=dest/'probe.cpp'
    with target.open('x') as f:f.write(body)
    so=dest/'probe.so'
    subprocess.run(['g++',*read(w/'sheets.json')['compiler'],'-I',w/'c7','-I',w/'build/engine',
                  target,'-o',so],check=True)
    write(dest/'probe.json',dict(original=digest(src),source=digest(target),binary=digest(so),
          python=digest(Path(__file__)),pivot=digest(HERE/'pivot.py')))

def opened(folder,n,tmp):
    # Read compressed archives without touching the uncompressed copies.
    meta=folder/f'stage{n}.json'
    shutil.copyfile(meta,tmp/meta.name)
    for name,sha in read(meta)['files'].items():
        if name not in [f'stage{n}{x}.npz' for x in ('','-restart','-hist')]:raise ValueError(name)
        p=folder/name
        out=tmp/name
        if p.exists():out.symlink_to(p.resolve())
        else:
            import zstandard
            with p.with_suffix('.npz.zst').open('rb') as src,out.open('xb') as dst:
                zstandard.ZstdDecompressor().copy_stream(src,dst)
        if digest(out)!=sha:raise ValueError(name)

def copyargs(args):
    n=args[0]
    buffers={i:trial.array(args[i],size).copy() for i,size in
             [(18,n),(19,n),(20,n),(21,8),(26,n),(27,n),(28,n),(29,6)]}
    return [ptr(buffers[i]) if i in buffers else x for i,x in enumerate(args)],buffers

def details(args,profile,probe,xy,budget,flip,ref):
    n=args[0]
    arg,buf=copyargs(args)
    cut,K,pre=[np.zeros(n) for _ in range(3)]
    selected=np.full(n,-9,dtype='i4')
    changes=np.zeros(budget,dtype='i4')
    labels=np.zeros(budget,dtype='u8')
    def fn(*a):return probe(*a,budget,flip,ptr(cut),ptr(K),ptr(pre),ptr(selected),ptr(changes),labels.ctypes.data_as(ct.c_void_p))
    code,row=invoke(fn,arg,*profile)
    same=all(np.array_equal(ref[k],v) for k,v in buf.items())
    if flip==6 and not same:raise ArithmeticError('instrumentation changed outputs')
    if flip==6 and code>=budget:print('inherited cap')
    phase,idx,material,distance,fraction,edges,factors,rotten=profile
    x=lambda i:trial.array(args[i],n)
    A,kr,ks,sed=x(4),x(9),x(10),x(19)
    m=(cut>0)&(selected!=-9)
    loose=np.minimum(np.maximum(cut,0.),sed)
    hard=np.maximum(0.,cut-sed)
    work=loose/ks+hard/kr
    # Independent direct overlaps, without the affine intercept.
    error_layer=0
    for i in np.flatnonzero(m&(hard>0)&(idx>=0)):
        bottom=phase[i]-hard[i]
        end=int(np.searchsorted(edges,bottom)-1)
        j=idx[i]
        if end<0 or end>j:raise ValueError('sheet bounds')
        error_layer+=int(selected[i]!=end)
        if end==j:continue
        lengths=np.minimum(phase[i],edges[end+1:j+2])-np.maximum(bottom,edges[end:j+1])
        mass=material[i]*factors[end:j+1]
        scale=(1.-fraction[i])*mass+fraction[i]*np.maximum(mass,rotten)
        work[i]=loose[i]/ks[i]+np.sum(lengths/(kr[i]*scale/scale[-1]))
    err=np.where(m,np.abs(cut-pre-work*K),0.)
    np.testing.assert_allclose(err.max(),row['peak_defect_m'],rtol=1e-9,atol=1e-9)
    if (err>1e-8).sum()!=row['defects_over_1e8th_m']:raise AssertionError('threshold disagreement')
    wrong=m&(cut<sed)&(selected!=-2)
    other=m&(cut>sed)&(selected==-2)
    i=int(np.argmax(err))
    book=buf[21]
    balance=book[0]+book[1]-book[2]
    threshold=1e-3*max(abs(book[0]),abs(book[1]),abs(book[2]))
    history=[f'{v:016x}' for v in labels[:code+1]]
    period=next((k for k in range(1,len(history)//3+1) if history[-3*k:]==history[-k:]*3),None)
    result=dict(budget=budget,reverse_until=flip,changed=changes[:code+1],converged=code<budget,
      label_hash_tail=history[-6:],apparent_period=period,
      unchanged=same,wrong_rock=wrong.sum(),wrong_loose=other.sum(),wrong_sheet=error_layer,
      significant_wrong_rock=(wrong&(err>1e-8)).sum(),significant_other=((~wrong)&(err>1e-8)).sum(),
      worst=dict(id=i,xy_m=xy[i],sed_m=sed[i],cut_m=cut[i],K_selected=K[i],K_loose=ks[i],
                 K_rock=kr[i],offset=pre[i],integrated_work=work[i],equivalent_m=err[i]),
      clip_m3=book[4],export_m3=book[1],mass_error_m3=balance,minimum_sed_m=buf[19].min(),
      max_abs_surface_difference_m=np.abs(ref[18]-buf[18]).max(),export_difference_m3=book[1]-ref[21][1],
      work=row,bed_sha=rawsha(buf[18]),material_check=bool(code<budget and not (error_layer or wrong.any() or other.any()) and
        err.max()<=1e-8 and abs(balance)<=threshold and buf[19].min()>=0))
    return result

class Captured(Exception):pass

def audit_call(w,folder,s,n,dest,args,model,expected,probe):
    is_sheet=(w/'sheets.json').exists()
    nnode=args[0]
    refargs,ref=copyargs(args)
    if is_sheet:
        phase,idx,material,distance=model.g['_sheet']
        fraction=1.-np.exp(-model.f['rot']/4.)
        profile=(phase,idx,material,distance,fraction,*model.geo.strata,model.par['Krot'])
        so=ct.CDLL(str(w/'c7/sheets.so'))
        status,actual=invoke(so.sheet_fluvial,refargs,*profile)
        if actual!=expected['sheets']:raise ArithmeticError(('original sheet replay',actual,expected['sheets']))
    else:
        profile=(np.zeros(nnode),np.full(nnode,-1,dtype='i4'),np.ones(nnode),np.full(nnode,1e8),
                  np.zeros(nnode),np.array([-1.,1.]),np.ones(1),model.par['Krot'])
        status=ct.CDLL(str(w/'c7/column0.so')).fluvial13(*refargs)
    report={}
    for name,budget,flip in [('original',12,6),('free12',12,12),('free96',96,96),('pivot',256,-1)]:
        ans=details(args,profile,probe,model.mesh.xy,budget,flip,ref)
        report[name]=ans
        print(s,n,name,ans['converged'],len(ans['changed']),ans['significant_wrong_rock'],
              ans['significant_other'],ans['worst']['equivalent_m'],ans['max_abs_surface_difference_m'],flush=True)
    write(dest,dict(seed=s,checkpoint=n,step=expected['step'],node_count=nnode,
            model=read(folder/'start.json')['model'],prior_bed=read(folder/f'stage{n}.json')['bed_sha256'],
            dt=expected['dt'],original_status=status,inputs={str(i):rawsha(trial.array(args[i],nnode))
            for i in (4,7,8,9,10,12,15,16,18,19)},trials=report))

def run(w,s,n,build,dest):
    w=w.resolve()
    stamp=read(build/'probe.json')
    if digest(HERE/'pivot.py')!=stamp['pivot']:raise ValueError('pivot identity')
    if digest(build/'probe.so')!=stamp['binary'] or digest(Path(__file__))!=stamp['python']:
        raise ValueError('probe identity')
    is_sheet=(w/'sheets.json').exists()
    if is_sheet:identify(w)
    else:contact.identify(w)
    so=ct.CDLL(str((build/'probe.so').resolve()))
    cls,plan=grow.engine(w)
    folder=w/'primary'/str(s)
    index=read(folder/f'stage{n}.json')['step']
    expected=json.loads((folder/'steps.jsonl').read_text().splitlines()[index])
    class Watch(coastal.Observer):
        mode='hydraulic'
        mobile=True
        def fluvial13(self,*args):
            if self.row['step']!=index+1 or self.dt!=expected['dt']:raise ValueError('date')
            audit_call(w,folder,s,n,dest,args,self.model,expected,so.sheet_fluvial)
            raise Captured
    trial.Recorder=Watch
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        root=Path(tmp)
        opened(folder,n,root)
        obj=cls.restart(root,n,root/'trial')
        trial.attach(obj)
        try:obj.run(plan[n])
        except Captured:return
        raise ValueError('no observation')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('prepare','run'):
        q=sub.add_parser(cmd)
        q.add_argument('w',type=Path)
        if cmd=='run':
            q.add_argument('s',type=int,choices=SEEDS)
            q.add_argument('n',type=int,choices=range(1,6))
            q.add_argument('build',type=Path)
        q.add_argument('dest',type=Path)
    a=vars(p.parse_args())
    {'prepare':prepare,'run':run}[a.pop('cmd')](**a)
