"""A falsification test on the exported surface. Never modifies the map.
The simplified horizontal-launch envelope is deliberately favourable to free
flight. No positive result here establishes an actual separated jet.
Usage: python controls/falls.py page.html 281115 release/281115/stage6.npz out.json out/controls/281115.bin
"""
from pathlib import Path
import sys,numpy as np,json
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'engine'),str(root/'validation'),str(root/'connected')]
G=9.80665

def hit(grid,dx,x,y,vx,vy):
    """First intersection with a bilinear raster. No extrapolation over missing cells.
    Split at every grid crossing. On each interval, clearance is quadratic. Check
    for a dip inside the interval even when both ends are positive."""
    n=len(grid)
    if not (0<=x<n-1 and 0<=y<n-1):return
    vx/=dx;vy/=dx
    def knots(u,v):
        if abs(v)<1.e-12:return np.array([np.inf])
        return (np.arange(int(np.floor(u))+1,n)-u)/v if v>0 else (np.arange(int(np.ceil(u))-1,-1,-1)-u)/v
    tx,ty=knots(x,vx),knots(y,vy)
    if not len(tx) or not len(ty):return
    maxt=min(tx[-1],ty[-1],np.sqrt(2*2050/G))
    if maxt<=0:return
    t=np.unique(np.r_[0,tx[tx<maxt],ty[ty<maxt],maxt])
    def surf(t):
        i=x+vx*t;j=y+vy*t
        a=np.clip(np.floor(i).astype(int),0,n-2);b=np.clip(np.floor(j).astype(int),0,n-2)
        return (1-j+b)*((1-i+a)*grid[b,a]+(i-a)*grid[b,a+1])+(j-b)*((1-i+a)*grid[b+1,a]+(i-a)*grid[b+1,a+1])
    z=surf(t); start=z[0]
    assert np.all(np.isfinite(z)) and np.all(np.isfinite(surf((t[1:]+t[:-1])*.5)))
    clear=start-.5*G*t**2-z; mid=(t[:-1]+t[1:])*.5
    c=clear[:-1]; a=2*(clear[1:]+c-2*(start-.5*G*mid**2-surf(mid))); b=clear[1:]-c-a
    if b[0]<0 or (b[0]==0 and a[0]<=0):return
    # First positive root inside any crossed cell, allowing a double root at tangency.
    with np.errstate(invalid='ignore',divide='ignore'):
        disc=b*b-4*a*c
        r=np.where(b>0,(-b-np.sqrt(disc))/(2*a),2*c/(-b+np.sqrt(disc)))
        r=np.where((a==0)&(b<0),-c/b,r)
    good=np.flatnonzero((r>1e-12)&(r<=1+1e-10))
    if not len(good):return
    i=good[0];dt=t[i]+r[i]*(t[i+1]-t[i])
    return float(start),float(dt),float(.5*G*dt*dt)
def screen(z,depth,dx,launchpoints,x,y):
    off=(len(z)-1)/2
    flights=[]
    for u,v,d,q,w,s,h,bank,speed in launchpoints:
        ix=(u-x)/dx+off;iy=(v-y)/dx+off
        if not (0<=ix<len(z)-1 and 0<=iy<len(z)-1):continue
        i,j=int(ix),int(iy); a=ix-i;b=iy-j
        dep=(1-b)*((1-a)*depth[j,i]+a*depth[j,i+1])+b*((1-a)*depth[j+1,i]+a*depth[j+1,i+1])
        assert np.isfinite(dep)
        if dep<=.001: continue
        result=hit(z,dx,ix,iy,*(d*speed))
        if not result:continue
        top,t,height=result
        end=np.array([u,v])+d*speed*t
        flights.append(dict(release=[float(u),float(v),top],impact=[float(end[0]),float(end[1]),top-height],height=height,velocity=float(speed),mean_q=float(q),normal_depth=float(h),bank_width=float(w),approach_slope=float(s),flight_s=t))
    return sorted(flights,key=lambda f:-f['height'])
def match(f,events):
    if not f or not events:return None,False
    e=min(events,key=lambda e:np.linalg.norm(np.subtract(f['release'],e['release'])))
    for k in ('release','impact'):
        d=np.subtract(f[k],e[k])
        if np.hypot(*d[:2])>5 or abs(d[2])>2:return e,False
    return e,abs(f['height']-e['height'])<=.10*f['height']
