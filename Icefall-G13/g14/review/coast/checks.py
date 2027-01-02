"""Two checks asked for by the lead: how often the creep limits act on the finer points, and whether the seam between the two spacings shows.  checks.py caps RUN... | seam RUN..."""
import sys,numpy as np
import where
W=where.WORK
def caps(r):
    f=np.load(W/f'runs/{r}/creep.npz');a=[f[f'a{i}'] for i in range(16)];N=int(a[0]);p,nb,L,fw,A,sk,prod,Dc,Sc,dt,sub,subf,m,bed,sed=a[1:];i=np.repeat(np.arange(N),np.diff(p));h=float(dt)/int(subf);z,s=bed,sed+np.where(sk==0,.45*np.log1p(prod*float(dt)*np.exp(-sed/.45)/.45),0)
    k=((m[i]>1)|(m[nb]>1))&(z[i]>z[nb])&(sk[i]==0);i,j,L,fw=i[k],nb[k],L[k],fw[k];g=(z[i]-z[j])/L;q=np.minimum(g/float(Sc),.97);F=Dc[i]*g/(1-q*q)*fw*h;out=np.bincount(i,F,N);have=s[i]*A[i]*.5;thin=out[i]>have;F2=np.where(thin,F*have/np.maximum(out[i],1e-300),F);top=(z[i]-z[j])*A[i]*A[j]/(A[i]+A[j])/6;cap=F2>top
    print(f'{r}: {len(i):,} downhill links between finer points, {int(subf)} small steps of {h:.1f} years | limited by thin soil {100*thin.mean():.1f}% (moving {100*F2[thin].sum()/F2.sum():.0f}% of the soil) | limited by the one-sixth rule {100*cap.mean():.2f}%, of them steeper than 40 degrees {100*(g[cap]>.84).mean():.0f}%; they would have moved {100*F2[cap].sum()/F2.sum():.0f}% of the soil and moved {100*top[cap].sum()/np.minimum(F2,top).sum():.0f}%')
def seam(r):
    """On the whole mesh, one saved step about 7,000 years ago."""
    f=np.load(W/f'runs/{r}/creep.npz');p,nb,L,m,bed,sed=f['a1'],f['a2'],f['a3'],f['a13'],f['a14'],f['a15'];N=int(f['a0']);i=np.repeat(np.arange(N),np.diff(p));k=i<nb;i,j,L=i[k],nb[k],L[k];s=(m[i]>1)!=(m[j]>1);ring=np.zeros(N,bool);ring[i[s]]=ring[j[s]]=True
    for _ in range(3):
        w=ring[i]|ring[j];ring[i[w]]=ring[j[w]]=True
    d=abs(bed[i]-bed[j])/L;dry=(bed[i]>-35)&(bed[j]>-35);g=lambda k:'%d links, slope median %.3f, 90%% below %.2f, 99%% below %.2f'%(k.sum(),*np.percentile(d[k],(50,90,99)));near=ring[i]&ring[j]&~s;print(r,'| land at that time, links from finer to 20 m points:',g(s&dry),'| beside them, finer:',g(near&dry&(m[i]>1)),'| beside them, 20 m:',g(near&dry&(m[i]==1)))
{'caps':caps,'seam':seam}[sys.argv[1]];[({'caps':caps,'seam':seam}[sys.argv[1]])(r) for r in sys.argv[2:]]
