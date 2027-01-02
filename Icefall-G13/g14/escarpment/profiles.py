"""Fixed-percentile examples for the matched 360 m profile comparison."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from census import DEFAULT_OUT, SEEDS


def draw(src,dest):
    info = json.loads((src/"longitudinal.json").read_text())
    records = info["examples"]
    ink,sea,land = "#162e42","#0061ba","#815321"
    fig = plt.figure(figsize=(10,5.5),facecolor="#faf9f5")
    fig.text(.05,.925,"Where does the channel get steeper?",size=19,weight="bold",color=ink)
    fig.text(.05,.868,"90th percentile of downstream steepening in each matched sample     •     60 m grid     •     central phase",size=10,color=ink)
    ys = [np.array(r["y"])-r["y"][3] for r in records.values()]
    lower,upper = min(y.min() for y in ys)-10,max(y.max() for y in ys)+10
    for j,seed in enumerate(SEEDS):
        pad = .085+j*.485
        ax = fig.add_axes([pad,.21,.375,.46])
        ax.set_facecolor("#edf3f5")
        ax.tick_params(labelsize=8,color="#85949a")
        for s in ax.spines.values():
            s.set_edgecolor("#85949a")
        ax.set_aspect("equal",adjustable="box")
        ax.set_xlim(-187.,187.)
        ax.set_ylim(lower,upper)
        ax.set_xticks(np.arange(-180.,181.,60.))
        ax.set_xlabel("Distance along path (m)",fontsize=8,color=ink)
        ax.set_ylabel("Elevation relative to center (m)",fontsize=8,color=ink)
        ax.spines[["right","top"]].set_visible(False)
        ax.axvline(0.,color="#9ab0bb",lw=.7,ls="dashed")
        ax.axhline(0.,color="#9ab0bb",lw=.7,ls="dashed")
        for k,(key,label,color) in enumerate([("simulation",f"G13  {seed}",land),
                                               ("reference","Milford",sea)]):
            rec = records[f"{seed}-{key}"]
            x,z = np.array(rec["x"]),np.array(rec["y"])
            dz = z-z[3]
            if len(z)!=7 or x[3]!=0.:
                raise ValueError("unexpected profile knots")
            observed = np.rad2deg(np.arctan(-dz[-1]/180.)-np.arctan(dz[0]/180.))
            if abs(observed-rec["angle"])>1.e-7:
                raise ValueError("change of slope does not agree with profile")
            ax.plot(x,dz,lw=1.7,color=color,marker="o",ms=3)
            y = .778-.058*k
            fig.text(pad,y,label,weight="bold",color=color,size=10)
            fig.text(pad+.125,y,
                f"{observed:+.1f}°  •  {rec['area']:.2f} km²  •  cell {rec['row']}, {rec['col']}",
                color=color,size=9)
    fig.text(.05,.09,"Flow runs left to right. Each angle compares the two 180 m halves. Equal horizontal and vertical scales.",size=9,color=ink)
    fig.text(.05,.049,"Milford uses Copernicus WorldDEM-30. Cells are zero-based row, column. See METHODS.md for provenance.",size=8,color=ink)
    fig.savefig(dest,dpi=125,facecolor=fig.get_facecolor(),pil_kwargs={"optimize":True})
    plt.close(fig)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=DEFAULT_OUT)
    args = p.parse_args()
    draw(args.out,args.out/"profiles.png")
