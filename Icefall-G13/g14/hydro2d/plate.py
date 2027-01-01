"""Render actual sampled beds and finite-volume states. No interpolation of wet cells."""
from pathlib import Path
import json,hashlib,argparse
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize

INK='#183036'
TYPE='#466167'
BLUE='#006480'
BACKGROUND='#f8f7f1'
water=LinearSegmentedColormap.from_list('depth',['#80e1cf','#139faa','#086584','#14305c'])
norm=Normalize(0,.30,clip=True)

def shade(z,d):
    yy,xx=np.gradient(z,d)
    light=(-.56*xx-.48*yy+.68)/(1+xx**2+yy**2)**.5
    return (np.clip(.56+.54*light,.25,1.0)[:,:,None]*np.array([.935,.893,.824]))

def panel(ax,z,h,d,q0=None,q1=None):
    # x and y are physical distances in the fixed reach frame. Source on left.
    y=len(h)*d/2
    im=shade(z,d)
    wet=h>.004
    col=water(norm(h))[:,:,:3]
    im[wet]=col[wet]
    ax.imshow(im,origin='lower',interpolation='nearest',extent=(-3,3,-y,y))
    if q0 is not None:
        step=max(1,int(np.ceil(.33/d)))
        iy,ix=np.mgrid[step//2:len(h):step,step//2:h.shape[1]:step]
        qx=q0[iy,ix];qy=q1[iy,ix];q=np.hypot(qx,qy)
        ok=(q>.003)&(h[iy,ix]>.004)
        ax.quiver((ix[ok]+.5)*d-3,(iy[ok]+.5)*d-y,qx[ok]/q[ok],qy[ok]/q[ok],
             color='white',alpha=.93,angles='xy',scale_units='xy',scale=4.35,pivot='mid',width=.0046)
    for x in ax.spines.values():x.set_visible(False)
    ax.set_xticks([]);ax.set_yticks([])
    ax.set_xlim(-3,3);ax.set_ylim(-y,y)
    ax.plot([-2.74,-1.74],[-y+.31]*2,color=INK,lw=2.2)
    ax.text(-2.24,-y+.42,'1 m',color=INK,fontsize=8,ha='center',weight='bold',
            bbox=dict(facecolor=BACKGROUND,edgecolor='none',pad=.9,alpha=.81))

def render(root,seed,idx,dx,dest,wide=False):
    item=f'{idx:02d}-{dx}'
    pairs=[]
    for group in ('ref','curve'):
        bed=(root/"wide" if wide else root)/group/seed/(item+'.npz')
        r=root/('broad' if wide else 'trials')/group/seed/str(dx)
        j=json.loads((r/(item+'.json')).read_text())
        if j['source_sha256']!=hashlib.sha256(bed.read_bytes()).hexdigest():
            raise ValueError('wrong input grid')
        with np.load(bed) as f:
            data={k:f[k] for k in f.files}
        if 'error' in j:raise ValueError(j['error'])
        state=None
        if j['inlet']!='absent':
            state=np.load(r/(item+'.npz'))['state']
            if abs(state[:,:,0].sum()*j['dx']**2-j['volume'])>1.e-8:
                raise ValueError('storage mismatch')
        pairs.append((data,j,state))
    a,b=[v[0] for v in pairs]
    for k in ('position','i','t','along','across','down','q','half_width'):
        if not np.array_equal(a[k],b[k]):raise ValueError(k+' differs')
    height=len(a['z'])*dx/100
    width=12.8; tall=height*.49+3.4
    fig=plt.figure(figsize=(width,tall),facecolor=BACKGROUND)
    def title(x,y,s,size=10,col=INK,weight='normal'):
        fig.text(x/width,1-y/tall,s,va='top',fontsize=size,color=col,weight=weight)
    title(.43,.29,'ICEFALL     /     CHANNEL EXPERIMENTS                                          '+seed+'     •     '+str(int(a['i']))+'     /     '+str(dx)+' CM',9,BLUE,'bold')
    title(.41,.56,'How the same discharge moves over two beds',20,INK,'bold')
    title(.44,1.03,f'Inflow from the left at {1000*float(a["q"]):.1f} L/s    ·    6 m reach    ·    Open sides    ·    Bed grade {100*float(a["slope"]):.1f}%    ·    24 s from dry',10,TYPE)
    if wide: title(10.9,.29,'DOUBLE SPAN',9,BLUE,'bold')
    for col,(source,j,state) in enumerate(pairs):
        x=.44+col*6.12
        title(x,1.49,('A   /   Raster bed' if col==0 else 'B   /   Native triangular bed'),12,INK,'bold')
        for k in range(2):
            l=x+3*k
            title(l,1.84,['Displayed water','Calculated flow at 24 s'][k],10,TYPE)
            ax=fig.add_axes([l/width,(tall-2.07-height*.48)/tall,2.88/width,height*.48/tall])
            if k==0:panel(ax,source['z'],source['display_depth'],dx/100)
            elif state is not None:panel(ax,source['z'],state[:,:,0],dx/100,state[:,:,1],state[:,:,2])
            else:
                ax.axis('off');ax.text(.5,.5,'No measured inlet',ha='center',va='center',color=TYPE)
        if state is not None:
            w=j['windows'][-1]
            title(x,2.22+height*.48,f"Downstream  {w['downstream_fraction']:.1%}      Sides  {w['lateral_fraction']:.1%}      Back  {w['upstream_fraction']:.1%}      Stored  {w['storage_change']:.1%}",9,INK,'bold')
    title(.44,tall-.86,'Boundary volumes and storage changes are relative to inflow during seconds 18–24. Arrows give direction only.',9.3,TYPE)
    title(.44,tall-.51,'WATER DEPTH',8.5,BLUE,'bold')
    cb=fig.add_axes([1.65/width,.37/tall,2.5/width,.105/tall])
    cb.imshow(np.linspace(0,.3,256)[None,:],cmap=water,norm=norm,aspect='auto',extent=(0,30,0,1))
    cb.set_xticks([0,10,20,30],['0','10','20','≥30 cm']);cb.tick_params(length=0,labelsize=8,colors=TYPE);cb.set_yticks([])
    for s in cb.spines.values():s.set_visible(False)
    title(4.73,tall-.51,'Depths ≤4 mm omitted from colour only. The solver retains all water.',9,TYPE)
    fig.savefig(dest,dpi=122,format='jpeg',pil_kwargs={'quality':88,'optimize':True})
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('seed')
    p.add_argument('index',type=int)
    p.add_argument('dest',type=Path)
    p.add_argument('--dx',type=int,choices=(5,10),default=5)
    p.add_argument('--wide',action='store_true')
    o=p.parse_args()
    render(o.root,o.seed,o.index,o.dx,o.dest,o.wide)
