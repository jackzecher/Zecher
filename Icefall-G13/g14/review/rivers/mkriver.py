"""Add the river rules to a copy of the private build. The compiled files of the engine stay as they are: the rules get their own (rivers.so, once beside the engine and once beside the river solver), and form.py takes them only when a letter is switched on. So with all letters out a run is the engine's own, to the last bit."""
import sys,shutil,subprocess,os,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;src,dst=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
if dst.exists():raise SystemExit('exists')
shutil.copytree(src,dst);E=dst/'build/engine';f=E/'form.py';t=f.read_text()
def one(a,b):
    global t
    if t.count(a)!=1:raise SystemExit(('anchor',t.count(a),a[:90]))
    t=t.replace(a,b)
one("ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(ocean),v(mode),v(w),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(q['Kt']),v(qc),d(q['m']),d(dt),v(gl),","rv=river.before(s,M,rec,ln,ocean,mode,w,Q,qc,gl,Ks,od); ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(ocean),v(rv['mode']),v(w),v(rv['q']),v(Kr),v(rv['Ks']),d(q['Kt']),v(np.ascontiguousarray(rv['qc'])),d(q['m']),d(dt),v(rv['gl']),")
x="ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),";assert t.count(x)==1;t=t.replace(x,"ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(rv['A']),")
x="d(1200.),v(f['bed']),v(f['sed']),v(load),v(bk),";assert t.count(x)==1;t=t.replace(x,"d(1200.),v(rv['bed']),v(rv['sed']),v(load),v(bk),")
x="v(fbk)); fb=bk.copy()";assert t.count(x)==1;t=t.replace(x,"v(fbk)); river.back(s,M,rv); fb=bk.copy()")
one("vol=np.zeros(N); fine=","vol=np.zeros(N); river.after(s,M,rec,ln,ocean,mode,w,rv,Kr,Ks,q['m'],dt,vol,od,b0,gs); fine=")
one("        lib.chutes(N,","        was=vol.copy(); river.chutes(lib,rv,N,")
one("v(q['Kd']*np.minimum(K,5.)*hold)","v(river.debris(M,q['Kd']*np.minimum(K,5.)*hold,ua,q['head'],q['dref'],q['dpw']))")
one("        f['pend']=vol/A+mor;","        vol=river.spread(M,ocean,mode,vol,was); f['pend']=vol/A+mor;")
one("lib.creep_mix(N,v(M.p)","river.hold(s,M,rec,ln,ocean,mode,w,rv,q['m'],q['Kt'],dt); lib.creep_mix(N,v(M.p)")
one("v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))\n","v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))\n        river.sweep(s,M,dt)\n")
one("lib.curvature13(N,v(M.p),v(M.nb),v(M.xy),v(f['bed']),v(conv))","lib.curvature13(N,v(M.p),v(M.nb),v(M.xy),v(f['bed']),v(conv)); river.curve(M,lib,f['bed'],conv)")
one("FINE=None\n","FINE=None\nimport river\n")
one("mode[(w-f['bed']-H>.05)&(ocean==0)]=2; mode[iced]=1\n        gl=np.zeros(N)","mode[(w-f['bed']-H>.05)&(ocean==0)]=2; mode[iced]=1; river.pools(s,M,rec,ln,od,ocean,mode,w,Q)\n        gl=np.zeros(N)")
one("Dc=q['Dc']*(.12+.88*veg+.6*frost)*np.minimum(K,10.)**.6;","Dc=river.soil(M,q['Dc']*(.12+.88*veg+.6*frost)*np.minimum(K,10.)**.6,veg);")
one("FINE=None\nimport river\n","""FINE=None
import river
def with_rivers(solver):
    \"\"\"The river rules bring compiled files of their own. Called once, when a letter is switched on.\"\"\"
    global lib
    old=lib;lib=ct.CDLL(str(P/'rivers.so'))
    for k,f in list(vars(old).items()):
        if k!='fluvial13' and hasattr(f,'restype') and hasattr(lib,k):getattr(lib,k).restype=f.restype
    for f in ('level_bed','bend_bed','retreat','chutes_more','clear_beds','lay_debris'): getattr(lib,f).restype=d
    for f in ('slides_over','runout_old'): getattr(lib,f).restype=ct.c_long
    lib.fluvial13=getattr(solver,'fluvial13',None) or old.fluvial13          # a build on I7 calls its own solver itself
""")
one("        lib.slides(N,","        river.slides(lib,s,M,N,")
f.write_text(t);compile(t,'form.py','exec');shutil.copy(HERE/'river.py',E/'river.py');
L=(E/'land.cpp').read_text();i=L.index('X D chutes(');j=L.index('\n}\n',i)+3;c=L[i:j];assert c.count('15*c')==1 and c.count('D head,D ref,D pw)')==1
more='// the debris-flow rule above, made from its own text; only the loose part changes\n'+c.replace('X D chutes(','X D chutes_more(').replace('D head,D ref,D pw)','D head,D ref,D pw,const D*more,const uint8_t*front)').replace('15*c','15*more[i]*c').replace('D s0=(h0-hb)/len[i];if(s0<.2)continue;','D s0=(h0-hb)/len[i];if(s0<.2||(front&&front[i]))continue;')
assert 'front&&front[i]' in more
# landslides: what breaks loose is worked out on the finer points, and where it runs to on the 20 m points the rule was made for. Made from the engine's own text
import re
i=L.index('X int slides(');j=L.index('return ev;\n}\n',i)+len('return ev;\n}\n');sl=L[i:j]
def three(a,b,n=1):
    global sl
    assert sl.count(a)==n,(sl.count(a),a[:80]);sl=sl.replace(a,b)
