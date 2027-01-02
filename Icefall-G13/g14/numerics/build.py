"""Build an isolated G13 copy with optional experimental operators.

Original G13 code and archived evidence are read-only throughout.
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'runs/g14-num'
BRANCH = LAB / 'probe'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one anchor in the G13 source, got {text.count(old)} for {old[:60]!r}')
    return text.replace(old, new)


def fragment(src, start, stop):
    return src[src.index(start):src.index(stop, src.index(start))]


def augment(src):
    # Keep the original entry points intact for baseline tests.
    ice = fragment(src, 'X int glacier(', '// ---- raster helpers')
    ice = once(ice, 'X int glacier(', 'X int ice_velocity(')
    ice = once(ice, 'D*book,int maxit){', 'D*book,int maxit,D*ux,D*uy){')
    ice = once(ice, 'D l=q+1e-12,ax=', '''// Glen n=3 surface speed for the deforming share is 5/4 the depth mean.
    // Use the signed ice flux. No basal curvature erosion multiplier on surface advection.
    D factor=(sh+1.25*(1.-sh))/H[k];
    ux[k]=qx_*factor; uy[k]=qy_*factor;
    D l=q+1e-12,ax=''')
    rock = fragment(src, 'X int slides(', '// ---- marine:')
    rock = once(rock, 'X int slides(', 'X int rock_clock(')
    rock = once(rock, 'D hdeep){', 'D hdeep,D t0){')
    rock = once(rock, 'std::mt19937_64 rng(seed); std::uniform_real_distribution<D> U(0,1); ', '')
    rock = once(rock, 'std::shuffle(cand.begin(),cand.end(),rng);',
                'vector<D> timing(N,geom::never);')
    rock = once(rock, fragment(rock, '  auto rnd=', '  auto fails='), '')
    rock = once(rock, 'if(rnd(i)>=1-exp(-dt/trec*hz))return false;', '''
    const D time=geom::first(seed,i,t0,t0+dt,1./trec,hz/trec);
    if(!std::isfinite(time) || (std::isfinite(timing[i]) && time!=timing[i])) return false;
    timing[i]=time;''')
    rock = once(rock, '  for(size_t c=0;c<cand.size();c++){if(!yes[c])continue;I i=cand[c];',
                '''  vector<I> events;
  for(size_t c=0;c<cand.size();c++)if(yes[c])events.push_back(cand[c]);
  std::sort(events.begin(),events.end(),[&](I i,I j){
      return timing[i]<timing[j]||(timing[i]==timing[j]&&i<j);
  });
  for(I i:events){''')
    # Do not allow a new release in a previously screened interval when an earlier
    # event has changed the hazard. Re-evaluate only up to its first sampled time.
    # The retained G13 coarse-step screen can still miss fresh instabilities.
    soil = src[src.index('X D slips('):]
    soil = once(soil,'X D slips(', 'X D soil_clock(')
    soil = once(soil,'D*pend,D*slid){','D*pend,D*slid,D t0){')
    soil = once(soil,'std::mt19937_64 g(seed);std::uniform_real_distribution<D> U(0,1);','')
    soil = once(soil,'D u=U(g);','')
    soil = once(soil,'if(u>1-exp(-k*dt))continue;', '''
    // .06 yr^-1 is the existing upper bound (.02 * 3 * 1).
    if(!std::isfinite(geom::first(seed,i,t0,t0+dt,.06,k)))continue;''')
    return src+'\n#include "physics.hpp"\n#include "equilibrate.cpp"\n'+ice+'\n'+rock+'\n'+soil


def transform(src, switches):
    # Exact anchors guard all edits. An unmatched G13 source aborts the experiment.
    if 'duration' in switches:
        src = once(src, 'float(np.clip(dt,200,400)) if s.pitch<45 else 250.',
                   'float(dt) if s.pitch<45 else min(250.,float(dt))')
    if 'cadence' in switches:
        src = once(src, 'both=dt>250 or s.step%2==1; dts=dt if dt>250 else 2*dt',
                   'both=True; dts=dt')
    if 'repose' in switches:
        src = once(src, 'if both: mv=lib.repose', 'if True: mv=lib.repose')
    if 'clock' in switches:
        src = once(src, "'lateral','slips'", "'lateral','slips','soil_clock'")
        src = once(src, 'lib.slides(', 'lib.rock_clock(')
        src = once(src, 'lib.slips(', 'lib.soil_clock(')
        src = once(src, 's.seed*1000003+s.step', 's.seed*1000003')
        src = once(src, 's.seed*104729+s.step', 's.seed*104729')
        src = once(src, "d(q['hdeep']));", "d(q['hdeep']),d(t0));")
        src = once(src, "v(f.setdefault('slip',np.zeros(N))))", "v(f.setdefault('slip',np.zeros(N))),d(t0))")
    if 'shield' in switches:
        src = 'import material\n'+src
        # route uses bed+H as a solid surface. A hydraulic head equal to
        # that surface is not a pond at the bed. An exposed shallow pond
        # is allowed to diffuse only across uncovered faces.
        src = once(src, "lake=(mode==2)|(ocean==0)&(w-f['bed']>.08);",
                   "grounded,lake=material.shore_masks(ocean,mode,H,w,f['bed']);")
        src = once(src, '            metrics=np.zeros(8)', """            metrics=np.zeros(8)
            width=M.fw
            if grounded.any():
                mob[grounded]=0.
                width=material.shore_width(grounded,src,M.nb,width)""")
        src = once(src, 'v(M.fw),v(A),v(mob),v(shoreface', 'v(width),v(A),v(mob),v(shoreface')
    if 'fresh' in switches:
        src = once(src, "grounded,lake=material.shore_masks(ocean,mode,H,w,f['bed']);",
                   """grounded=(ocean==0)&(H>0)
        lake,head=material.pond_head(lib,v,d,M,f['bed'],H,sea);""")
        src = once(src, "np.where(lake,6.*np.clip((w-f['bed'])", "np.where(lake,6.*np.clip((head-f['bed'])")
    if 'debris' in switches:
        if 'shield' not in switches:
            src = 'import material\n'+src
        src = once(src, 'lib.glacier(', 's.ice_vx=np.zeros_like(us); s.ice_vy=np.zeros_like(us)\n        lib.ice_velocity(')
        src = once(src, 'v(us),v(bk),400)', 'v(us),v(bk),400,v(s.ice_vx),v(s.ice_vy))')
        src = once(src, fragment(src,'        # Most of what ice cuts','        load=np.zeros(N)'),
                   '''        # The same G13 coarse fraction is diverted from meltwater.
        # Slide debris is a stored solid on the ice until gravity or advection releases it.
        on=f.setdefault('onice',np.zeros(N))
        on0=(on*A).sum()
        gs=gs-np.where(iced,q['fm']*gl*A/dt,0.)
''')
        src = once(src, fragment(src, '        mor=np.zeros(N)', '        vol=np.zeros(N)'),
                   '''        # Repose on current support after meltout and basal wear.
        material.move(s,lib,v,d,H,iced,'pre')
        if iced.any():
            f['onice']+=q['fm']*gl
            material.move(s,lib,v,d,H,iced,'advection',dt)
''')
        src = once(src, "f['pend']=vol/A+mor", "f['pend']=vol/A")
        src = once(src, "f['onice']+=np.where(iced,oni/A,0.); f['pend']+=np.where(iced,0.,oni/A); dp+=oni.sum()",
                   """f['onice']+=oni/A; dp+=oni.sum()
        material.move(s,lib,v,d,H,iced,'slides')""")
    return src


def build():
    engine = BRANCH / 'engine'
    engine.mkdir(parents=True, exist_ok=True)
    for src in (ROOT/'engine').iterdir():
        if src.suffix in {'.py','.cpp','.hpp','.h'}:
            shutil.copyfile(src,engine/src.name)
    shutil.copyfile(ROOT/'setup.py', BRANCH/'setup.py')
    shutil.copyfile(ROOT/'validation/avalanche/equilibrate.cpp', engine/'equilibrate.cpp')
    for name in ('physics.hpp','material.py'):
        shutil.copyfile(HERE/name, engine/name)
    cpp = engine/'land.cpp'
    cpp.write_text(augment(cpp.read_text()))
    subprocess.run([sys.executable,'-B','setup.py'],cwd=BRANCH,check=True)
    print('Isolated probe built in', BRANCH)


if __name__=='__main__':
    build()
