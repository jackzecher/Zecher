"""Add read-only hooks to a disposable build. Never alter the original solver."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'performance'))
from stage import generate, DEFAULT, one


def alter(text):
    # Drop only cumulative outputs which play no role in the next advance.
    # Map disjoint passive C output buffers onto scratch space in replay.py.
    for stem in ["f['icemax']=np.maximum", "f['river']+=", "f['marine']+="]:
        line, = [ln for ln in text.splitlines() if ln.lstrip().startswith(stem)]
        text = one(text, line, '')
    for chunk in ["f['peakice']=np.maximum(f['peakice'],H); ", "; f['glac']+=gl",
                  "; b0=f['bed'].copy()", "f0=f['bed'].copy(); "]:
        text = one(text, chunk, '')
    lines = text.splitlines()

    def after(prefix, *hooks):
        # Only release locals after their last use. Preserve the physical ledger.
        match = [j for j, ln in enumerate(lines) if ln.strip().startswith(prefix)]
        if len(match)!=1:
            raise RuntimeError((prefix,match))
        i = match[0]
        lines[i+1:i+1] = ['        '+x for x in hooks]

    def record(kind, indent=0):
        return ' '*indent + f"s.audit.take('{kind}',f['sed'])"

    after('q=s.par;M=s.mesh;f=s.f;N=M.N;A=M.area;', 's.last={}')
    after('up=s.geo.rate', 'del up', "s.audit.start(t1,f['sed'])")
    after('K,coh,cover=s.geo.rock', "del s.g['mass']")
    after("rt=f.setdefault('rot'", 'del g_')
    after('low=1/(1+np.exp(np.clip((f[', 'del low')
    after('D50=np.exp(', 'del gm,soil,sl,D50')
    after('pend=f.setdefault(', 'if iced.any(): del u,rk,so,ts')
    after('on=f.setdefault(', "del pend,on,ex_,moved", "s.audit.memory('river')")
    after('ps=lib.fluvial13(', record('river'), 'del gs,qc,quick,fast')
    after('if iced.any(): lib.dump(', record('meltout'), 'del till')
    after('vol=np.zeros(N); lt=lib.lateral(', record('lateral'), 'del Kr,Ks')
    after('lib.chutes(', record('chutes'), 'del hold')
    after('s.slipped=getattr(', record('slips'))
    after("f['pend']=vol/A+mor", 'del vol,mor')
    after('zc_=M.grid(', 'del conv,zc_,gx_')
    after('if s.pitch<45: loc_=', 'del loc_')
    after('Dc=q[', "s.audit.creep(t1,f,skip,prod,Dc,q['Sc'],dt,sub)")
    after('lib.creep(', record('creep'), "s.audit.match('creep',f)", 'del prod,Dc,skip')
    after("G=M.grid(480,f['bed']);", "del G,lap,kh,frost, s.g['rms']")
    after('lib.slides(', record('slides'), 'del oni,coh,tph,ua')
    after('both=dt>250', "if t1==0: s.audit.input('repose',f,root=q['root']*veg*(~iced))")
    after('if both: mv=lib.repose(', record('repose'), "s.audit.match('repose',f)", 'del veg', 's.audit.unpack(s)')
    after('fill=lambda q:gf(', '    del fill,i_,near,E,Tx,Ty,Tz,dep,wet,ld')
    after('cv=lib.coast13(', record('coast'))
    after('mb=np.zeros(8);lib.mouths13(', record('mouths'), 'del load,ex2')
    after('dk=np.zeros(8); lib.drift(', record('drift',4))
    after('s.gale=np.ascontiguousarray(', '        del g_,hz,inland')
    after('lib.dunes(', record('dunes',4), '    del dv,sw')
    after('metrics=np.zeros(8)', '    s.audit.pack(s)',
          "    if t1==0: s.audit.input('spread',f,mob=mob,zone=((depth<25)&(oc2==1)|nbo)&(f['bed']<sea+4))")
    after('iters=lib.spread_pc(', record('spread',4), "    s.audit.match('spread',f)")
    after("worn=np.maximum(", 'del worn,mob,nbo,depth,lake,rs0')
    after("s.t=t1;s.step+=1", record('end'))
    return '\n'.join(lines)+'\n'


def run(root):
    generate(root, DEFAULT)
    attach(root)


def attach(root):
    path = root/'engine'/'form.py'
    src = alter(path.read_text())
    ast.parse(src)
    path.write_text(src)
    fingerprint = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in (root/'engine').iterdir() if f.name in
                   ('form.py','world.py','land.cpp','conservative.py','land.so','project.so')}
    (root/'code.json').write_text(json.dumps(fingerprint,indent=1)+'\n')


if __name__=='__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('root',type=Path)
    run(**vars(a.parse_args()))