a=sl.index('typedef std::pair<D,I> P;std::priority_queue<P> pq;');b=sl.index('\n  }\n  book[0]=ev;');run=sl[a:b]
run=run.replace('bed[c]+=v/A[c];e[c]+=v/A[c];sed[c]+=v/A[c];','put(c,v);').replace('bed[c]+=f/A[c];e[c]+=f/A[c];sed[c]+=f/A[c];','NAT.over++;put(c,f);');assert run.count('put(')==3
x='flux[i]+=Vs;mark[i]=i;pq.push({bed[i],i});';assert run.count(x)==1;run=run.replace(x,'I i2=NAT.own[i];flux[i2]+=Vs;mark[i2]=i;pq.push({bed[i2],i2});')
for q,z in(('onice','NAT.on'),('flux','flux2'),('mark','mark2'),('bed','NAT.bed'),('ice','NAT.ice'),('up','NAT.up'),('nb','NAT.nb'),('p','NAT.p'),('L','NAT.L'),('A','NAT.A')):run=re.sub(r'(?<![\w.])'+q+r'\[',z+'[',run)
assert not re.search(r'(?<![\w.])(e|sed|bed|A|L|p|nb)\[',run),run
sl=sl[:a]+run+sl[b:]
three('X int slides(','X int slides_far(');three('Vs+=d*A[j];','Vs+=d*A[j];NAT.bed[NAT.own[j]]-=d*A[j]/NAT.A[NAT.own[j]];')
three('vector<D> flux(N,0); ','vector<D> flux2(NAT.n,0);vector<I> mark2(NAT.n,-1);auto put=[&](I c,D v){D t=v/NAT.A[c];NAT.bed[c]+=t;NAT.dep[c]+=v;for(I k=NAT.mp[c];k<NAT.mp[c+1];k++)e[NAT.mb[k]]+=t;}; ')
head='''struct Native{I n;const I*p,*nb;const D*L,*A,*ice,*up;D*bed,*dep,*on;const I*own,*mp,*mb;long over;};static Native NAT;
X void slides_native(I n,const I*p,const I*nb,const D*L,const D*A,const D*ice,const D*up,D*bed,D*dep,D*on,const I*own,const I*mp,const I*mb){NAT={n,p,nb,L,A,ice,up,bed,dep,on,own,mp,mb,0};}
X long slides_over(){return NAT.over;}
'''
# for the check only: the run-out by itself, before and after
old=L[i:j];a=old.index('typedef std::pair<D,I> P;std::priority_queue<P> pq;');b=old.index('\n  }\n  book[0]=ev;');alone='''X long runout_old(I N,const I*p,const I*nb,const D*L,const D*A,const D*ice,const D*up,D Sdep,I i,D Vs,D*bed,D*sed,D*onice){vector<D> flux(N,0),e(bed,bed+N);vector<I> mark(N,-1);long over=0;
    '''+old[a:b].replace('if(++guard>200000){','if(++guard>200000){over++;')+'''
  return over;}
X void runout_far(I N,D Sdep,I i,D Vs){vector<D> flux2(NAT.n,0),e(N,0.);vector<I> mark2(NAT.n,-1);auto put=[&](I c,D v){NAT.bed[c]+=v/NAT.A[c];NAT.dep[c]+=v;};
    '''+run+'''}
'''
more+='// landslides\n'+head+sl+alone
(E/'river.inc').write_text((HERE/'river.inc').read_text()+(HERE/'river2.inc').read_text());(E/'more.inc').write_text(more)
# banks are looked for beyond the wider bed
i=(E/'fine.inc').read_text();a="if(hypot(ox,oy)>=18.46)break;";assert i.count(a)==1;i=i.replace(a,"if(hypot(ox,oy)>=(WIDE?max(18.46,river::half(q[i])+1.5*18.4615/m[i]):18.46))break;");
# a river feels its bend over 20 m, or over the width of its bed where that is more; between points 5 m apart the turn from point to point is mostly the scatter of the points
o="D la=hypot(ax,ay),lb=hypot(bx,by);D cx=ax/la-bx/lb,cy=ay/la-by/lb;";k_=i.index('X D lateral_mix(');assert i[k_:].count(o)==1
i=i[:k_]+i[k_:].replace(o,"""D turn=1;
    if(BENDS&&m[i]>1){D ell=max(18.4615,WIDE?2*river::half(q[i]):0.),su=0,sd=0;I u=i,e_=i;while(su<ell&&don[u]>=0){I c=don[u];su+=hypot(xy[2*u]-xy[2*c],xy[2*u+1]-xy[2*c+1]);u=c;}while(sd<ell&&rec[e_]!=e_&&!ocean[e_]){I c=rec[e_];sd+=hypot(xy[2*e_]-xy[2*c],xy[2*e_+1]-xy[2*c+1]);e_=c;}
      if(su>=ell&&sd>=ell&&u!=e_){ax=xy[2*i]-xy[2*u];ay=xy[2*i+1]-xy[2*u+1];bx=xy[2*e_]-xy[2*i];by=xy[2*e_+1]-xy[2*i+1];turn=18.4615/ell;}}
    D la=max(1e-9,hypot(ax,ay)),lb=max(1e-9,hypot(bx,by));D cx=(ax/la-bx/lb)*turn,cy=(ay/la-by/lb)*turn;""")
