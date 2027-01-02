"""Add the river rules to a copy of the private build."""
import sys,shutil,subprocess,os,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;src,dst=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
if dst.exists():raise SystemExit('exists')
shutil.copytree(src,dst);E=dst/'build/engine';f=E/'form.py';t=f.read_text()
def one(a,b):
    global t
    if t.count(a)!=1:raise SystemExit(('anchor',t.count(a),a[:90]))
    t=t.replace(a,b)
one("ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(ocean),v(mode),v(w),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(q['Kt']),v(qc),d(q['m']),d(dt),v(gl),","rv=river.before(s,M,rec,ln,ocean,mode,w,Q,qc,gl,Ks); ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(ocean),v(rv['mode']),v(w),v(rv['q']),v(Kr),v(rv['Ks']),d(q['Kt']),v(np.ascontiguousarray(rv['qc'])),d(q['m']),d(dt),v(rv['gl']),")
one("vol=np.zeros(N); fine=","vol=np.zeros(N); river.after(s,M,rec,ln,ocean,mode,w,rv,Kr,Ks,q['m'],dt,vol,od,b0,gs); fine=")
one("        lib.chutes(N,","        was=vol.copy(); river.chutes(lib,rv,N,")
one("v(q['Kd']*np.minimum(K,5.)*hold)","v(river.debris(M,q['Kd']*np.minimum(K,5.)*hold,ua,q['head'],q['dref'],q['dpw']))")
one("        f['pend']=vol/A+mor;","        vol=river.spread(M,ocean,mode,vol,was); f['pend']=vol/A+mor;")
one("lib.creep_mix(N,v(M.p)","river.hold(s,M,rec,ln,ocean,mode,w,rv,q['m'],q['Kt'],dt); lib.creep_mix(N,v(M.p)")
one("v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))\n","v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))\n        river.sweep(s,M,dt)\n")
one("lib.curvature13(N,v(M.p),v(M.nb),v(M.xy),v(f['bed']),v(conv))","lib.curvature13(N,v(M.p),v(M.nb),v(M.xy),v(f['bed']),v(conv)); river.curve(M,lib,f['bed'],conv)")
one("FINE=None\n","FINE=None\nimport river\n")
one("'lateral_mix','slips_mix'): getattr(lib,f).restype=d","'lateral_mix','slips_mix','level_bed','retreat','chutes_more','clear_beds'): getattr(lib,f).restype=d")
f.write_text(t);compile(t,'form.py','exec');shutil.copy(HERE/'river.py',E/'river.py');
L=(E/'land.cpp').read_text();i=L.index('X D chutes(');j=L.index('\n}\n',i)+3;c=L[i:j];assert c.count('15*c')==1 and c.count('D head,D ref,D pw)')==1
more='// the debris-flow rule above, made from its own text; only the loose part changes\n'+c.replace('X D chutes(','X D chutes_more(').replace('D head,D ref,D pw)','D head,D ref,D pw,const D*more,const uint8_t*front)').replace('15*c','15*more[i]*c').replace('D s0=(h0-hb)/len[i];if(s0<.2)continue;','D s0=(h0-hb)/len[i];if(s0<.2||(front&&front[i]))continue;')
assert 'front&&front[i]' in more
(E/'river.inc').write_text((HERE/'river.inc').read_text()+(HERE/'river2.inc').read_text());(E/'more.inc').write_text(more)
# banks are looked for beyond the wider bed
i=(E/'fine.inc').read_text();a="if(hypot(ox,oy)>=18.46)break;";assert i.count(a)==1;i=i.replace(a,"if(hypot(ox,oy)>=(WIDE?max(18.46,river::half(q[i])+1.5*18.4615/m[i]):18.46))break;");
# a river feels its bend over 20 m, or over the width of its bed where that is more; between points 5 m apart the turn from point to point is mostly the scatter of the points
o="D la=hypot(ax,ay),lb=hypot(bx,by);D cx=ax/la-bx/lb,cy=ay/la-by/lb;";k_=i.index('X D lateral_mix(');assert i[k_:].count(o)==1
i=i[:k_]+i[k_:].replace(o,"""D turn=1;
    if(BENDS&&m[i]>1){D ell=max(18.4615,WIDE?2*river::half(q[i]):0.),su=0,sd=0;I u=i,e_=i;while(su<ell&&don[u]>=0){I c=don[u];su+=hypot(xy[2*u]-xy[2*c],xy[2*u+1]-xy[2*c+1]);u=c;}while(sd<ell&&rec[e_]!=e_&&!ocean[e_]){I c=rec[e_];sd+=hypot(xy[2*e_]-xy[2*c],xy[2*e_+1]-xy[2*c+1]);e_=c;}
      if(su>=ell&&sd>=ell&&u!=e_){ax=xy[2*i]-xy[2*u];ay=xy[2*i+1]-xy[2*u+1];bx=xy[2*e_]-xy[2*i];by=xy[2*e_+1]-xy[2*i+1];turn=18.4615/ell;}}
    D la=max(1e-9,hypot(ax,ay)),lb=max(1e-9,hypot(bx,by));D cx=(ax/la-bx/lb)*turn,cy=(ay/la-by/lb)*turn;""")
