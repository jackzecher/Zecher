"""Instantaneous components of the exact wet polygons on three meshes."""
from pathlib import Path
import argparse
import csv
import gzip
import os
import numpy as np
from model import REAL,C,F,S,layout
from patches import DEFAULT,HERE,SEEDS,SELECTED,mesh
from field import inputs
from connectivity import lower_sill
from figures import BG,INK,MUTED,NAMES,FEED,load,save,bands

NEAR='#154A7B'
AWAY='#369EAF'
EXIT='#92392E'


def marked(m,z,depth,volume,expected):
    # Determine components with a second algorithm. Join the roots of
    # communicating triangles once in the original order of their faces.
    root=np.arange(len(m.t))
    def find(i):
        while i!=root[i]:
            root[i]=root[root[i]]
            i=root[i]
        return i
    i,j,_,a,b,c,d=m.faces[~m.boundary].T
    low=z.min(1)
    lower=lower_sill(z[i,a],z[i,b],z[j,c],z[j,d])
    passable=(depth[i]>lower-low[i])&(depth[j]>lower-low[j])
    for l,r in zip(i[passable],j[passable]):
        root[find(l)]=find(r)
    k,_,_,a,b,_,_=m.faces[m.bc==3].T
    reach=k[depth[k]>np.minimum(z[k,a],z[k,b])-low[k]]
    source=set(find(i) for i in reach)
    wet=depth>0.
    wet_ids=[find(i) for i in np.flatnonzero(wet)]
    near=np.array([find(j) in source for j in range(len(root))])&wet
    fraction=volume[near].sum()/volume.sum()
    if (len(set(wet_ids))!=int(expected['groups']) or
        abs(fraction-float(expected['source']))>1.e-12):
        raise ValueError('different components')
    return near,wet&~near,fraction


def draw(ax,m,work,key,expected):
    from matplotlib.collections import LineCollection,PolyCollection
    outer=m.x[m.conn[m.boundary,2:],:2]
    xy=m.x[m.t,:2]
    ax.add_collection(PolyCollection(xy,facecolors='#E8E8E1',edgecolors='none',antialiased=False))
    ax.add_collection(LineCollection(outer,colors=MUTED,linewidths=.72))
    ax.set_aspect('equal')
    ax.set_xlim(-76,76)
    ax.set_ylim(-76,76)
    ax.axis('off')
    if not expected:
        return 'No gauged inlet'
    with np.load(work/(key+'.npz')) as f:
        q=f['state_3']
        depth=f['column_3'][:,C.Depth].astype(REAL)
        exports=f['face_3'][m.boundary,F.SendV]
    cover=q[:,S.B0:].astype(REAL).reshape(-1,2,3).sum(1)
    z=m.x[m.t,2].astype(REAL)+3.*cover/m.area[:,None]
    near,away,fraction=marked(m,z,depth,q[:,S.V],expected)
    field=np.asarray(depth[:,None]+(z.min(1)[:,None]-z),float)
    bands(ax,xy[near],field[near],[0.],[NEAR])
    bands(ax,xy[away],field[away],[0.],[AWAY])
    if exports.sum()>0.:
        good=exports>0.
        widths=9.*np.sqrt(exports[good]/exports.sum())
        ax.add_collection(LineCollection(outer[good],colors=EXIT,linewidths=widths))
    ax.add_collection(LineCollection(outer[m.aperture_mask],colors=FEED,linewidths=2.5))
    ax.scatter(*m.lead[0],s=21,edgecolors='white',lw=1.,color=FEED,zorder=5)
    ax.scatter(0,0,s=17,edgecolors='white',lw=.85,color=INK,zorder=5)
    groups=int(expected['groups'])
    pct=f'{fraction*100:.2f}%' if fraction>=.0001 or not fraction else '<0.01%'
    return f'{groups} groups   /   {pct} linked'


def plate(work,evidence,seed,records,data):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(10.,11.6),facecolor=BG)
    fig.text(.037,.952,'Does stored water connect to the inlet?',size=18,color=INK,weight='bold')
    fig.text(.038,.922,f'{seed}     /     S1 day 268     /     At 120 s on three meshes of the same terrain',
             size=10.8,color=MUTED)
    colors=[(NEAR,'Inlet connection'),(AWAY,'Other water'),(FEED,'Inlet'),(EXIT,'Water leaving at 30–120 s')]
    for pos,(color,title) in zip((.04,.27,.46,.605),colors):
        fig.patches.append(Rectangle((pos,.881),.019,.013,facecolor=color,
                                     edgecolor='none',transform=fig.transFigure))
        fig.text(pos+.025,.881,title,color=MUTED,size=9.5)
    xs=(.303,.574,.845)
    for x,title in zip(xs,('Original triangles','2 per edge','4 per edge')):
        fig.text(x,.843,title,size=10.5,color=INK,weight='bold',ha='center')
    for i,label in enumerate(SELECTED):
        y=.676-.196*i
        name={'peakCross':'Steepest bank','peakProduct':'Peak Q × slope'}
        fig.text(.036,y+.079,name.get(label,NAMES[label]),weight='bold',size=10.2,color=INK)
        item=data[seed,label,60]
        if item['registered']:
            rate=item['inlet']['daily_q'][1]
            fig.text(.037,y+.054,f'{rate:.3g} m³/s',size=9.4,color=MUTED)
        for x,d,tag in zip(xs,(1,2,4),('native','primary','refined')):
            key=f'{seed}-{label}-day268-d{d}-50-{tag}'
            case=load(work/(key+'.json'))
            valid=case['status']=='integrated'
            if valid!=(key in records):
                raise ValueError('missing observation')
            m=layout(mesh(work,seed,item,d,feed=valid))
            ax=fig.add_axes([x-.107,y-.004,.214,.164])
            caption=draw(ax,m,work,key,records.get(key))
            fig.text(x,y-.013,caption,ha='center',size=8.7,color=INK)
    fig.text(.039,.037,'Linked share of stored volume requires a wet path through every intervening edge.',
             size=9.5,color=INK)
    fig.text(.039,.016,'Window width 152 m     /     Dot at original donor     /     The thickness of the red rim reflects outflow share.',
             size=8.6,color=MUTED)
    save(fig,evidence/f'{seed}-pathways.jpg')
    plt.close(fig)


def run(work,evidence):
    os.environ['MPLCONFIGDIR']=str((work/'mpl').resolve())
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['font.family']='DejaVu Sans'
    with gzip.open(evidence/'connectivity.csv.gz','rt') as f:
        records={r['key']:r for r in csv.DictReader(f)
                 if float(r['at'])==120. and float(r['threshold'])==0.}
    data=inputs(work)
    for seed in SEEDS:
        plate(work,evidence,seed,records,data)
        print(seed,'components checked')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=p.parse_args()
    run(args.work,args.evidence)
