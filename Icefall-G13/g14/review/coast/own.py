"""What only the formed coast can tell: its streams, falls, ponds, sand and bare rock, and how much was worn away.  own.py RUN..."""
import sys,json,numpy as np
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
from scipy import ndimage as ndi
import feat,where
S=str(where.WORK)+'/';Y=3.156e7
def own(run):
    z=np.load(S+f'runs/{run}/square.npz');b=z['box'];xy,bed,sed,A,oc,Q,mode,rec,ln,w=[z[k] for k in('xy','f_bed','f_sed','area','ocean','Q','mode','rec','len','w')];Q=Q/Y;N=len(xy);t=z['tri'];i=np.arange(N)
    e=60;In=(xy[:,0]>b[0]+e)&(xy[:,0]<b[2]-e)&(xy[:,1]>b[1]+e)&(xy[:,1]<b[3]-e);land=In&(oc==0);a=A[land].sum()/1e6;o=dict(land_km2=a)
    for q in(1,8,30):o[f'stream_{q}']=ln[land&(Q>=q/1e3)&(mode==0)&(rec>=0)&(rec!=i)].sum()/1e3/a                     # km of stream per km2 carrying at least q L/s
    # steps: runs of links steeper than 45 or 60 degrees along streams of at least 1 L/s
    go=(rec>=0)&(rec!=i)&(Q>=1e-3)&(oc==0)&(mode==0);dr=np.zeros(N);dr[go]=bed[go]-np.maximum(bed[rec[go]],np.where(oc[rec[go]]==1,0,-1e9));sl=np.zeros(N);sl[go]=dr[go]/np.maximum(ln[go],.01)
    for name,s in(('falls45',1.),('falls60',1.732)):
        st=go&(sl>=s);H=np.zeros(N);top=st.copy();r=rec[st];top[r[st[r]]]=False;f=[]
        for k in np.flatnonzero(top&In):
            h=0;q=Q[k];j=k
            while st[j]:h+=dr[j];j=rec[j]
            f.append((h,q,bool(oc[j]==1 or bed[j]<2.5)))
        f=np.array(f) if f else np.zeros((0,3));
        for h in(3,10,30):o[f'{name}_{h}m']=int((f[:,0]>=h).sum())
        o[f'{name}_sea']=int(((f[:,0]>=3)&(f[:,2]>0)).sum());o[f'{name}_top']=float(f[:,0].max()) if len(f) else 0.
        o[f'{name}_8Ls']=int(((f[:,0]>=3)&(f[:,1]>=8e-3)).sum());o[f'{name}_small']=int(((f[:,0]>=3)&(f[:,0]<10)).sum())
    E=np.unique(np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],1),axis=0);p=(mode==2)&(w-bed>.05)
    k=p[E[:,0]]&p[E[:,1]];_,lab=connected_components(coo_matrix((np.ones(k.sum()),(E[k,0],E[k,1])),shape=(N,N)),directed=False)
    L=lab[p&land];o['ponds']=len(np.unique(L))/a;o['pond_ha']=A[p&land].sum()/1e4
    R=feat.formed(S+f'runs/{run}/square.npz');D=feat.formed(S+f'runs/{run}/square.npz','f_sed');sea=feat.sea_of(R);l=~sea;c=(slice(60,-60),)*2;edge=(l&ndi.binary_dilation(sea))[c]
    gy,gx=np.gradient(R);G=np.degrees(np.arctan(np.hypot(gx,gy)));sand=edge&(D[c]>=.5);o['beach_share']=float(sand.sum()/edge.sum());lb,n=ndi.label(sand,feat.EIGHT);m=np.bincount(lb.ravel())[1:];o['beaches']=int((m>=15).sum());o['beach_len']=float(np.median(m[m>=15])) if (m>=15).any() else 0.
    km=json.load(open(S+f'runs/{run}/feat.json'))['coast_km'];o['rock_platform_m']=float(((R>-3)&(R<2)&(G<6)&(D<.3))[c].sum()/1e3/km);o['sand_flat_m']=float(((R>-3)&(R<2)&(G<6)&(D>=.5))[c].sum()/1e3/km)
    o['bare_rock']=float((D[c][l[c]]<.1).mean());o['bare_steep']=float(((D<.1)&(G>=45))[c][l[c]].mean());o['soil_m']=float(np.median(D[c][l[c]]));o['sand_Mm3']=float(sed[In].dot(A[In])/1e6)
    T=list(z['times']);rock=lambda q:float(((z[f'h{T.index(q)}_bed'].astype('f8')-z[f'h{T.index(q)}_sed'])*A)[In].sum()/A[In].sum()) if q in T else None
    o['rock_mean_m']=rock(0.);o['rock_start_m']=rock(T[0]);o['land_mean_m']=float(bed[land].dot(A[land])/A[land].sum());o['land_p90_m']=float(np.percentile(R[c][l[c]],90));o['land_p10_m']=float(np.percentile(R[c][l[c]],10))
    for q in(-7000.,-3000.):
        if q in T:h=z[f'h{T.index(q)}_bed'];o[f'lost_land_{int(-q/1000)}ka_ha']=float(A[In&(h>=0)&(bed<0)].sum()/1e4);o[f'new_land_{int(-q/1000)}ka_ha']=float(A[In&(h<0)&(bed>=0)].sum()/1e4)
    return o
if __name__=='__main__':
    for r in sys.argv[1:]:json.dump(own(r),open(S+f'runs/{r}/own.json','w'),indent=1)
