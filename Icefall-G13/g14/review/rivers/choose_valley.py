"""Draw three 1.92 km squares by rules written before any finer run: a mountain valley, a lowland river and a steep valley. Random among all that qualify.
The steep rule was added after the first two draws and before any run, because the mountain draw turned out gentle. Both first draws were kept."""
import sys,json,numpy as np
z=np.load(sys.argv[1]);xy,bed,sed,A=z['xy'],z['f_bed'],z['f_sed'],z['area'];oc=z['l_ocean'].astype(bool);Q=z['l_Q']/3.156e7;rec=z['l_rec'];ln=z['l_len'];mode=z['l_mode'];H=z['l_H'];SUB=240/13;SIDE=104*SUB
slope=np.where(rec!=np.arange(len(rec)),(bed-bed[rec])/np.maximum(ln,1e-9),0);from scipy.ndimage import uniform_filter
n=480;dx=38400/n;ij=(np.minimum((xy/dx).astype(int),n-1));k=ij[:,1]*n+ij[:,0];c=np.maximum(np.bincount(k,minlength=n*n),1);G=(np.bincount(k,bed,n*n)/c).reshape(n,n);gy,gx=np.gradient(G,dx);tilt=np.degrees(np.arctan(np.hypot(gx,gy))).ravel()[k]
print('largest rivers, m3/s',np.sort(Q[~oc&oc[rec]])[-8:].round(2),'nodes',len(xy))
rows=[];order=np.argsort(xy[:,0]);X=xy[order,0]
for x0 in np.arange(240,38400-SIDE,240.):
    a,b=np.searchsorted(X,[x0,x0+SIDE]);q=order[a:b]
    for y0 in np.arange(240,38400-SIDE,240.):
        w=q[(xy[q,1]>=y0)&(xy[q,1]<y0+SIDE)]
        if len(w)<9000:continue
        land=A[w][~oc[w]].sum()/A[w].sum()
        if land<.98:continue
        river=w[(Q[w]>=.5)&(mode[w]==0)];big=w[(Q[w]>=1)&(mode[w]==0)];small=w[(Q[w]>=.1)&(mode[w]==0)]
        rows.append(dict(box=[float(v) for v in(x0,y0,x0+SIDE,y0+SIDE)],land=float(land),river_km=float(ln[river].sum()/1e3),big_km=float(ln[big].sum()/1e3),small_km=float(ln[small].sum()/1e3),largest=float(Q[w].max()),relief=float(np.percentile(bed[w],98)-np.percentile(bed[w],2)),gentle=float((tilt[w]<6).mean()),river_slope=float(np.median(slope[river])) if len(river) else None,ice=float((H[w]>5).mean()),lake=float((mode[w]==2).mean())))
M=[r for r in rows if r['river_km']>=1.5 and r['relief']>=300 and r['ice']<.02]
L=[r for r in rows if r['big_km']>=1.5 and r['gentle']>=.5 and r['ice']<.02]
T=[r for r in rows if r['small_km']>=1.5 and r['relief']>=600 and r['ice']<.02 and r['gentle']<=.1]
g=np.random.default_rng(20270102);out=dict(looked_at=len(rows))
for name,R,rule in(('mountain',M,'all land, 1.5 km or more of river above 0.5 m3/s, 300 m of relief, no ice'),('lowland',L,'all land, 1.5 km or more of river above 1 m3/s, at least half of it gentler than 6 degrees over 80 m, no ice'),('steep',T,'all land, 1.5 km or more of stream above 0.1 m3/s, 600 m of relief, at most a tenth gentler than 6 degrees over 80 m, no ice')):
    r=R[int(g.integers(len(R)))];out[name]=dict(drawn=r,qualify=len(R),rule=rule);print(name,len(R),'of',len(rows),'qualify | drawn',{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
    print('   middle values of all that qualify:',{k:round(float(np.median([q[k] for q in R if q[k] is not None])),3) for k in('river_km','largest','relief','gentle','river_slope','lake')})
json.dump(out,open(sys.argv[2],'w'),indent=1)
