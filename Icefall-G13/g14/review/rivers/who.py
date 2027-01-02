"""Height change by process on gentle and steep ground of one square, for several runs, area weighted, in metres over the last 22,000 years."""
import sys,os,numpy as np
S=os.environ['COAST_WORK']+'/riv/runs/'
for a in sys.argv[1:]:
    r,k=a.split(':');f=S+f'{r}/square{k}.npz';f=f if os.path.exists(f) else S+f'{r}/square.npz';z=np.load(f);w=np.load(S+r+'/who.npz');b=z['box'];xy=z['xy'];q=w['xy']
    ins=lambda p:(p[:,0]>=b[0])&(p[:,0]<b[2])&(p[:,1]>=b[1])&(p[:,1]<b[3]);i=ins(xy);assert len(q)==len(xy) and np.abs(q-xy).max()<.1
    A=z['area'];bed=z['f_bed'];Q=z['Q']/3.156e7;rec=z['rec'];ti=[j for j in range(len(z['times']))];h0=z['h0_bed'] if 'h0_bed' in z else None
    from scipy.spatial import cKDTree
    T=cKDTree(xy);hi=np.array([np.ptp(bed[n]) for n in T.query_ball_point(xy[i][::max(1,len(xy)//40000)],60.)]);near=np.flatnonzero(i)[::max(1,len(xy)//40000)]
    riv=cKDTree(xy[i&(Q>=.1)]);d=riv.query(xy[near])[0]
    print('==',a,'points',i.sum(),'| loose cover now, middle %.2f m, mean %.2f m'%(np.median(z['f_sed'][i]),(z['f_sed'][i]*A[i]).sum()/A[i].sum()),'| mean height %.1f m'%((bed*A)[i].sum()/A[i].sum()))
    for nm,m in(('within 20 m of a river',d<=20),('20 to 200 m from it, gentle',(d>20)&(d<=200)&(hi<14)),('farther, gentle',(d>200)&(hi<14)),('steep ground',hi>=40)):
        n=near[m];t=A[n].sum();v={k:float((w[k][n]*A[n]).sum()/t) for k in w.files if k!='xy'};v={k:round(x,2) for k,x in sorted(v.items(),key=lambda q:q[1]) if abs(x)>=.02};print('  %-30s %5.1f%% | loose %.2f m |'%(nm,100*m.mean(),(z['f_sed'][n]*A[n]).sum()/t),v,'| sum %.2f'%sum(v.values()))
