"""Plan view of the largest resolved bend near the highest-discharge outlet."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
HOME=Path(__file__).resolve().parent
def draw(seed,xy,A,B,joins,q,controls,eligible,released,new,outlet,table):
    # A location rule based on the unmodified routing, prior to either fit.
    u=xy[B]-xy[A]
    v=u[joins-1];w=u[joins]
    turn=np.rad2deg(np.arctan2(abs(v[:,0]*w[:,1]-v[:,1]*w[:,0]),(v*w).sum(1)))
    distances=np.linalg.norm(xy[A[joins]]-outlet,axis=1)
    possible=(distances<250)&(q[A[joins]]>=.5)
    if not possible.any():possible=distances<750
    ix=int(joins[np.argmax(np.where(possible,turn,-1))])
    target=xy[A[ix]]
    ids=np.flatnonzero(np.linalg.norm(xy[A]-target,axis=1)<155)
    raw=xy[np.stack([A,B],axis=1)]
    navy='#132f38';muted='#466370';paper='#f8f7f3';teal='#007e94';burnt='#b14323'
    fig=plt.figure(figsize=(13.3,7.0),dpi=135,facecolor=paper)
    def text(x,y,s,c=navy,size=11,bold=False,serif=False):
        fig.text(x,y,s,color=c,fontsize=size,va='center',weight='bold' if bold else 'normal',family='DejaVu Serif' if serif else 'DejaVu Sans')
    text(.035,.951,f'ICEFALL   /   {seed}       CHANNEL GEOMETRY STUDY',muted,10,True)
    text(.034,.884,'How much can a river bend between fixed points?',navy,21,serif=True)
    text(.035,.828,'Same 120 m square near the largest outlet. Black dots are fixed simulation nodes. Line widths are symbolic.',muted,10)
    def axes(x,title,lines,color):
        ax=fig.add_axes([x,.214,.283,.538],facecolor='#edf0eb')
        ax.add_collection(LineCollection(lines[ids]-target,colors=color,linewidths=2.4,capstyle='round'))
        p=xy[A[ids]]-target
        ax.scatter(*p.T,s=15,facecolors=navy,edgecolors=paper,lw=.65,zorder=5)
        ax.scatter([0],[0],s=108,facecolors='none',edgecolors=burnt,lw=1.5,zorder=6)
        ax.set(xlim=(-60,60),ylim=(-60,60),xticks=[],yticks=[])
        ax.spines[:].set_visible(False)
        ax.set_aspect('equal')
        ax.text(0,1.056,title,transform=ax.transAxes,ha='left',va='center',color=navy,fontsize=11,fontweight='bold')
        ax.plot([-55,-35],[-54,-54],color=navy,lw=2)
        ax.text(-45,-52,'20 m',fontsize=8,ha='center',color=navy)
    axes(.035,'01   Native receivers',raw,'#688177')
    axes(.358,'02   Released centerline',released,'#6b5fa5')
    axes(.681,'03   Constrained curve',new,teal)
    text(.035,.162,f'Largest native turn within 250 m of the outlet at ≥0.5 m³/s. Center at ({target[0]:.1f}, {target[1]:.1f}) m. The ring locates the same knot in each view.',muted,9)
    t=table['high_discharge']
    counts=[t[k]['native_above45'] for k in ['release','candidate_at_same_sample_count','candidate']]
    text(.035,.104,f'Island-wide knots above 45° at ≥0.5 m³/s     Released {counts[0]}      Candidate at equal sampling {counts[1]}      Candidate at 8 segments per edge {counts[2]}',navy,10,True)
    text(.035,.051,'This reconstruction tests centerlines only. More samples distribute a turn across several segments. They cannot remove the underlying zigzag.',muted,9)
    fig.savefig(HOME/f'{seed}-bends.png',facecolor=paper)
    plt.close(fig)
    return dict(node=int(A[ix]),position=target.tolist(),q=float(q[A[ix]]),radius_m=250,eligible=bool(eligible[ix]))
