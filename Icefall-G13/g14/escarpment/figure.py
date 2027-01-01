"""Reproducible failure anatomy from the registered secondary selection."""
import json
from pathlib import Path
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from census import G,DEFAULT_DATA,DEFAULT_OUT,SEEDS
from mechanics import after,collapse,splash
from probe import records,accepted
from study import MU


def selected(out):
    candidates = []
    for seed in SEEDS:
        rows = json.loads((out/f"traces-{seed}-original.json").read_text())
        candidates.extend((q["bare"],seed,q["node"]) for q in rows if
            q["geometry"]=="long" and min(q["q_in"],q["q_out"])>=.03
            and q["bare"] is not None and q["fs"]["smooth"]<1.
            and accepted(q) and not q["censored"])
    return max(candidates)


def draw(source,out,path):
    bare,seed,node = selected(out)
    q,x,z,h,w,ops = next(r for r in records(source,out,seed)
                         if r[0]["node"]==node and r[0]["geometry"]=="long")
    xx,zz,ledger = collapse(ops,x,z,h,w,.25,MU)
    xr,zr = after(x,z,w)
    U = q["speed"]
    hit,drop = splash(xx,zz,U)
    target,dry = splash(xr,zr,U)
    if abs(dry-bare)>1.e-7 or abs(ledger["increment"]-w.volume)>1.e-6:
        raise ArithmeticError("unexpected plotted geometry")
    fig=plt.figure(figsize=(10,5.85),dpi=150,facecolor="#faf9f5")
    ink,rock,colluvium,sea = "#162e42","#7a8994","#d3a566","#0061ba"
    fig.text(.05,.925,"How a slide can bury its own scarp",size=19,weight="bold",color=ink)
    fig.text(.05,.868,f"Conditional section   /   G13  {seed}     •     node {node}     •     incoming {q['q_in']:.3f} m³/s     •     horizontal launch {U:.2f} m/s",
             size=10,color=ink)
    left = fig.add_axes([.075,.165,.56,.635])
    right = fig.add_axes([.705,.165,.26,.635])
    for ax in [left,right]:
        ax.set_facecolor("#edf3f5")
        ax.tick_params(labelsize=8,color="#85949a")
        for s in ax.spines.values():
            s.set_edgecolor("#85949a")
        ax.fill_between(xx,-300.,zz,color=colluvium,lw=0)
        ax.fill_between(xr,-300.,zr,color=rock,lw=0)
        ax.plot(xr,zr,color=ink,lw=1.1)
        ax.plot(xx,zz,color="#764d22",lw=1.1)
        ax.plot(x,z+h,color="#693961",lw=1.2,ls=(0,(4,2)))
        ax.axhline(0.,lw=.5,color="#8ca0ad",zorder=1)
        ax.set_aspect("equal",adjustable="box")
        ax.set_xlabel("Horizontal distance (m)",fontsize=8,color=ink)
        ax.spines[["right","top"]].set_visible(False)
    left.set(xlim=(-7.,293.),ylim=(-196.,3.))
    left.set_ylabel("Height relative to release (m)",fontsize=8,color=ink)
    left.set_title("Released rock and final deposit",loc="left",size=11,color=ink,weight="bold")
    left.text(127,-21,"Original surface",size=9,color="#693961")
    left.annotate("",xy=(113,np.interp(113.,x,z+h)),xytext=(126,-20),
                  arrowprops=dict(arrowstyle="-",lw=.95,color="#693961"))
    left.text(56,-85,"Debris",size=9,color=ink,rotation=-34)
    left.text(43,-139,"Remaining rock",size=9,color="white")
    left.text(43,-154,f"{w.volume:,.0f} m³ released per metre of width",size=8,color="white")
    right.set(xlim=(-1.5,26.),ylim=(-49.,2.))
    right.set_title("First contact",loc="left",size=11,color=ink,weight="bold")
    for start,end,ls in [(0,hit,"-"),(hit,target,(0,(2,2)))]:
        d = np.linspace(start,end,160)
        right.plot(d,-.5*G*(d/U)**2,color=sea,ls=ls,lw=2)
    right.scatter([hit,target],[-drop,-dry],s=24,c=[sea,"white"],edgecolors=sea,zorder=3)
    right.annotate(f"{drop:.2f} m\nwith debris",xy=(hit,-drop),xytext=(12,-7),
                   size=9,color=sea,weight="bold",arrowprops=dict(arrowstyle="-",color=sea))
    right.annotate(f"{dry:.2f} m\nrock only",xy=(target,-dry),xytext=(12,-35),
                   size=8,color=ink,arrowprops=dict(arrowstyle="-",color=ink))
    fig.text(.05,.048,"Both panels have equal horizontal and vertical scales. The dashed blue line assumes all debris is absent.",size=9,color=ink)
    fig.text(.05,.018,"The candidate requires hypothetical weak joints. G13 has no generated scarp at this location.",size=9,color=ink)
    fig.savefig(path,dpi=120,facecolor=fig.get_facecolor(),pil_kwargs={"optimize":True})
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=DEFAULT_DATA)
    p.add_argument("--out",type=Path,default=DEFAULT_OUT)
    p.add_argument("--figure",type=Path)
    args=p.parse_args()
    draw(args.source,args.out,args.figure or args.out/"section.png")