o='D tl=hypot(tx,ty)+1e-9;cx+=-ty/tl*rn*.35;';assert i[k_:].count(o)==1;i=i[:k_]+i[k_:].replace(o,'if(FEEL&&m[i]>1){const D*z=FEEL+6*i;rn=z[4];if(z[5]>0){cx=z[0];cy=z[1];tx=z[2];ty=z[3];}}'+o)
o='river::half(q[i])+1.5*18.4615/m[i]):18.46))break;';assert i.count(o)==1;i=i.replace(o,'FEEL&&FEEL[6*i+5]>0?FEEL[6*i+5]:river::half(q[i])+1.5*18.4615/m[i]):18.46))break;')
o='D bend=min(1.5,hypot(cx,cy)+.15);';assert i[k_:].count(o)==1;i=i[:k_]+i[k_:].replace(o,'D bend=min(1.5,hypot(cx,cy)+(FEEL&&m[i]>1&&FEEL[6*i+5]>0?0.:.15));')
(E/'fine_rivers.inc').write_text(i)
import shutil as sh_;sh_.copy(Path(__file__).with_name('fine_mesh.py'),E/'fine_mesh.py')          # several squares in one run
l=(E/'land.cpp').read_text();assert l.count('#include "fine.inc"')==1;(E/'rivers.cpp').write_text(l.replace('#include "fine.inc"','#include "river.inc"\nstatic const D*WIDE=nullptr;static int BENDS=0;static const D*FEEL=nullptr;X void feel_bends(const D*f){FEEL=f;}X void wide_land(const I*,const D*w){WIDE=w;}X void long_bends(int on){BENDS=on;}\n#include "fine_rivers.inc"\n#include "more.inc"'))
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
(E/'watershed_rivers.hpp').write_text(h)
m=(dst/'c7/modified.cpp').read_text();assert m.count('#include "watershed.hpp"')==1;c=dst/'c7/rivers.cpp';c.write_text(m.replace('#include "watershed.hpp"','#include "watershed_rivers.hpp"\nX void wide_solver(const I*b,const D*w){BELT=b;WIDTH=w;}'))
FLAGS=['-O3','-std=c++17','-fno-math-errno','-fopenmp','-shared','-fPIC','-march=native']
subprocess.run(['g++',*FLAGS,'rivers.cpp','-o','rivers.so'],cwd=E,check=True)
subprocess.run(['g++',*FLAGS,'-I',str(E),str(c),'-o',str(dst/'c7/rivers.so')],check=True)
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