(E/'fine.inc').write_text(i)
l=(E/'land.cpp').read_text();assert l.count('#include "fine.inc"')==1;(E/'land.cpp').write_text(l.replace('#include "fine.inc"','#include "river.inc"\nstatic const D*WIDE=nullptr;static int BENDS=0;X void wide_land(const I*,const D*w){WIDE=w;}X void long_bends(int on){BENDS=on;}\n#include "fine.inc"\n#include "more.inc"'))
# the solver: floods leave a wide bed at its edge, and a bed point never floods on its own
h=(E/'watershed.hpp').read_text()
def two(a,b):
    global h
    assert h.count(a)==1,a[:60];h=h.replace(a,b)
two("struct Spillage{\n","static const I*BELT=nullptr;static const D*WIDTH=nullptr;\nstruct Spillage{\n")
two("if(mark[j]==uid||ocean[j]||mode[j]||q[j]>.49*q[i])continue;","if(mark[j]==uid||ocean[j]||mode[j])continue;bool inbed=BELT&&BELT[j]>=0;if(!inbed&&q[j]>.49*q[i])continue;")
two("if(depth<=.015||bed[j]<bed[i]-.25*h)continue;","if(depth<=.015||(!inbed&&bed[j]<bed[i]-.25*h))continue;")
two("     D room=A[j]*depth","     if(inbed){fan.push_back({j,dist,0.,0.});continue;}\n     D room=A[j]*depth")
two("D width=3.8*sqrt(mean+quick*3.);","D width=3.8*sqrt(mean+quick*3.);if(WIDTH)width=max(width,WIDTH[i]);")
two("  if(mean<.008||","  if(BELT&&BELT[i]>=0)return flux;\n  if(mean<.008||")
(E/'watershed.hpp').write_text(h)
c=dst/'c7/modified.cpp';m=c.read_text();assert m.count('#include "watershed.hpp"')==1;m=m.replace('#include "watershed.hpp"','#include "watershed.hpp"\nX void wide_solver(const I*b,const D*w){BELT=b;WIDTH=w;}');c.write_text(m)
subprocess.run([sys.executable,'-B','setup.py'],cwd=dst/'build',check=True,stdout=subprocess.DEVNULL)
subprocess.run(['g++','-O3','-std=c++17','-fno-math-errno','-fopenmp','-shared','-fPIC','-march=native','-I',str(E),str(c),'-o',str(dst/'c7/column0.so')],check=True)
F=src.parent/'fast';c=(F/'creep2.hpp').read_text();a='    for(I a=0;a<n;a++){z[a]+=dh[a];s[a]=max(0.,s[a]+dh[a]);}\n';assert c.count(a)==1
c=c.replace(a,a+'''    if(REF){ // the slope a stream works with grows only where its bed has risen more than the bed below it
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++){I i=act[a];take[a]=0;if(RATE[i]<=0&&GAIN[i]<=0)continue;D up=z[a]-REF[i];if(up<=0||s[a]<=0)continue;I r=id[RECV[i]];D ur=r>=0?max(0.,z[r]-REF[RECV[i]]):0.;D x=(h*RATE[i]+h*GAIN[i]*(up-ur))/(1+h*GAIN[i]);take[a]=max(0.,min(x,min(up,s[a])));}
    #pragma omp for schedule(static)
    for(I a=0;a<n;a++)if(take[a]>0){z[a]-=take[a];s[a]-=take[a];CARRIED[act[a]]+=take[a]*ar[a];}}
''')
b='  #pragma omp parallel num_threads(threads)\n';assert c.count(b)==1;c=c.replace(b,'  vector<D> take(n,0.);\n'+b)
c='static const D*REF=nullptr,*RATE=nullptr,*GAIN=nullptr;static const I*RECV=nullptr;static D*CARRIED=nullptr;\nX void creep_streams(const D*r,const D*e,const D*g,D*c,const I*rec){REF=r;RATE=e;GAIN=g;CARRIED=c;RECV=rec;}\n'+c
T=dst/'fast';T.mkdir()
for n in('grid2.hpp','spread_m2.hpp'):shutil.copy(F/n,T/n)
(T/'creep2.hpp').write_text(c);(T/'fast2.cpp').write_text((F/'fast2.cpp').read_text())
subprocess.run(['g++','-O3','-std=c++17','-fno-math-errno','-fopenmp','-shared','-fPIC','-march=native','-I',str(T),str(T/'fast2.cpp'),'-o',str(dst/'fast.so')],check=True)
print('built',dst)
