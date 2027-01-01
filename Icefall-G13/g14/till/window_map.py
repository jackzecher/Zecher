"""Display the archived nonmarine discrepancy and its replacement, in metres."""
import argparse
import os
import json
from stage_till import LAB

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import AsinhNorm,LinearSegmentedColormap
import numpy as np
from scipy.spatial import cKDTree

SEEDS=(321492,281115)
EXTENT=1200.
BLUE='#12548a'
INK='#182938'
SUB='#4c6374'
RUST='#a62f1a'
ICE='#14735f'
OCEAN='#9aadb9'
PAPER='#fbfaf7'


def read(name,seed,variant,target):
    stem=f'{seed}-5-500-{variant}-f50-d1-native-primary'
    raw=json.loads((name/(stem+'.json')).read_text())
    assert raw['archive_unchanged'] and raw['levels'][0]['pitch']==30.
    assert raw['history'][0]['levels']==[1,2]
    worst=raw['history'][0]['worst_nonmarine_bed_change']['node']
    if target=='current' and raw['focus']==worst:
        target='archive'
    p=name/(stem+'-'+target+'.npz')
    with np.load(p) as f:
        center=f['centre']
        xy=f['xy']-center
        idx=int(f['peak'])
        i,=np.flatnonzero(f['nodes']==idx)
        assert np.all(xy[i]==0.)
        assert idx==(raw['focus'] if target=='archive' else worst)
        diff=f['b_bed']-f['a_bed']
        land=~(f['a_ocean']|f['b_ocean'])
        assert land[i]
        h=f['a_H']
        coverage=(h>5.)&(~f['a_ocean'])
        a=f['area']
        visible=(abs(xy)<=EXTENT).all(axis=1)
        over10=float(a[visible&land&(abs(diff)>10.)].sum()/10000.)
        return dict(xy=xy,id=idx,centre=center,difference=diff,land=land,coverage=coverage,
                   target=target,peak=float(diff[i]),over10=over10)


def draw(path):
    col=LinearSegmentedColormap.from_list('errors',
        ['#102747','#13548c','#689ec8','#d8e6ed','#faf9f4','#f8e0cd','#dc8263','#b43823','#652010'],N=1024)
    col.set_bad(OCEAN)
    fields=[]
    for seed in SEEDS:
        fields.append([read(path,seed,'stock','archive'),read(path,seed,'moving','archive'),
                       read(path,seed,'moving','current')])
    maximum=max(np.max(abs(x['difference'][x['land']])) for row in fields for x in row)
    lim=50.*np.ceil(maximum/50.)
    norm=AsinhNorm(linear_width=.1,vmin=-lim,vmax=lim)
    fig=plt.figure(figsize=(13.25,11.9),facecolor=PAPER)
    fig.text(.052,.966,'ICE-CARRIED DEBRIS     /     30 M CHECKPOINTS',size=10,color=ICE,weight='bold')
    fig.text(.052,.917,'Where does the bed change when the step is halved?',size=22,color=INK,weight='bold')
    fig.text(.052,.884,'Two 250-year advances minus one 500-year advance. The right column zooms in fourfold.',color=SUB,size=13)
    titles=['G13 at its worst point','New transport, same location','New transport at its worst point']
    grid=fig.add_gridspec(2,3,left=.052,right=.948,bottom=.168,top=.829,wspace=.074,hspace=.228)
    locations=np.linspace(-EXTENT,EXTENT,480,endpoint=False)+EXTENT/480.
    xx,yy=np.meshgrid(locations,locations)
    pts=np.c_[xx.ravel(),yy.ravel()]
    metrics={}
    for j,row in enumerate(fields):
        seed=SEEDS[j]
        assert row[0]['id']==row[1]['id'] and np.array_equal(row[0]['centre'],row[1]['centre'])
        new_shift=np.linalg.norm(row[-1]['centre']-row[0]['centre'])
        metrics[seed]=dict(peak_shift_m=float(new_shift),panels=[])
        for k,r in enumerate(row):
            ax=fig.add_subplot(grid[j,k])
            scale=.25 if k==2 else 1.
            distance,idx=cKDTree(r['xy']).query(pts*scale,workers=1)
            idx=idx.reshape(xx.shape)
            ocean=~r['land'][idx]
            pixels=np.ma.array(r['difference'][idx],mask=ocean)
            im=ax.imshow(pixels,cmap=col,norm=norm,extent=(-EXTENT,EXTENT,-EXTENT,EXTENT),
                origin='lower',interpolation='nearest')
            if r['coverage'].any() and not r['coverage'].all():
                ax.tricontour(*(r['xy']/scale).T,r['coverage'].astype(float),levels=[.5],colors=[ICE],linewidths=.6)
            ax.set(xlim=(-EXTENT,EXTENT),ylim=(-EXTENT,EXTENT),xticks=[],yticks=[])
            for spine in ax.spines.values():
                spine.set_color('#c9d0d2')
            for color,lw in ((PAPER,2.5),(INK,.9)):
                ax.scatter([0],[0],s=158,facecolors='none',edgecolors=color,linewidths=lw)
                ax.plot([-1080.,-580.],[-1075.,-1075.],lw=lw+1.4,color=color,solid_capstyle='butt')
            ax.text(-830.,-1015.,'125 m' if k==2 else '500 m',ha='center',va='bottom',fontsize=8.5,color=INK,
                    bbox={'facecolor':PAPER,'edgecolor':'none','pad':1.3})
            bb=ax.get_position()
            if j==0:
                fig.text(bb.x0,bb.y1+.011,titles[k],size=11.6,color=INK,weight='bold')
            if k<2:
                label=f'Seed {seed}   /   node {r["id"]}'
            else:
                label=f'Peak moved {new_shift/1000.:.2f} km' if new_shift else 'Same peak, 4× zoom'
            fig.text(bb.x0,bb.y0-.019,label,size=10.4,color=SUB)
            fig.text(bb.x1,bb.y0-.019,f'{r["peak"]:+.2f} m',ha='right',size=11,
                     color=RUST if r['peak']>0. else BLUE,weight='bold')
            metrics[seed]['panels'].append(dict(node=r['id'],delta_m=r['peak'],
                hectares_over_10m_in_2p4km_box=r['over10'],max_nearest_m=distance.max()))
    cax=fig.add_axes([.052,.092,.896,.017])
    ticks=[-lim,-20,-2,-.2,0,.2,2,20,lim]
    cb=fig.colorbar(im,cax=cax,orientation='horizontal')
    cb.outline.set_visible(False)
    cb.set_ticks(ticks,labels=[f'{v:g}' for v in ticks])
    cb.ax.tick_params(labelsize=10,color=SUB,labelcolor=INK,length=2.5)
    cb.ax.minorticks_off()
    fig.text(.052,.119,'Lower in the split run',size=10.5,color=BLUE,weight='bold')
    fig.text(.50,.119,'Bed difference in metres  ·  asinh scale',ha='center',size=10.5,color=SUB)
    fig.text(.948,.119,'Higher in the split run',ha='right',size=10.5,color=RUST,weight='bold')
    fig.text(.052,.025,'○  Labelled node      Green outlines show ice over 5 m in the single step.      Grey masks ocean in either run.',
             size=10.8,color=SUB)
    fig.savefig(path/'windows.png',dpi=164,facecolor=PAPER)
    plt.close(fig)
    (path/'windows.json').write_text(json.dumps(metrics,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    path=LAB/args.build
    assert args.build.replace('-','').isalnum() and path.resolve()==path.absolute()
    draw(path)
