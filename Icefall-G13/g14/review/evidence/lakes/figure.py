import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.tri import Triangulation, LinearTriInterpolator
from matplotlib.colors import LinearSegmentedColormap, LightSource
S='runs/'  # folder with the histories
plt.rcParams.update({'font.family':['Liberation Sans','DejaVu Sans'],'font.size':10}); T,T2='#191919','#666666'
runs=[('281115',S+'b06/Icefall-G13/runs/second/v4/281115',S+'t14/ponds/281115'),('321492',S+'v4/Icefall-G13/runs/twins/v4-nofuse/321492',S+'t14/ponds/321492')]
half=2000; n=801; cm=LinearSegmentedColormap.from_list('soil',['#eaf2fd','#a9cbf5','#257de0','#0f3f7a'])
fig,ax=plt.subplots(2,4,figsize=(13,7.5),dpi=150); fig.patch.set_facecolor('white')
for r,(seed,a,b) in enumerate(runs):
    c=None
    for k,d in enumerate((a,b)):
        z=np.load(d+'/stage6.npz'); xy,g,s,A,tri=(z[q] for q in('xy','f_bed','f_sed','area','tri')); L=g>0
        if c is None: c=(xy*A[:,None])[L].sum(0)/A[L].sum()
        m=(np.abs(xy-c)<half+60).all(1); t=tri[m[tri].all(1)]; ids,inv=np.unique(t,return_inverse=True); q=Triangulation(*xy[ids].T,inv.reshape(-1,3)); x=np.linspace(-half,half,n); X,Y=np.meshgrid(c[0]+x,c[1]+x)
        h=LinearTriInterpolator(q,g[ids])(X,Y).filled(0); e=LinearTriInterpolator(q,s[ids])(X,Y).filled(0); dx=x[1]-x[0]
        sh=LightSource(315,40).hillshade(h,vert_exag=1,dx=dx,dy=-dx); u=ax[r,k]; u.imshow(sh,cmap='gray',origin='lower',extent=(-2,2,-2,2),vmin=0,vmax=1)
        v=ax[r,2+k]; im=v.imshow(np.clip(e,0,1),cmap=cm,origin='lower',extent=(-2,2,-2,2),vmin=0,vmax=1); v.contourf(x/1000,x/1000,(e<.05).astype(float),levels=[.5,1.5],colors=['#f47230'])
        for w,title in((u,('Ground, engine as it is','Ground, real lakes only')[k]),(v,('Soil, engine as it is','Soil, real lakes only')[k])):
            w.set_xticks([]);w.set_yticks([]);[p.set_visible(False) for p in w.spines.values()]
            if r==0: w.set_title(title,loc='left',fontsize=10.5,color=T,pad=6)
    ax[r,0].set_ylabel('Island '+seed,fontsize=10.5,color=T)
ax[1,0].plot([-1.8,-.8],[-1.82,-1.82],color='white',lw=3,solid_capstyle='butt'); ax[1,0].text(-1.3,-1.72,'1 km',color='white',ha='center',fontsize=9)
fig.subplots_adjust(left=.03,right=.99,top=.86,bottom=.09,wspace=.03,hspace=.03)
cb=fig.add_axes([.53,.045,.2,.018]); fig.colorbar(im,cax=cb,orientation='horizontal'); cb.set_xticks([0,.5,1]); cb.set_xticklabels(['0','0.5','1 m or more']); cb.tick_params(length=0,colors=T2,labelsize=9); cb.set_title('Loose cover',fontsize=9,color=T2,loc='left',pad=3); [p.set_visible(False) for p in cb.spines.values()]
fig.patches.append(plt.Rectangle((.79,.045),.012,.018,transform=fig.transFigure,color='#f47230')); fig.text(.807,.048,'bare, under 5 cm',fontsize=9,color=T2)
fig.text(.03,.945,'Without the dry-slope rule the stripes in the soil and the ripples on the ground disappear',fontsize=13.5,fontweight='bold',color=T)
fig.text(.03,.91,'Today, 4 × 4 km around the centre of the land area of each standard island. Same places in both columns.',fontsize=9.5,color=T2)
fig.savefig('lakes.jpg',pil_kwargs=dict(quality=90))
