"""The largest measured stock wedge, drawn from frozen samples and receipts."""
import argparse
import io
from pathlib import Path
from window_map import LAB,plt,PAPER,INK,SUB,ICE,BLUE,RUST,json,np,cKDTree
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.ticker import StrMethodFormatter
from scipy.interpolate import LinearNDInterpolator
from PIL import Image


def compress(src,dest):
    with Image.open(src) as im:
        im=im.convert('RGB')
        for size in (1480,1360,1260,1150):
            a=im.resize((size,round(size*im.height/im.width)),Image.Resampling.LANCZOS)
            for q in (92,89,86,83,80,77,74,70):
                fp=io.BytesIO()
                a.save(fp,format='JPEG',quality=q,optimize=True,progressive=True,subsampling=1)
                if len(fp.getvalue())<145000:
                    dest.write_bytes(fp.getvalue())
                    return
    raise ArithmeticError('Could not meet review budget without sacrificing readability')


def wedge(base):
    files=[base/f'basal-{seed}-stock-primary.json' for seed in (321492,281115)]
    rows=[json.loads(file.read_text()) for file in files]
    r=max((r for r in rows if r.get('at_toe',{}).get('direct_to_toe')),
          key=lambda q:q['event']['volume_m3'])
    assert r['complete']
    seed=r['seed']
    event=r['event']
    toe=r['at_toe']
    k=int(toe['node'])
    with np.load(base/f'ledger-{seed}-stock.npz') as f:
        xy=f['xy']-f['xy'][k]
        a=f['area']
        h=f['H']
    with np.load(base/f'wedge-{seed}-stock.npz') as f:
        z=f['before']
        d=f['cut']
    sources=np.flatnonzero(d>0.)
    assert len(sources)==event['cut_nodes']
    assert abs((d@a)-event['volume_m3'])<1.e-5
    assert (h[sources]>5.).all()
    cm=np.average(xy[sources],axis=0,weights=d[sources]*a[sources])
    central=xy[np.r_[sources,k]]
    centre=.5*(central.min(axis=0)+central.max(axis=0))
    span=100.*np.ceil((np.ptp(central,axis=0).max()+280.)/100.)
    use=np.max(np.abs(xy-centre),axis=1)<span*.75
    t=np.linspace(-span/2,span/2,560)
    x,y=np.meshgrid(t+centre[0],t+centre[1])
    pixels=np.c_[x.ravel(),y.ravel()]
    ii=cKDTree(xy[use]).query(pixels,workers=1)[1].reshape(x.shape)
    heights=LinearNDInterpolator(xy[use],z[use])(x,y)
    assert np.isfinite(heights).all()
    shade=LightSource(azdeg=305,altdeg=40).hillshade(heights,dx=t[1]-t[0],dy=t[0]-t[1])
    low=np.array([.28,.37,.43])
    high=np.array([.975,.982,.965])
    rgb=low+(high-low)*shade[:,:,None]
    extent=(x.min(),x.max(),y.min(),y.max())
    orange=LinearSegmentedColormap.from_list('moving',['#ffdf8d','#e96f31','#9d1723'])
    fig=plt.figure(figsize=(14,10),facecolor=PAPER)
    fig.text(.053,.961,f'FROZEN FAILURE     /     SEED {seed}     /     EVENT {event["event"]:.0f}',weight='bold',color=ICE,size=10)
    fig.text(.053,.907,'How much rock did one ice cell receive?',weight='bold',color=INK,size=24)
    fig.text(.053,.862,f'G13 assigned {event["volume_m3"]:,.0f} m³ to one {a[k]:,.0f} m² cell. Every source lay beneath more than 5 m of ice.',
             color=SUB,size=13)
    ax=fig.add_axes([.053,.303,.360,.504])
    ax.imshow(rgb,extent=extent,origin='lower')
    layer=np.ma.masked_where(d[use][ii]<=0.,d[use][ii])
    im=ax.imshow(layer,cmap=orange,vmin=0.,vmax=5.*np.ceil(layer.max()/5.),origin='lower',
                 interpolation='nearest',extent=extent)
    if h[use].min()<5.<h[use].max():
        ax.tricontour(*xy[use].T,h[use],levels=[5.],colors=[ICE],linewidths=1.15)
    ax.set(xticks=[],yticks=[],xlim=extent[:2],ylim=extent[2:])
    for edge in ax.spines.values():
        edge.set_color('#ccd2d0')
    ax.scatter([0],[0],s=150,linewidth=2.5,color=INK,edgecolor=PAPER)
    ax.annotate('Receiver',xy=(0,0),xytext=(0,16 if cm[1]<0 else -25),
           ha='center',textcoords='offset points',weight='bold',size=10,color=INK,
           bbox=dict(pad=3,fc=PAPER,ec='none'))
    x1=x.min()+.05*span
    y1=y.min()+.06*span
    for line,w in ((PAPER,5.5),(INK,2.5)):
        ax.plot([x1,x1+200],[y1,y1],lw=w,color=line,solid_capstyle='butt')
    ax.text(x1+100,y1+span*.021,'200 m',color=INK,size=9,ha='center',
            bbox=dict(pad=1.5,fc=PAPER,ec='none'))
    cb=fig.colorbar(im,cax=fig.add_axes([.054,.262,.356,.014]),orientation='horizontal')
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=SUB,labelsize=9,length=2.5)
    fig.text(.053,.214,'Removed rock depth in metres',size=11,color=SUB)
    fig.text(.053,.185,'Relief shows the bed beneath the glacier.',size=10,color=ICE)
    ax=fig.add_axes([.510,.295,.435,.510],facecolor=PAPER)
    distance=xy[sources]@(cm/np.linalg.norm(cm))
    q=toe['implied_centre_m']
    top=q+toe['implied_height_m']/2.
    floor=top-toe['implied_height_m']
    cm0=toe['source_centre_m']
    ax.set_xlim(-58.,max(distance)*1.12)
    ax.set_ylim(480.,100.*np.ceil((top+40.)/100.))
    for key in ('top','bottom','right','left'):
        ax.spines[key].set_visible(False)
    ax.set_axisbelow(True)
    ax.yaxis.grid(color='#dce3e4')
    ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.tick_params(labelsize=10,colors=SUB,length=0,pad=6)
    ax.set_xlabel('Projected distance uphill from the toe (m)',size=11,color=SUB,labelpad=8)
    ax.set_ylabel('Model elevation (m)',size=11,color=SUB,labelpad=8)
    ax.plot(distance,z[sources]-.5*d[sources],'o',ms=4.,mec='none',alpha=.70,color=BLUE)
    ax.bar(0,toe['implied_height_m'],bottom=floor,width=np.sqrt(a[k]),color=RUST,alpha=.86)
    ax.hlines(q,0,max(distance)*1.07,color=RUST,lw=1,linestyle='dashed')
    ax.annotate(f'If stored as a compact surface pile\n{toe["implied_height_m"]:,.0f} m of rock over {toe["ice_m"]:.0f} m of ice',
            xy=(0,top),xytext=(34,-4),va='top',textcoords='offset points',
            arrowprops=dict(arrowstyle='-',lw=1.2,color=RUST),color=RUST,weight='bold',size=12)
    ax.annotate(f'Implied centre of mass   {q:,.0f} m',xy=(85,q),xytext=(0,8),
             textcoords='offset points',color=RUST,size=11,weight='bold')
    zc=np.linalg.norm(cm)
    ax.scatter([zc],[cm0],s=75,color=INK,edgecolor=PAPER,linewidth=1.5)
    ax.annotate(f'Source centre   {cm0:,.0f} m',xy=(zc,cm0),xytext=(0,-55),
            textcoords='offset points',ha='center',va='top',
            arrowprops=dict(arrowstyle='-',color=INK,lw=1.),color=INK,size=11,weight='bold')
    fig.text(.510,.196,f'Blue points mark the centres of {len(sources)} removed columns.',size=10.7,color=BLUE)
    work=toe['implied_work_deficit_m4']*event['rhog']/1.e12
    fig.text(.053,.106,f'That interpretation would lift the rock’s centre of mass by {q-cm0:.0f} m and require {work:.2f} TJ.',
             size=15,color=INK,weight='bold')
    fig.text(.053,.062,'G13 tracks the stored volume without assigning a height. The red column tests what a local surface deposit would imply.',
             size=11,color=SUB)
    fig.savefig(base/'wedge.png',dpi=160,facecolor=PAPER)
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    base=LAB/args.build
    assert args.build.replace('-','').isalnum() and base.resolve()==base.absolute()
    wedge(base)
    for key in ('wedge','windows'):
        compress(base/(key+'.png'),base/(key+'.jpg'))
