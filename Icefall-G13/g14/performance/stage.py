"""Construct an isolated build from a frozen G13 source tree.

No candidate file is installed in the reference engine. Each replacement
requires exactly one source anchor. Refuse to overwrite a previous build.
"""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
DEFAULT=("shore","grid","edges","slides","drift")
# Solver is a negative control only. See VERIFICATION.md, full-history contradiction.
MODES=DEFAULT+("solver",)


def one(src, before, after):
    if src.count(before)!=1:
        raise RuntimeError("Unrecognized source anchor: "+before[:65])
    return src.replace(before, after, 1)


def splice(src,before,until,new):
    i=src.index(before)
    j=src.index(until,i)
    return one(src,src[i:j],new)


def generate(dest, enabled):
    if dest.exists():
        raise FileExistsError(dest)
    dest.mkdir(parents=True)
    engine=dest/"engine"
    shutil.copytree(BASE/"engine",engine,ignore=shutil.ignore_patterns(
        "*.so","__pycache__","*.pyc","*.nbc","*.nbi","tests.json"))
    for name in ("setup.py","run.py"):
        shutil.copyfile(BASE/name,dest/name)
    land=(engine/"land.cpp").read_text()
    form=(engine/"form.py").read_text()
    if "solver" in enabled:
        path=engine/"spread_pc.hpp"
        anchor="    vector<D> y(n),r(n),z(n),w(n),t(n);"
        pc=one(path.read_text(),anchor,(HERE/"compact.inc").read_text()+anchor)
        pc=one(pc,"    return k_;", """    // Retain the original zero-delta update of isolated rows, even for
    // signed zero or negative sediment, only after a successful solve.
    for(I i:isolated){bed[i]+=0./A[i];sed[i]=max(0.,sed[i]+0./A[i]);}
    return k_;""")
        path.write_text(pc)
    if "slides" in enabled:
        # Screening consumes one draw hashed by seed and spatial index.
        # Evaluate that pass in spatial order, shuffle only for serial releases.
        land=one(land,"  std::shuffle(cand.begin(),cand.end(),rng);","")
        land=one(land,"vector<uint8_t> yes(cand.size(),0);",
                 "vector<uint8_t> yes(N,0);")
        land=one(land,"yes[c]=fails(cand[c],be,phi,sc);}",
                 "yes[cand[c]]=fails(cand[c],be,phi,sc);}\n  std::shuffle(cand.begin(),cand.end(),rng);")
        land=one(land,"if(!yes[c])","if(!yes[cand[c]])")
    if "shore" in enabled:
        # Existing G13 candidate's pow rounded differently. Only compute
        # the exact saturated distance here. Finish the law in NumPy.
        sf=(BASE/"validation/speed/shoreface.hpp").read_text()
        sf=one(sf,"const uint8_t *zone,double *pot)", "const uint8_t *zone,double *pot,uint8_t *neg)")
        sf=one(sf,"pot[i]=a[i]<0.?.11*std::pow(d,2./3.):-0.05*d;",
               "pot[i]=d; neg[i]=a[i]<0.;")
        (engine/"shore_distance.hpp").write_text(sf)
        land+='\n#include "shore_distance.hpp"\n'
        form=splice(form,"    from scipy.spatial import cKDTree\n    N=M.N; q=","class Island:", """    zone=np.ascontiguousarray(zone,dtype=np.uint8)
    bed=np.ascontiguousarray(bed,dtype=np.float64)
    pot=np.zeros(M.N); neg=np.zeros(M.N,'u1')
    assert len(zone)==M.N and len(bed)==M.N
    n=lib.shoreface_fast(M.N,v(M.p),v(M.nb),v(M.xy),v(bed),d(sea),v(zone),v(pot),v(neg))
    if n:
        k=np.flatnonzero(zone)
        x=pot[k]
        pot[k]=np.where(neg[k]!=0,.11*np.minimum(x,1500.)**(2/3),-.05*np.minimum(x,60.))
    return pot
""")
    if "grid" in enabled or "edges" in enabled:
        land+="\n"+(HERE/"sampling.inc").read_text()
    if "grid" in enabled:
        form=splice(form,"        t,a,b=s.maps[m]; f=s.tri[t]", "    def node(s,G):", """        t,a,b=s.maps[m]
        q=np.ascontiguousarray(q,'f8')
        assert q.ndim==1 and len(q)==s.N
        assert s.tri.flags.c_contiguous and s.tri.dtype==np.int32
        out=np.empty((m,m))
        lib.g14_grid(m*m,len(s.tri),v(s.tri),v(t),v(a),v(b),v(q),v(out))
        return out
""")
    if "edges" in enabled:
        form=one(form,"np.maximum.at(loc_,src0,np.abs(f['bed'][src0]-f['bed'][M.nb])/M.L)",
                 "lib.g14_maxgrade(N,v(M.p),v(M.nb),v(M.L),v(f['bed']),v(loc_))")
        form=one(form,"nbo[src[ocean[M.nb]==1]]=True",
                 "lib.g14_adjacent(N,v(M.p),v(M.nb),v(ocean),v(nbo))")
        if "shore" in enabled:
            form=splice(form,"        src0=getattr(M,", "        conv=np.empty(N)", "")
            form=splice(form,"src=getattr(M,", "lib.g14_adjacent(N,", "src=None; ")
    if "drift" in enabled:
        land=splice(land,"  auto build=[&](){for(I i:S)", "  // swash carries",
                    (HERE/"drift.inc").read_text())
        land=splice(land,"  auto put=[&](I j,D v){for(int t=0;t<3;", "    for(int t=0;t<5&&v>0;t++)",
                    (HERE/"swash.inc").read_text())
        land=splice(land,"    for(I a=0;a<(I)S.size();a++){if(nx[a]<0||Q[a]<=0)", "      I src=i;", """    for(const Transport& cell:active){
      I i=cell.node;
      if(!wet[i])continue;
      D have=max(0.,min(sed[i],bed[i]-(sea-act)))*A[i];
      D want=cell.want;
""")
        land=splice(land,"      I h=1+(I)(rnd()%H),b=a;", "  book[0]=moved;",
                    "      put(cell.dest[rnd()%H],v);moved+=v;}}\n")
    (engine/"land.cpp").write_text(land)
    (engine/"form.py").write_text(form)
    subprocess.run([sys.executable,"-B","setup.py"],cwd=dest,check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--modes",nargs="+",default=list(DEFAULT),choices=MODES,
                       help="Use explicit modes. The solver experiment breaks parity and is excluded by default.")
    group.add_argument("--stock",action="store_true")
    a=p.parse_args()
    generate(a.dest,[] if a.stock else a.modes)
