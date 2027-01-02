"""River features counted the same way on formed and surveyed ground. 1.92 km squares, 2 m cells, 60 m rim left out.

Every definition is a shape on the ground or along the line water takes over it. Nothing here knows how the ground was made, and nothing feeds back into the model.
Streams are ranked by catchment in km2. For our island that is discharge divided by its middle runoff, 4.93 m a year, so 0.1 m3/s counts as 0.64 km2."""
import sys,json,heapq,os,numpy as np
from scipy import ndimage as ndi
from numba import njit
C=2.;RIM=30;RUN=4.93;EIGHT=np.ones((3,3),bool);SMALL,STREAM,RIVER=.05,.64,3.2
@njit(cache=True)
def drain(z,shut):
    """Flood inward from the edge, except where a river comes in. Every cell drains to its steepest settled neighbour; w is the surface with hollows filled."""
    ny,nx=z.shape;N=ny*nx;rec=np.full(N,-1,np.int32);order=np.empty(N,np.int32);st=np.zeros(N,np.uint8);f=z.copy().ravel();w=f.copy();h=[(np.float32(0),np.int32(0))];h.pop();n=0;pit=np.empty(N,np.int32);a=b=0
    for i in range(N):
        y,x=i//nx,i%nx
        if (y==0 or x==0 or y==ny-1 or x==nx-1) and not shut[y,x]:st[i]=1;heapq.heappush(h,(w[i],np.int32(i)))
    while h or a<b:
        if a<b:i=pit[a];a+=1
        else:v,i=heapq.heappop(h)
        if st[i]==2:continue
        st[i]=2;order[n]=i;n+=1;y,x=i//nx,i%nx;best=np.float32(0);k=rec[i]
        if f[i]>=w[i] and k>=0:
            for d in range(9):
                p,q=y+d//3-1,x+d%3-1
                if d==4 or p<0 or q<0 or p>=ny or q>=nx:continue
                j=p*nx+q
                if st[j]==2 and w[j]<w[i]:
                    g=(w[i]-w[j])/(1.4142135 if d%2==0 else 1.)
                    if g>best:best=g;k=j
            rec[i]=k
        for d in range(9):
            p,q=y+d//3-1,x+d%3-1
            if d==4 or p<0 or q<0 or p>=ny or q>=nx:continue
            j=p*nx+q
            if st[j]==0:
                st[j]=1;rec[j]=i
                if f[j]<=w[i]:w[j]=w[i];pit[b]=j;b+=1
                else:heapq.heappush(h,(f[j],np.int32(j)))
    return rec,order[:n],w
@njit(cache=True)
def gather(rec,order,a):
    for k in range(len(order)-1,-1,-1):
        if rec[order[k]]>=0:a[rec[order[k]]]+=a[order[k]]
@njit(cache=True)
def stems(rec,order,A,T):
    """The stream net as lines, each from its mouth or junction up to its head, always up the larger branch."""
    N=len(rec);big=np.full(N,-1,np.int32);cells=np.empty(N,np.int32);at=[0];into=[-1];into.pop();n=0
    for i in order:
        r=rec[i]
        if r>=0 and A[i]>=T and (big[r]<0 or A[i]>A[big[r]]):big[r]=i
    for i in order:
        if A[i]<T or (rec[i]>=0 and big[rec[i]]==i):continue
        into.append(rec[i]);j=i
        while j>=0:cells[n]=j;n+=1;j=big[j]
        at.append(n)
    return cells[:n],np.array(at),np.array(into)
def smooth(v,r):return ndi.uniform_filter1d(v,2*r+1,mode='nearest')
def falls(x,y,z,lim):
    """Runs of a stream line steeper than 51 degrees over 4 m. Returns bottom index, top index, height."""
    n=len(z)
    if n<4:return []
    s=(z[2:]-z[:-2])/np.maximum(np.hypot(x[2:]-x[:-2],y[2:]-y[:-2]),C);k=np.flatnonzero(s>=lim);out=[]
    if not len(k):return []
    for g in np.split(k,np.flatnonzero(np.diff(k)>2)+1):out.append((g[0],g[-1]+2,float(z[g[-1]+2]-z[g[0]])))
    return out
