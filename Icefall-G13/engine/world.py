"""Physical inputs. Everything is a function of position, seed and time only. No terrain target, no feature list."""
import numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc, zoom
W=38400.; C=W/2
class Geology:
    """Transpressional sliver of crystalline continental crust with a stripped sedimentary cover (cf. Fiordland, Puysegur margin)."""
    def __init__(s,seed):
        s.seed=seed; r=np.random.default_rng([seed,7]); s.dx=60.; s.n=640
        y,x=(np.indices((s.n,s.n))+.5)*s.dx
        s.strike=r.uniform(0,np.pi); ca,sa=np.cos(s.strike),np.sin(s.strike)
        def noise(L,an=1.,th=0.):
            n=s.n; a=r.standard_normal((n,n)); kx=np.fft.fftfreq(n,s.dx); KX,KY=np.meshgrid(kx,kx)
            u=np.cos(th)*KX+np.sin(th)*KY; v=-np.sin(th)*KX+np.cos(th)*KY
            f=np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*(np.pi*L)**2*((u*an)**2+v**2))).real; return f/f.std()
        s.noise=noise
        # ---- faults: a master pair plus younger splays, each with a curved trace, dip, length and activity window
        wx,wy=900*noise(3200),900*noise(3200)
        X0,Y0=x+wx+160*noise(900),y+wy+160*noise(900); r2=np.random.default_rng([seed,9])
        def rough(L): q=np.fft.fftfreq(s.n,s.dx); KX,KY=np.meshgrid(q,q); f=np.fft.ifft2(np.fft.fft2(r2.standard_normal((s.n,s.n)))*np.exp(-2*(np.pi*L)**2*(KX**2+KY**2))).real; return f/f.std()
        # Reverse faults do not break the ground along a ruled line. Their traces step and bow over one to two kilometres and the block bends over a zone 100 m to about 1 km wide
        # (Ostler fault zone: Davis and others 2005, Amos and others 2010). Up to trial c5 the break was 70 m wide everywhere and mountain fronts ran straight for 10 km.
        bow=[330*rough(1500)+170*rough(700) for _ in range(4)]; zone=[230*np.exp(.65*rough(2200)) for _ in range(4)]
        # Setting: a block-faulted sliver of continental crust, half range and half lowland, as in northwest Nelson, north Westland and Stewart Island.
        # Old faults were reactivated as reverse faults that bound blocks about 8 km wide, with troughs in front of them that the weight of the blocks presses down
        # (Bishop, Victoria University of Wellington; Stewart Island's one large river lowland fills such a trough). Up to generation 11 three broad overlapping domes raised the whole
        # island at 0.6 to 0.9 mm a year. That made mountains from shore to shore and left no room for plains.
        s.faults=[]; dmg=np.full_like(x,1e9); side=r.choice([-1,1])
        ax,ay=C+r.uniform(-700,700),C+r.uniform(-700,700)
        def frame(cx,cy,a): return (X0-cx)*np.cos(a)+(Y0-cy)*np.sin(a),(-(X0-cx)*np.sin(a)+(Y0-cy)*np.cos(a))*side
        l,d=frame(ax,ay,s.strike+r.uniform(-.2,.2)); lr,dr=r.uniform(9500,12000),r.uniform(8000,10000)
        s.faults.append(dict(u=np.exp(-.5*(((l/lr)**2+(d/dr)**2)**1.6))*r.uniform(.085,.13)*1e-3,t0=-1.1e7,t1=9e6,wane=9e9))   # slow regional rise that keeps the whole block near sea level
        off=r.uniform(-3800,-1200); nb=int(r.integers(2,4)); sp=0.
        for j in range(nb):         # block-bounding reverse faults, the first the strongest
            b=s.strike+r.uniform(-.22,.22); sh=r.uniform(-2600,2600); q=off+sp; cx,cy=ax+sh*ca-q*sa*side,ay+sh*sa+q*ca*side; sp+=r.uniform(6500,9500)
            l,d=frame(cx,cy,b); half=r.uniform(8000,11500) if j==0 else r.uniform(5500,9500); wid=r.uniform(7000,9000); rt=r.uniform(.55,.80) if j==0 else r.uniform(.18,.42)
            taper=np.clip(1-(np.abs(l)/half)**2,0,1)**1.2; d=d+bow[j]; bl=1/(1+np.exp(-np.clip(d/zone[j],-40,40)))
            back=np.clip(1-np.maximum(d,0)/wid,0,1); back=back*back*(3-2*back)*.55+.45*back                     # a block tilts away from its fault
            foot=-.22*np.exp(np.minimum(d,0)/2300.)                                                               # trough loaded by the block
            t0=-r.uniform(7.5,9.5)*1e6 if j==0 else -r.uniform(2.5,7.)*1e6; s.faults.append(dict(u=(bl*back+(1-bl)*foot)*taper*rt*1e-3,t0=t0,t1=9e6,wane=r.uniform(1.6e6,3.2e6)))
            # wane: thrusting fades after 2.2 million years ago, to a quarter or a half of its peak today. A grown island is past the height of its mountain building.
            dmg=np.minimum(dmg,np.where(taper>0,np.abs(d),1e9)/np.maximum(taper,.05))
        for j in range(int(r.integers(3,6))):   # smaller faults inside the blocks, each with its own window of activity
            a=s.strike+r.uniform(-1.05,1.05); cx,cy=ax+r.uniform(-1,1)*6500,ay+r.uniform(-1,1)*6500
            half=r.uniform(2500,6000); depth=r.uniform(1800,4200); l=(X0-cx)*np.cos(a)+(Y0-cy)*np.sin(a); d=(-(X0-cx)*np.sin(a)+(Y0-cy)*np.cos(a))*r.choice([-1,1])
            taper=np.clip(1-(np.abs(l)/half)**2,0,1)**1.4
            hw=(1+np.maximum(d,0)/(depth*.45))*np.exp(-np.maximum(d,0)/(depth*.45)); fw=-.35*np.exp(np.minimum(d,0)/(depth*.45)); bl=1/(1+np.exp(-np.clip(d/60.,-40,40)))
            t0=r.uniform(-8.5,-1.2)*1e6; s.faults.append(dict(u=(bl*hw+(1-bl)*fw)*taper*r.uniform(.03,.13)*1e-3,t0=t0,t1=t0+r.uniform(1.2,4.5)*1e6,wane=9e9))
            dmg=np.minimum(dmg,np.where(taper>0,np.abs(d),1e9)/np.maximum(taper,.05))
        s.sub=-.04e-3
        # ---- rock units
        band=(-(X0-C)*sa+(Y0-C)*ca)/2600+.55*noise(2600)
        s.band=band; r.standard_normal((2,s.n,s.n))   # numbers once used by the old rock fields are still drawn, here and below, so a seed keeps its shelf and cover
        pl=noise(1700,1.8,s.strike); s.pluton=1/(1+np.exp(-(pl-1.15)*9))
        s.damage=np.exp(-(dmg/110.)**2)+.35*np.exp(-(dmg/330.)**2)
        r.standard_normal((5,s.n,s.n)); s.fine(np.random.default_rng([seed,8]))
        re=np.hypot(((x-C)*ca+(y-C)*sa)/1.4,-(x-C)*sa+(y-C)*ca)+1700*noise(4200)
        r.standard_normal((3,s.n,s.n))
        s.z0=-225+75*noise(4200)+25*noise(1500)+5*noise(400)-(2200.-700.*np.tanh((-(x-C)*sa+(y-C)*ca)*side/4200.))*np.clip((re-9800)/8600,0,1)**1.15
        s.cov=np.clip(380+90*noise(4000)+.018*((x-C)*np.cos(s.strike+.4)+(y-C)*np.sin(s.strike+.4)),120,700)
        s.zu=s.z0-s.cov; s.warp=22*noise(1300)
        # Depth-dependent displacement transfer on faults: distributed strain
        # at depth, tapered shallow fault scarps. Same moment at every age.
        from scipy.ndimage import gaussian_filter
        tectonic=np.random.default_rng([seed,202613])
        for flt in s.faults[1:]:
            width=tectonic.uniform(450.,1800.)
            flt['u']=.69*flt['u']+.31*gaussian_filter(flt['u'],width/s.dx)
            flt['wane']*=tectonic.uniform(.85,2.25)
        # Curved foliation in the material frame. Rotates and changes dip with the folds.
        s.azimuth=s.strike+.30*noise(2600)+.13*noise(1100)
        s.dip=np.clip(.70*np.exp(.24*noise(2250)),.38,1.6)
        s.keys=['azimuth','dip','units','pluton','damage','corr','mass','z0','zu','warp','rms']
    def fine(s,r):
        """Rock structure from 40 m to kilometres on a 30 m grid. Contacts, layers and fractures vary at every scale instead of at one or two."""
        n=1280; dx=W/n; q=np.fft.fftfreq(n,dx); KX,KY=np.meshgrid(q,q); ca,sa=np.cos(s.strike),np.sin(s.strike); u=ca*KX+sa*KY; v=-sa*KX+ca*KY
        def noise(L,an=1.):
            f=np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*np.exp(-2*(np.pi*L)**2*((u*an)**2+v**2))).real; return f/f.std()
        up=lambda a:zoom(a,2,order=1,grid_mode=True,mode='nearest')
        band=up(s.band); 
        for L,a in ((1200,.20),(600,.13),(300,.08),(150,.05)): band=band+a*noise(L)          # contacts folded at all scales
        s.units=gf((np.floor(band)%3==1).astype(float),1.5)                                  # paragneiss and schist belts, about 2.6 km
        # Compositional layering. Erodibility goes as strength to the power -2 (Sklar and Dietrich 2001), so a 35 % spread in strength is a spread of about 0.7 in ln K.
        # Bands are drawn out three to one along the foliation, as gneiss layering is, with nearly equal variance at each doubling of thickness.
        S=(800,400,200,100,50); lay=[noise(L,2. if L>300 else 3.) for L in S]; s.mass=np.exp(sum(.32*q for q in lay)); s.mass/=s.mass.mean()
        s.rms=np.clip(np.exp(sum(a*noise(L,2. if L>300 else 3.) for L,a in zip(S,(.11,.11,.11,.10,.09)))),.62,1.6)   # rock-mass friction from joint condition (Selby strength classes)
        # Fracture zones. Lineaments in crystalline basement look alike at all scales: lengths follow a power law, exponent about 1.9, and the pattern is clustered,
        # fractal dimension about 1.5 (Ceccato et al. 2022, Bomlo, Norway). The crushed zone is taken as 1 % of the length. Three sets with scatter, one along the foliation.
        den=np.exp(.7*noise(2500)+.5*noise(1000)+.5*noise(400)); cdf=np.cumsum(den.ravel()); cdf/=cdf[-1]
        a,l0,l1=1.88,250.,12000.; N=4200; U=r.random(N); ln=(l0**(1-a)+U*(l1**(1-a)-l0**(1-a)))**(1/(1-a)); k=np.searchsorted(cdf,r.random(N)); cy,cx=(k//n+r.random(N))*dx,(k%n+r.random(N))*dx
        th=s.strike+np.array([.9,-.65,.05])[r.choice(3,N,p=[.4,.35,.25])]+r.normal(0,.16,N); bend=r.normal(0,.10,N); C_=np.zeros((n,n))
        for x0,y0,L,t,b in zip(cx,cy,ln,th,bend):
            w=.01*L; wd=max(w,24.); h=L/2+2.5*wd; ct,st=np.cos(t),np.sin(t); ex,ey=abs(ct)*L/2+3*wd+abs(b)*L/4,abs(st)*L/2+3*wd+abs(b)*L/4
            i0,i1,j0,j1=max(0,int((y0-ey)/dx)),min(n,int((y0+ey)/dx)+2),max(0,int((x0-ex)/dx)),min(n,int((x0+ex)/dx)+2)
            if i0>=i1 or j0>=j1: continue
            Y=(np.arange(i0,i1)+.5)[:,None]*dx-y0; X=(np.arange(j0,j1)+.5)[None,:]*dx-x0; p=X*ct+Y*st; o=-X*st+Y*ct-b*(p*p/L-L/8)
            C_[i0:i1,j0:j1]=np.maximum(C_[i0:i1,j0:j1],min(1.,w/wd*1.15)*np.exp(-(o/wd)**2)*np.clip(1-(2*p/L)**2,0,1)**.7)
        s.corr=1.5*C_
    def at(s,xy):
        f=lambda a:mc(a,[xy[:,1]*a.shape[0]/W-.5,xy[:,0]*a.shape[0]/W-.5],order=1,mode='nearest')
        g={k:f(getattr(s,k)) for k in s.keys}; g['fu']=[f(q['u']) for q in s.faults]; g['xy']=xy; return g
    TAN=.7
    def layers(s,g,z):
        """Rock strength varies in layers that dip 35 degrees with the foliation, so a face cuts through strong and weak bands on its way down.
        A layer keeps its place in the rock: z is the height of the ground in the rock's own frame. (Until generation 10 the bands stood vertical.)"""
        if '_cos' not in g:g['_cos']=np.cos(g['azimuth'])/g['dip'];g['_sin']=np.sin(g['azimuth'])/g['dip']
        dx=W/s.mass.shape[0]; c=[(g['xy'][:,1]-g['_cos']*z)/dx-.5,(g['xy'][:,0]+g['_sin']*z)/dx-.5]
        for n in ('mass','rms'): g[n]=mc(getattr(s,n),c,order=1,mode='grid-wrap')
    def rate(s,g,t0,t1):
        """Mean uplift rate over an interval"""
        u=np.full(len(g['z0']),s.sub)
        for q,f in zip(s.faults,g['fu']):
            a=max(t0,q['t0']);b=min(t1,q['t1']); 
            if b>a:
                m=.5*(a+b); ramp=max(0.,min(1.,(m-q['t0'])/2e5,(q['t1']-m)/3e5))*np.exp(-max(0.,m+2.2e6)/q['wane']); u+=f*ramp*(b-a)/(t1-t0)
        return u
    def rock(s,g,h,cum):
        """Erodibility relative to massive orthogneiss, cohesion (Pa), cover flag"""
        z=h-cum; s.layers(g,z); b=z<g['zu']+g['warp']
        k=(1+.9*g['units']-.3*g['pluton'])*(1+2.2*g['damage']+1.5*g['corr'])*g['mass']
        c=(1000e3-390e3*g['units']+320e3*g['pluton'])/(1+1.8*g['damage']+.9*g['corr'])/np.sqrt(g['mass'])
        e=z-(g['zu']+g['warp']); # basal sandstone, limestone, mudstone, sandstone
        kc=np.select([e<70,e<165,e<330],[3.2,2.0,8.],4.5); cc=np.select([e<70,e<165,e<330],[120e3,240e3,45e3],90e3)
        # The same joints that set friction set cohesion, and by the 2002 Hoek-Brown formulas cohesion goes as friction to the power 1.7 (disturbed) to 2.3 (undisturbed) for this rock.
        q=g['rms']**2.3; c=c*q; cc=cc*q
        return np.where(b,k,kc*(1+.8*g['damage'])*g['mass']),np.where(b,c,cc/(1+.8*g['damage'])/np.sqrt(g['mass'])),~b
# ---- climate history: sea level (m) and temperature shift. Known shape for the last cycle, orbital synthetic before it.
_t=np.array([0,7,10,14,18,21,30,45,60,65,75,82,90,100,110,122,128,135,140.])*1e3
_s=np.array([0,0,-35,-85,-122,-125,-90,-70,-65,-85,-30,-20,-45,-25,-45,5,3,-90,-125.])
def sealevel(t):
    a=-t
    if a<=140e3: return float(np.interp(a,_t,_s))
    if a<900e3:
        c=(a-140e3)/1e5; k=int(c); f=c-k; amp=[118,95,122,85,120,110,78,100][k%8]
        base=-amp*(1-f/.86)**.8 if f<.86 else -amp*.0-(f-.86)/.14*[95,122,85,120,110,78,100,118][k%8]
        return float(base*.86-14*(1+np.sin(2*np.pi*a/41e3))*.5-9*(1+np.sin(2*np.pi*a/23e3))*.5+5)
    if a>2.7e6: return float(-6+12*np.sin(2*np.pi*a/41e3)+4*np.sin(2*np.pi*a/405e3))
    return float(-34+34*np.sin(2*np.pi*a/41e3)-10*(1+np.sin(2*np.pi*a/96e3)))
def cold(t): return max(0.,-sealevel(t)/125.)
def rot(r,dt,w0,R0):
    """Depth of rotted rock after dt years without erosion. The front slows as the cover above it thickens: dr/dt = w0 exp(-r/R0)."""
    return R0*np.logaddexp(r/R0,np.log(np.maximum(w0*dt/R0,1e-30)))
class Climate:
    """Smith & Barstad (2004) linear orographic precipitation, summed over storm directions.
    One steady wind gave 9 m a year on one side and the 0.45 m floor on the other within 4 km. Real storms arrive from the northwest round to the
    south as fronts pass, so each direction is solved, floored at zero during its own storms and averaged. Rain that needs no mountain comes from
    low subantarctic islands: Stewart 1.57, Campbell 1.40, Auckland 1.10 m a year. Direction weights are an assumption, not a fitted wind rose."""
    ROSE=((-45.,.40),(0.,.25),(45.,.20),(90.,.07),(-100.,.08))
    def __init__(s,U=14.,Pinf=1.35,level=1.):
        s.dx=240.; s.n=160; s.U=U; s.P=Pinf; s.level=level
    def rain(s,h):
        n=s.n;m=2*n; H=np.zeros((m,m)); H[n//2:n//2+n,n//2:n//2+n]=np.maximum(h,0); fh=np.fft.fft2(H); k=2*np.pi*np.fft.fftfreq(m,s.dx); K,L=np.meshgrid(k,k)
        Nm=.0055; Hw=2500.; tc=tf=750.; Cw=.0052; wet=.30*3.156e7/1000; front=.6*s.P; out=np.full((n,n),.4*s.P)
        for a,wt in s.ROSE:
            sg=s.U*(np.cos(np.deg2rad(a))*K+np.sin(np.deg2rad(a))*L); mm2=(Nm**2-sg**2)*(K**2+L**2)/np.where(np.abs(sg)<1e-9,1e-9,sg)**2
            mz=np.where(mm2>=0,np.sign(sg)*np.sqrt(np.abs(mm2))+0j,1j*np.sqrt(np.abs(mm2)))
            p=np.fft.ifft2(Cw*1j*sg*fh/((1-1j*mz*Hw)*(1+1j*sg*tc)*(1+1j*sg*tf))).real[n//2:n//2+n,n//2:n//2+n]
            out+=wt*np.maximum(front+p*wet,0)               # saturated flow about 30 % of the year
        return np.minimum(out,13.)*s.level                  # wettest New Zealand gauges reach 11 to 13 m a year
DDF_SNOW,DDF_ICE=.0045,.0072 # m water per degree-day: Franz Josef measurements, about 4.4-4.6 for snow and 7.2 for ice (Anderson et al. 2006)
def snowfall(P,z,dT):
    from scipy.special import ndtr
    return P*ndtr((1.3-(10.3-.0062*z+dT))/4.6)
def massbalance(P,z,dT,snow=None):
    """Snow goes first at the snow rate, ice only with the warmth left over. Gives a snowline of about 1,450-1,650 m now and 400-600 m at the glacial peak
    for 6-10 m of rain; published for Fiordland: about 1,500 m and 400 m. Before generation 9 everything melted at one ice-like rate (1,830 and 900 m).
    snow: metres a year actually lying there after avalanches, if known."""
    from scipy.special import ndtr
    T=10.3-.0062*z+dT; q=T/5.6; pdd=365*5.6*(q*ndtr(q)+np.exp(-q*q/2)/2.5066)
    b=(P*ndtr((1.3-T)/4.6) if snow is None else snow)-DDF_SNOW*pdd
    return np.where(b>0,b,b*DDF_ICE/DDF_SNOW)/.9
