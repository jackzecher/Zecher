"""Build a tracer experiment in an empty scratch tree from frozen G13 kernels."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from contact_stage import append_contact,apply_contact

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'runs/g14-till'
HASHES = {
    'form.py':'3fc0d4710b11de8dd71d4f55f1a5dc2ecd0db893d1ebde974b8400d45881675e',
    'land.cpp':'432a8f6732fcdd05f6fe022aedc792deb483919a442906fbf506c50fc09cdf2c',
    'conservative.py':'803a48886da453060fb93397c4ab1074afc437cc2b2fe26b7809bc2b22ac2562',
}


def once(text, old, new):
    if text.count(old)!=1:
        raise RuntimeError(f"Unexpected source count for {old[:60]}")
    return text.replace(old,new,1)


def local_audit(text):
    text=once(text,'  vector<double> base(n);',"""  vector<double> initial(stock,stock+n),in(n,0.),out(n,0.);
  vector<double> base(n);""")
    text=once(text,'moved+=volume;',"""      in[j]+=volume;out[i]+=volume;
      moved+=volume;""")
    return once(text,'  book[0]=moved;',"""  for(int i=0;i<n;i++){
    double supplied=initial[i]*area[i]+in[i],used=stock[i]*area[i]+out[i];
    double error=abs(supplied-used),scale=max(supplied,used);
    if(!isfinite(scale)||error>1.e-8+1.e-10*scale)return -3;
    if(scale>0.){
      book[2]=max(book[2],error);
      book[3]=max(book[3],error/scale);
      book[4]+=error;
      book[5]++;
    }
  }
  book[0]=moved;""")


def glacier(cpp):
    """Preserve G13's original glacier entry point for pairing and smoke tests."""
    i=cpp.index("X int glacier(")
    j=cpp.index("// ---- raster helpers",i)
    extra=once(cpp[i:j],"X int glacier(", "X int observe_ice(")
    extra=once(extra,'D*book,int maxit){','D*book,int maxit,I n_frame,D*frame){')
    extra=once(extra,'     left-=dt;nst++;', (HERE/'cryoflux.inc').read_text()+'     left-=dt;nst++;')
    return cpp+'\n'+extra+'\n#include "equilibrate.cpp"\n#include "boxes.cpp"\n'


def observer(text):
    return once(once(once(text,
        '        H=None\n        if ice and', '        H=None\n        s._moments=None\n        if ice and'),
        '        lib.glacier(m,', '''        frame_count=max(1,int(np.ceil(yrs/s.par.get('frame_years',50.))))
        s._moments=np.zeros((frame_count,7,m,m))
        s._ice_years=yrs
        lib.observe_ice(m,'''),
        'v(us),v(bk),400)', 'v(us),v(bk),400,frame_count,v(s._moments))')


def transport(text):
    text='import stores\n'+text
    a=text.index('        # Most of what ice cuts')
    b=text.index('        load=np.zeros(N)',a)
    text=once(text,text[a:b],'''        on=f.setdefault('onice',np.zeros(N))
        inside=f.setdefault('inside',np.zeros(N))
        on0=(on*A).sum()+(inside*A).sum()
        coarse=np.where(iced,q['fm']*gl,0.)
        gs=gs-np.where(iced,q['fm']*gl*A/dt,0.)
''')
    a=text.index('        mor=np.zeros(N)')
    b=text.index('        vol=np.zeros(N)',a)
    text=once(text,text[a:b],'''        landing=f.setdefault('ice_landing',np.zeros(N))
        before_landing=landing.copy()
        stores.transfer(s,lib,H,ocean,coarse,dt)
        b0+=landing-before_landing
        del before_landing
''')
    text=once(text,"f['pend']=vol/A+mor","f['pend']=vol/A")
    text=once(text,'dp+=oni.sum()','''dp+=oni.sum()
        stores.finish(s,lib,H,iced)
''')
    text=once(text,"+(f['onice']*A).sum()-on0",
              "+(f['onice']*A).sum()+(f['inside']*A).sum()-on0")
    compile(text,'engine/form.py','exec')
    return text


def stage(name):
    if not name or not name.replace('-','').isalnum():
        raise ValueError('Use a fresh simple name')
    for file,h in HASHES.items():
        if hashlib.sha256((ROOT/'engine'/file).read_bytes()).hexdigest()!=h:
            raise ValueError(f'{file} changed')
    build=LAB/name
    if build.absolute()!=build.resolve():
        raise ValueError('Links are not accepted')
    build.mkdir(parents=True,exist_ok=False)
    eng=build/'engine'
    eng.mkdir()
    for k in (ROOT/'engine').iterdir():
        if k.suffix in {'.cpp','.hpp','.h','.py'}:
            shutil.copyfile(k,eng/k.name)
    shutil.copyfile(ROOT/'setup.py',build/'setup.py')
    (eng/'equilibrate.cpp').write_text(local_audit((ROOT/'validation/avalanche/equilibrate.cpp').read_text()))
    for f in ('boxes.cpp','stores.py','contact.hpp'):
        shutil.copyfile(HERE/f,eng/f)
    (eng/'land.cpp').write_text(append_contact(glacier((eng/'land.cpp').read_text())))
    cons=eng/'conservative.py'
    cons.write_text(once(cons.read_text(),"'pend','onice','gw'", "'pend','onice','inside','ice_landing','gw'"))
    stock=(eng/'form.py').read_text()
    watch=observer(stock)
    (eng/'plain.py').write_text(stock)
    (eng/'watched.py').write_text(watch)
    (eng/'form.py').write_text(apply_contact(transport(watch)))
    subprocess.run([sys.executable,'-B','setup.py'],cwd=build,check=True)
    print('Built',build)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name')
    stage(p.parse_args().name)
