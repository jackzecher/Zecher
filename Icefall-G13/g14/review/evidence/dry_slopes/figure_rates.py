import numpy as np, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.tri import Triangulation, LinearTriInterpolator
from matplotlib.colors import LightSource
S='SCRATCH/'; plt.rcParams.update({'font.family':['Liberation Sans','DejaVu Sans'],'font.size':10}); T,T2='#191919','#666666'
std={'281115':S+'b06/Icefall-G13/runs/second/v4/281115','321492':S+'v4/Icefall-G13/runs/twins/v4-avx2/321492'}
cols=[('Model as it is',None),('Three repairs','all'),('Three repairs, half the soil rate','all05'),('Three repairs, a fifth of the soil rate','all02')]
fig,ax=plt.subplots(2,4,figsize=(13,7.6),dpi=170); fig.patch.set_facecolor('white')
for r,seed in enumerate(std):
    c=half=None
    for k,(title,n) in enumerate(cols):
        z=np.load((std[seed] if n is None else S+'t14/%s/%s'%(n,seed))+'/stage6.npz'); xy,g,A,tri=(z[q] for q in('xy','f_bed','area','tri')); L=g>0
        if c is None: P=xy[L]; c=(P.min(0)+P.max(0))/2; half=(P.max(0)-P.min(0)).max()/2+1700
        m=(np.abs(xy-c)<half+60).all(1); t=tri[m[tri].all(1)]; ids,inv=np.unique(t,return_inverse=True); q=Triangulation(*xy[ids].T,inv.reshape(-1,3)); N=1000; x=np.linspace(-half,half,N); X,Y=np.meshgrid(c[0]+x,c[1]+x)
        h=LinearTriInterpolator(q,g[ids])(X,Y).filled(-50); dx=x[1]-x[0]; sh=LightSource(315,40).hillshade(np.maximum(h,0),vert_exag=1,dx=dx,dy=-dx); rgb=np.repeat(np.clip(.08+.92*sh,0,1)[...,None],3,2); rgb[h<=0]=np.array([0xdc,0xe8,0xf6])/255
        u=ax[r,k]; u.imshow(rgb,origin='lower',extent=(-half,half,-half,half)); u.set_xticks([]);u.set_yticks([]);[p.set_visible(False) for p in u.spines.values()]
        sl=z['l_slope'] if 'l_slope' in z.files else None
        mean=(g*A)[L].sum()/A[L].sum(); u.text(.02,.02,'mean height %.0f m'%mean,transform=u.transAxes,fontsize=9.5,color=T,va='bottom')
        if r==0: u.set_title(title,loc='left',fontsize=10.5,color=T,pad=6)
        if k==0:
            u.set_ylabel('Island '+seed,fontsize=10.5,color=T); u.plot([half-5900,half-900],[half-1500]*2,color=T,lw=2.5,solid_capstyle='butt'); u.text(half-3400,half-1200,'5 km',ha='center',fontsize=9,color=T)
fig.subplots_adjust(left=.03,right=.99,top=.85,bottom=.02,wspace=.02,hspace=.02)
fig.text(.03,.94,sys.argv[1],fontsize=13.5,fontweight='bold',color=T); fig.text(.03,.905,'Today, same seed and same frame in each row. One history per map, standard steps.',fontsize=9.5,color=T2)
fig.savefig(S+'t14/rates.jpg',pil_kwargs=dict(quality=90))
