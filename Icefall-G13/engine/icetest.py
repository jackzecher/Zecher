"""Ice solver against exact solutions: Halfar (1983) spreading dome and Vialov steady profile, plus a banding metric."""
import form,numpy as np; from form import lib,v,d
def go(n,dx,b,M,yrs,dt,H,sea=-1e4,Gd=1.6e-5*1.0,Gs=0.,it=400,capoff=True):
    us=np.zeros((n,n));bk=np.zeros(8);z=np.zeros((n,n)); lib.glacier(n,d(dx),v(b),v(M),v(z),v(z+9.),d(yrs),d(dt),d(sea),d(Gd),d(Gs),d(0.),v(H),v(us),v(bk),it); return us,bk
n=160;dx=250.;x=(np.arange(n)+.5-n/2)*dx;X,Y=np.meshgrid(x,x);R=np.hypot(X,Y);b=np.zeros((n,n))
# Halfar: H=H0 (t0/t)^(1/9) (1-((t0/t)^(1/18) r/R0)^(4/3))^(3/7),  t0=(7/4)^3 R0^4/(18 G H0^7), q=G H^5 S^3 
G=1.6e-5;H0=700.;R0=14000.;t0=(7/4)**3*R0**4/(18*G*H0**7)
def hal(t):
    a=t0/t;return H0*a**(1/9)*np.maximum(0,1-(a**(1/18)*R/R0)**(4/3))**(3/7)
for dt in (2.,8.,20.):
    H=hal(t0).copy();T=4*t0-t0; go(n,dx,b,np.zeros((n,n)),T,dt,H); E=H-hal(4*t0); HAL=abs(E[n//2,n//2]); print('Halfar t0 %.0f y dt %.0f: centre error %.2f m, rms %.2f m, volume error %.2e'%(t0,dt,E[n//2,n//2],np.sqrt((E[R<R0*.9]**2).mean()),H.sum()/hal(t0).sum()-1))
# Vialov: constant accumulation a, margin at L
L=15000.;a=1.5; M=np.where(R<L,a,-300.);H=np.zeros((n,n)); go(n,dx,b,M,3000,10.,H)
Hv=(2**(3/8)*(a/(2*G))**(1/8)*np.sqrt(L))*np.maximum(0,1-(R/L)**(4/3))**(3/8); Hv=(( (8/3)*(a/(2*G))**(1/3)*(3/4)*(L**(4/3)-np.minimum(R,L)**(4/3)) )**(3/8))
E=H-Hv;m=R<.85*L;VIA=(H[n//2,n//2],Hv[n//2,n//2]); print('Vialov radial: centre %.1f vs %.1f m, rms %.2f m'%(H[n//2,n//2],Hv[n//2,n//2],np.sqrt((E[m]**2).mean())))
s=H[n//2,n//2:n//2+50];print('banding (second-difference sign flips / expected 0):',int((np.diff(np.sign(np.diff(np.diff(s))))!=0).sum()))