@njit(cache=True)
def beside(A,w,cells,ny,nx,r):
    """Stream lines on the bed of a river at least twice as large, within r cells and half a metre of its height."""
    o=np.zeros(len(cells),np.bool_)
    for k in range(len(cells)):
        y,x=cells[k]//nx,cells[k]%nx
        for p in range(max(0,y-r),min(ny,y+r+1)):
            for q in range(max(0,x-r),min(nx,x+r+1)):
                j=p*nx+q
                if (p-y)**2+(q-x)**2<=r*r and A[j]>=2*A[cells[k]] and abs(w[j]-w[cells[k]])<.5:
                    # below its junction a stream is part of the river anyway, so only lines that run alongside are caught here
                    o[k]=True;break
            if o[k]:break
    return o
@njit(cache=True)
def across(z,Y,X,ty,tx,zc,hs,far):
    """How far to each side of the stream the ground first stands h metres above it. Cells; far if it never does."""
    o=np.full((len(Y),2,len(hs)),np.float32(far));ny,nx=z.shape
    for k in range(len(Y)):
        for s in range(2):
            m=0;g=1. if s else -1.
            for d in range(1,far):
                p,q=int(round(Y[k]+g*tx[k]*d)),int(round(X[k]-g*ty[k]*d))
                if p<0 or q<0 or p>=ny or q>=nx:break
                while m<len(hs) and z[p,q]>=zc[k]+hs[m]:o[k,s,m]=d;m+=1
                if m==len(hs):break
    return o
def pieces(a,lo,hi=1e18):
    lab,n=ndi.label(a,EIGHT);c=np.bincount(lab.ravel(),minlength=n+1);k=np.flatnonzero((c>=lo)&(c<=hi));return lab,k[k>0],c