def main(page,seed,path,out,flow_file=None):
    import export
    from load_state import state
    from paths import Reader
    I=state(path); I.last['H']=np.where(I.last['H']>5,I.last['H'],0.); export.window(I)
    (X,Y,Z,W,Q),R=export.rivers(I); X=X.astype(float)-I.ox;Y=Y.astype(float)-I.oy;C=[]
    for a,b,_ in R:
        if b-a<2: continue
        s=np.r_[0,np.cumsum(np.hypot(np.diff(X[a:b]),np.diff(Y[a:b])))]; z=Z[a:b]
        drop=z-np.interp(s+40,s,z)
        # Every eligible knot, not just one maximum per chain.
        for k in np.flatnonzero((Q[a:b]>=.03)&(drop>8)):
            C.append((float(drop[k]),a,b,a+int(k)))
    bank,normal=I.sections
    wet=4/3*W*np.sqrt(normal/bank)*normal
    if flow_file:
        from convey import unpack
        hd,_,A=unpack(Path(flow_file))
        if not np.array_equal(A['rq'],Q) or not np.array_equal(A['rz'],Z) or not np.allclose(A['rx'],X,rtol=0,atol=.002):
            raise ValueError('observer state and viewer inputs differ')
        wet=A['area']
        offsets=A['ctlOffset'].astype(int)
        def velocity(i,t):
            j=offsets[i];n=offsets[i+1]-j
            k=min(int(t*n),n-1);f=t*n-k
            return float(Q[i]/((1-f)*A['ctlArea'][j+k]+f*A['ctlArea'][j+k+1]))

    if not np.all(np.isfinite(wet)&(wet>0)):raise ValueError('invalid section')
    C.sort(reverse=True);P=[]
    for drop,a,b,i in C:
        x,y=X[i],Y[i]
        if not 120<x<25480 or not 120<y<25480:continue
        if any(np.hypot(x-r[0],y-r[1])<=150 for r in P):continue
        if len(P)>=12 and drop<30:break
        P.append((x,y,drop,a,b,i))
    data=Reader(page,seed);outrows=[]
    for n,(x,y,drop,a,b,k) in enumerate(P):
        launches=[]
        for i in range(max(a,k-4),min(b-1,k+8)):
            if Q[i]<.03:continue
            d=np.array([X[i+1]-X[i],Y[i+1]-Y[i]]); L=np.linalg.norm(d)
            if L<.1:continue
            j=max(a,i-2)
            if i==j:continue
            s=(Z[j]-Z[i])/max(.1,np.hypot(X[i]-X[j],Y[i]-Y[j]))
            if s<=0:continue
            for t in np.arange(0,L,.5)/L:
                at=lambda v:float(v[i]+t*(v[i+1]-v[i]))
                launches.append((X[i]+t*d[0],Y[i]+t*d[1],d/L,float(Q[i]),2*at(W),float(s),at(normal),at(bank),velocity(i,t)))
        rec=dict(velocity_model='longitudinal sections' if flow_file else 'unobstructed parabola',rank=n+1,x=x,y=y,z=float(Z[k]),flow_m3s=float(Q[k]),width_m=float(2*W[k]),drop_over_40m=drop)
        first=None;stable=True; heights=[]
        for dx in ((1.,.5,.25) if drop>=25 else (1.,.5)):
            top,dep=data.survey(x,y,dx,launches)
            flights=screen(top,dep,dx,launches,x,y)
            if dx==1.: first=ev=flights[0] if flights else None
            else:ev,ok=match(first,flights);stable=stable and ok
            rec[f'free_fall_m_at_{dx}m']=ev['height'] if ev else None
            rec[f'event_{dx}m']=ev;heights.append(ev['height'] if ev else 0)
            rec[f'independent_max_{dx}m']=flights[0]['height'] if flights else None
        rec['agreement']=bool(stable)
        rec['verdict_30m']='geometry agrees' if min(heights)>=30 and stable else ('unverified' if max(heights)>=30 else 'below 30 m')
        outrows.append(rec)
        print(seed,n+1,'drop',round(drop,2),'flight',np.round(heights,2),rec['verdict_30m'],flush=True)
    data.close(); Path(out).write_text(json.dumps(outrows,indent=2,allow_nan=False))
if __name__=='__main__': main(*sys.argv[1:])
