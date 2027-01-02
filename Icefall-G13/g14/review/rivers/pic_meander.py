import sys;sys.argv=[sys.argv[0],sys.argv[1],sys.argv[2],*sys.argv[3:]]
import numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import test_meander as T
out=sys.argv[2];rules=sys.argv[3].split(',');turns=[int(x) for x in sys.argv[4].split(',')];sp=float(sys.argv[5]) if len(sys.argv)>5 else 4.615
f,ax=plt.subplots(len(rules)*len(turns),1,figsize=(18,3.6*len(rules)*len(turns)),dpi=72);k=0;ax=np.atleast_1d(ax)
for r in rules:
    o=T.go(sp,r,turns=max(turns),keep=turns)
    for t,bed,q,k_ in o['snap']:
        a=ax[k];k+=1;x,y=o['p'].T;z=bed-.004*x;a.scatter(x,y,c=z,s=5*(sp/4.615)**2,cmap='terrain',vmin=-2,vmax=3,lw=0);l=q>.3*T.YEAR;a.scatter(x[k_],y[k_],s=1,c='k',alpha=.35,lw=0);a.plot(x[l],y[l],'.',ms=1.5,c='r');a.set_aspect('equal');a.set_xlim(600,3000);a.set_ylim(-230,230);a.set_title(f'{r}, {t*400} years, winding {o["winding"]:.2f}, bends {o["wave"]:.1f} widths',fontsize=9)
f.tight_layout();f.savefig(out)