def measure(z1,inflow,detail=False):
    """z1: 1 m heights, first row at the north or south edge. inflow: rows of (row, column, km2) in metres from the first corner, on the edge."""
    n=z1.shape[0]//2;z=z1.reshape(n,2,n,2).mean((1,3)).astype('f4');shut=np.zeros((n,n),bool);src=np.zeros((n,n));rim=np.zeros((n,n),bool);rim[0]=rim[-1]=True;rim[:,0]=rim[:,-1]=True;ey,ex=np.nonzero(rim)
    for r,c,a in sorted(inflow,key=lambda q:q[2]):                         # the river enters at the lowest edge cell within 60 m of where the coarse net crosses the edge
        d=np.hypot(ey*C-r,ex*C-c);k=np.flatnonzero(d<=60)
        if not len(k):continue
        k=k[z[ey[k],ex[k]].argmin()];src[ey[k],ex[k]]+=a;q=np.hypot(ey*C-ey[k]*C,ex*C-ex[k]*C)<=40;shut[ey[q],ex[q]]=True
    rec,order,w=drain(z,shut);A=src.ravel()+C*C/1e6;gather(rec,order,A);W=w.reshape(n,n);I=np.zeros((n,n),bool);I[RIM:-RIM,RIM:-RIM]=True
    level=(ndi.maximum_filter(z,5)-ndi.minimum_filter(z,5)<.02);lab,k,c=pieces(level,500);deep=ndi.distance_transform_edt(level);k=[q for q in k if deep[lab==q].max()>=12];still=np.isin(lab,k);lab,k,c=pieces(W-z>.3,250);still|=np.isin(lab,k)          # level water 50 m wide or more, and hollows of 1,000 m2 or more
    o=dict(still_share=float(still[I].mean()));km2=float((I&~still).sum()*C*C/1e6);o['km2']=km2
    cells,at,into=stems(rec,order,A,SMALL);y,x=cells//n,cells%n;zz=w[cells];a=A[cells];wet=still.ravel()[cells];inn=I.ravel()[cells]&~wet&~beside(A,w,cells,n,n,6)
    ln=np.zeros(len(cells));F=[];J=[];hang=[];tang=np.zeros((len(cells),2))
    for s,e,q in zip(at[:-1],at[1:],into):
        X,Y=x[s:e]*C,y[s:e]*C;ln[s:e-1]=np.hypot(np.diff(X),np.diff(Y))
        if e-s>=8:
            sx,sy=smooth(X,5),smooth(Y,5);gx,gy=np.gradient(sx),np.gradient(sy);g=np.maximum(np.hypot(gx,gy),1e-9);tang[s:e,0]=gy/g;tang[s:e,1]=gx/g
        for b,t,h in falls(X,Y,zz[s:e],1.25):
            if inn[s+b] and inn[s+t]:F.append((h,float(a[s+b]),float(y[s+b]*C),float(x[s+b]*C)))
        if q>=0 and A[q]>=4*a[s] and I.ravel()[q] and e-s>75 and not wet[s]:     # a side stream that joins a river with at least four times its catchment
            d=np.r_[0,np.cumsum(ln[s:e])[:-1]];g=np.arange(0,min(d[-1],400.),10.);v=np.interp(g,d,zz[s:e])
            if len(g)>=16:lo,up=(v[5:-10]-v[:-15])/50,(v[15:]-v[5:-10])/100;hang.append(bool(((lo>=.2)&(lo>=2*up)).any()))
    L=lambda m:float(ln[m&inn].sum()/1e3);o['stream_km']=dict(small=L(a>=SMALL),stream=L(a>=STREAM),river=L(a>=RIVER))
    F.sort(reverse=True);G=[]
    for f in F:                                                                                 # water side by side on one face is one fall
        if all(np.hypot(f[2]-g[2],f[3]-g[3])>20 for g in G):G.append(f)
    F=G
    for nm,T in(('small',SMALL),('stream',STREAM)):
        k=max(L(a>=T),1e-9)
        for h in(5,10,30):o[f'falls{h}_{nm}']=sum(f[0]>=h and f[1]>=T for f in F)/k
    o['highest_fall']=max([f[0] for f in F],default=0.);o['falls_list']=sorted(F,reverse=True)[:12]
    o['side_streams']=len(hang);o['hanging']=float(np.mean(hang)) if hang else None     # within 400 m of the junction it drops 10 m or more in 50 m, at least twice as steep as the 100 m above
    # slope of the stream line over 20 m, and steps in it
    sl=np.zeros(len(cells));st=np.zeros(len(cells));wide=np.zeros(len(cells))
    for s,e in zip(at[:-1],at[1:]):
        if e-s<24:continue
        p=zz[s:e];d=np.cumsum(ln[s:e]);d=np.r_[0,d[:-1]];i=np.arange(e-s);u,v=np.minimum(i+5,e-s-1),np.maximum(i-5,0);sl[s:e]=(p[u]-p[v])/np.maximum(d[u]-d[v],1);u,v=np.minimum(i+9,e-s-1),np.maximum(i-9,0);wide[s:e]=(p[u]-p[v])/np.maximum(d[u]-d[v],1);u,v=np.minimum(i+1,e-s-1),np.maximum(i-1,0);st[s:e]=(p[u]-p[v])
    for nm,T in(('stream',STREAM),('river',RIVER)):
        m=(a>=T)&inn;t=max(ln[m].sum(),1e-9)
        for lo,hi,w_ in((-1,.002,'calm'),(.002,.01,'glide'),(.01,.03,'run'),(.03,.1,'rapid'),(.1,.3,'cascade'),(.3,99,'steep')):o[f'{w_}_{nm}']=float(ln[m&(sl>=lo)&(sl<hi)].sum()/t)
        for h in(.5,1.,3.):k=m&(st>=h)&(st/4.>=2*wide);o[f'steps{h:g}_{nm}']=float((np.diff(np.r_[0,k.astype(int)])==1).sum()/(t/1e3))       # so many metres in 4 m, twice the slope of the 40 m around it
    # cross-sections
    k=np.flatnonzero((a>=STREAM)&inn&(np.abs(tang).sum(1)>0))[::3];hs=np.array([1.,2.,5.,10.,20.,30.]);far=100
    if len(k)>20:
        B=across(z,y[k].astype('f8'),x[k].astype('f8'),tang[k,0],tang[k,1],w[cells[k]].astype('f8'),hs,far)*C;wd=B.sum(1);both=B.max(1);big=a[k]>=RIVER
        g20=wd[:,4]<=40;g30=wd[:,5]<=60
        def runs(m,least):                                                                       # stretches along one line at least this long, in metres
            c=0;tot=0.
            for g in np.split(np.arange(len(k)),np.flatnonzero((np.diff(k)!=3))+1):
                q=m[g].astype(int);e=np.flatnonzero(np.diff(np.r_[0,q,0]));
                for u,v in zip(e[::2],e[1::2]):
                    if (v-u)*3*2.4>=least:c+=1;tot+=(v-u)*3*2.4
            return c,tot
        t=max(L(a>=STREAM),1e-9);o['gorge_share']=float(g20.mean());o['gorges_100m']=runs(g20,100)[0]/t;o['deep_gorges_100m']=runs(g30,100)[0]/t
        for nm,m in(('stream',~big),('river',big)):
            if m.sum()>20:o[f'floor_width_{nm}']=float(np.median(wd[m,0]));o[f'width2_{nm}']=float(np.median(wd[m,1]));o[f'width10_{nm}']=float(np.median(wd[m,3]))
        if big.sum()>20:o['wide_floor_share']=float((wd[big,1]>=100).mean())
        v=wd[:,2];med=ndi.median_filter(v,61,mode='nearest');o['narrows']=float((np.diff(np.r_[0,((v<.4*med)&(med<350)).astype(int)])==1).sum()/t)   # five metres up, less than 0.4 of the usual width of the 400 m around it
        o['width_spread']=float(np.median([np.std(np.log(np.maximum(v[i:i+55],2.))) for i in range(0,max(len(v)-55,1),27)]))
    # bends
    bend=[];wind=[]
    for s,e in zip(at[:-1],at[1:]):
        m=a[s:e]>=STREAM;q=int(m.sum())
        if q<60:continue
        X,Y=smooth(x[s:s+q]*C,5),smooth(y[s:s+q]*C,5);d=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))];g=np.arange(0,d[-1],4.);X,Y=np.interp(g,d,X),np.interp(g,d,Y);r=a[s:s+q][np.minimum(np.searchsorted(d,g),q-1)];ok=(X>60)&(X<n*C-60)&(Y>60)&(Y<n*C-60)
        for i in range(0,len(g)-125,62):
            if ok[i:i+125].all():wind.append((496/max(np.hypot(X[i+124]-X[i],Y[i+124]-Y[i]),1.),float(r[i])))
        if len(g)<40:continue
        ang=np.unwrap(np.arctan2(np.gradient(Y),np.gradient(X)));tu=ang[10:]-ang[:-10];c=np.arange(5,len(g)-5)[:len(tu)];i=0
        while i<len(tu):
            if abs(tu[i])>=.6 and abs(tu[i])==np.abs(tu[max(0,i-6):i+7]).max() and ok[c[i]]:bend.append((X[c[i]],Y[c[i]],ang[c[i]],np.sign(tu[i]),float(r[c[i]])));i+=8
            else:i+=1
    o['bends']=len(bend)/max(L(a>=STREAM),1e-9);R=[]
    for X,Y,g,sg,r in bend:                                                                     # mean slope of the bank between 2 and 12 m from the stream line, outside against inside
        q=[]
        for side in(-1,1):
            ny_,nx_=np.cos(g)*side,-np.sin(g)*side;d=np.array([2.,12.]);v=ndi.map_coordinates(z,[(Y+ny_*d)/C,(X+nx_*d)/C],order=1,mode='nearest');q.append((v[1]-v[0])/10)
        inner,outer=(q[1],q[0]) if sg>0 else (q[0],q[1]);R.append((outer,inner))
    o['bank_out_steeper']=float(np.mean([u>1.5*max(v,0) and u>.1 for u,v in R])) if len(R)>=5 else None;o['bank_in_steeper']=float(np.mean([v>1.5*max(u,0) and v>.1 for u,v in R])) if len(R)>=5 else None
    b=[v for v,r in wind if r>=RIVER];o['winding']=float(np.median(b)) if b else None;o['winding_max']=float(max(b)) if b else None;o['winding_reaches']=len(b);o['winding_15']=float(np.mean([v>=1.5 for v in b])) if b else None
    # low ground beside rivers: height above the nearest river cell
    line=np.zeros(n*n,bool);line[cells[a>=RIVER]]=True;line=line.reshape(n,n)
    if line.any() and L(a>=RIVER)>.3:
        D,(iy,ix)=ndi.distance_transform_edt(~line,return_indices=True);rel=z-W[iy,ix];near=(D*C<=150)&I&~still;t=L(a>=RIVER);low=(rel<.7)&near
        lab,k,c=pieces(ndi.binary_fill_holes(low|line)&~(low|line)&near,12,12500);o['river_islands']=len(k)/t                      # 50 m2 to 5 ha of higher ground with channel-level ground all round
        cut=np.zeros((n,n),bool)
        for g in((0,5),(5,0),(4,4),(4,-4)):cut|=np.minimum(np.roll(z,g,(0,1)),np.roll(z,(-g[0],-g[1]),(0,1)))-z>=.3
        lab2,k2,c2=pieces(cut&(rel<1.5)&near&~ndi.binary_dilation(line,iterations=3),25);side=0
        ob=ndi.find_objects(lab2)
        for q in k2:
            p=np.argwhere(lab2[ob[q-1]]==q);ext=np.ptp(p@np.array([[1,0,.7071,.7071],[0,1,.7071,-.7071]]),axis=0).max()*C
            if ext>=50 and c2[q]*C*C/ext<=ext/3:side+=1                                                                                # a strip 0.3 m or more below the ground 10 m to both sides, near river level, 50 m or longer, three times as long as wide, not the river itself
        o['side_channels']=side/t
        gy,gx=np.gradient(ndi.uniform_filter(z,5),C);tilt=np.degrees(np.arctan(np.hypot(gx,gy)));lab,k,c=pieces((rel>=2)&(rel<20)&(tilt<5)&near,125);o['terraces']=len(k)/t;o['terrace_width']=float(c[k].sum()*C*C/(t*1e3))
        o['flood_width']=float(low.sum()*C*C/(t*1e3))
    # small cut channels: lines that gather half a hectare or more and lie half a metre or more below the ground 6 m to both sides
    k=np.flatnonzero((A>=.005)&(rec>=0)&(~still.ravel()));yy,xx=k//n,k%n;r=rec[k];u=np.stack([(r//n-yy),(r%n-xx)],1).astype(float);u/=np.hypot(*u.T)[:,None];cut=np.ones(len(k),bool)
    for g in(-1,1):p,q=np.clip(np.rint(yy+g*u[:,1]*3),0,n-1).astype(int),np.clip(np.rint(xx-g*u[:,0]*3),0,n-1).astype(int);cut&=z[p,q]-z[yy,xx]>=.5
    k_=k
    m=np.zeros(n*n,bool);m[k[cut]]=True;M=ndi.binary_closing(m.reshape(n,n),EIGHT,iterations=3)&(A.reshape(n,n)>=.005);o['cut_km_per_km2']=float((M&I).sum()*C*1.2/1e3/km2)
    lab,k,c=pieces(M&I,10);o['cut_channels_per_km2']=len(k)/km2
    # the same by how steep the land around is (over 100 m), and the share of small stream lines that run in a cut channel
    gy,gx=np.gradient(ndi.uniform_filter(z,50),C);land=np.degrees(np.arctan(np.hypot(gx,gy)));L=np.zeros(n*n,bool);L[k_]=True;L=L.reshape(n,n)&I;cb=m.reshape(n,n)&I
    for nm,lo,hi in(('0',0,6),('6',6,15),('15',15,30),('30',30,90)):
        g=I&(land>=lo)&(land<hi);o['land_'+nm]=float(g.sum()/I.sum())
        if g.sum()*C*C>4e4:o['cut_dens_'+nm]=float((M&g).sum()*C*1.2/1e3/(g.sum()*C*C/1e6));o['cut_share_'+nm]=float((cb&g).sum()/max(1,(L&g).sum()))
    don=np.zeros(n*n,int);q=np.flatnonzero(A>=SMALL);np.add.at(don,rec[q][rec[q]>=0],1);o['junctions_per_km2']=float(((don>=2).reshape(n,n)&I&~still).sum()/km2)
    return (o,dict(z=z,A=A.reshape(n,n),still=still,F=F,line=line)) if detail else o
