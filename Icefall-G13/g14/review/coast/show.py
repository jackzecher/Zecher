"""One real coast held at four point spacings, above our coast formed at the same four, with today's rock and with finer rock. Ours after its loose ground has settled (settle.py).
show.py OUT SIZE REALNO x y | our window centre x y (metres from the square's corner) | 4 runs, today's rock | 4 runs, finer rock ('-' where there is none). Red rings: rock islets and stacks (rocks.py)."""
import sys,numpy as np,feat
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
out,W=sys.argv[1],int(sys.argv[2]);rn=int(sys.argv[3]);rx,ry,ox,oy=map(int,sys.argv[4:8]);A,B=sys.argv[8:12],sys.argv[12:16];INK='#22262b'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
def light(z,sea):
    gy,gx=np.gradient(z);n=np.sqrt(1+gx**2+gy**2);s=np.clip((.62*.75+(.55*gx+.55*gy)*.9)/n+.18,0,1)**.9                      # lit from the upper left
    sl=np.degrees(np.arctan(np.hypot(gx,gy)));c=np.array([.80,.77,.66])*np.ones(z.shape+(3,));steep=np.clip((sl-32)/14,0,1)[...,None];c=c*(1-steep)+np.array([.66,.63,.60])*steep
    low=np.clip(1-(z-1.5)/2.5,0,1)[...,None]*(sl<12)[...,None];c=c*(1-low)+np.array([.93,.85,.66])*low;im=np.clip(c*(.35+.85*s[...,None]),0,1)
    d=np.clip(-z/9,0,1)[...,None];w=np.array([.48,.68,.80])*(1-d)+np.array([.20,.39,.58])*d;im[sea]=w[sea];return im
def cut(z,x,y):h=W//2;x=min(max(x,h),z.shape[1]-h);y=min(max(y,h),z.shape[0]-h);return (slice(y-h,y+h),slice(x-h,x+h))
from rocks import rocks
f,ax=plt.subplots(3,4,figsize=(16,12.75),dpi=110)
for a,c,t in zip(ax[0],(18.46,9.23,4.615,1.846),('20 m points','10 m points','5 m points','2 m points')):z=feat.surveyed(rn,c);a.imshow(light(z,feat.sea_of(z))[cut(z,rx,ry)],interpolation='lanczos');a.set_title(t,fontsize=14,color=INK)
for row,runs in((1,A),(2,B)):
    for a,r in zip(ax[row],runs):
        if r=='-':a.text(.5,.5,'Same as above.\nThe finer detail is too small\nfor points 20 m apart.',ha='center',va='center',transform=a.transAxes,color='#5d656e',fontsize=12.5);a.set_facecolor('#f4f5f6');a.set_xlim(0,1);a.set_ylim(0,1);a.set_aspect('equal');continue
        z,found=rocks(r);k=cut(z,ox,oy);a.imshow(light(z,feat.sea_of(z))[k],interpolation='lanczos');[a.add_patch(plt.Circle((x-k[1].start,y-k[0].start),W*.022,fill=False,ec='#d1242f',lw=1.8)) for x,y,*_ in found if k[1].start<x<k[1].stop and k[0].start<y<k[0].stop]
for a in ax.ravel():a.set_xticks([]);a.set_yticks([]);[s.set_visible(False) for s in a.spines.values()]
for a in(ax[0,0],ax[1,0]):a.plot([W*.05,W*.05+100],[W*.95]*2,c='white',lw=4,solid_capstyle='butt');a.text(W*.05,W*.925,'100 m',color='white',fontsize=11.5,va='bottom')
for a,t in zip(ax[:,0],('A real coast\n(Southland, New Zealand)','Our coast,\nrock as it is today','Our coast,\nfiner cracks and layers')):a.set_ylabel(t,fontsize=14,color=INK,labelpad=8)
plt.subplots_adjust(left=.045,right=.995,top=.965,bottom=.008,wspace=.02,hspace=.02);plt.savefig(out)