def ours(p,m=1.):
    sys.path.insert(0,os.environ['COAST_WORK']+'/code');import feat
    z=np.load(p);b=z['box'];xy=z['xy'];h=feat.formed(p);ins=lambda q:(q[:,0]>=b[0])&(q[:,0]<b[2])&(q[:,1]>=b[1])&(q[:,1]<b[3])
    i=np.flatnonzero((z['rec']>=0)&~ins(xy));i=i[ins(xy[z['rec'][i]])];a=z['Q'][i]/RUN/1e6;k=a>=.005;q=xy[i[k]]-b[:2];return h,[(float(v[1]),float(v[0]),float(s)) for v,s in zip(q,a[k])]
def real(i,cell=0.):
    R=os.environ['COAST_WORK']+'/riv/real/';h=np.load(R+'rivers.npy',mmap_mode='r')[i].astype('f4');d=json.load(open(R+'rivers.json'))[i]
    if cell:
        sys.path.insert(0,os.environ['COAST_WORK']+'/code');import feat;h=feat.coarse(h,cell)
    return h,[tuple(q) for q in d['inflow']]
if __name__=='__main__':
    what,out=sys.argv[1:3]
    if what=='real':r=[dict(square=int(a.split(':')[0]),cell=float(a.split(':')[1]),**measure(*real(int(a.split(':')[0]),float(a.split(':')[1])))) for a in sys.argv[3:]];json.dump(r,open(out,'w'))
    else:json.dump(measure(*ours(what)),open(out,'w'),indent=1)
