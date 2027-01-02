"""Known shapes through the counter: a valley with one 12 m fall and one 4 m fall, a winding river, a gorge, a river island, a hanging side stream."""
import numpy as np,riverfeat as R
n=1920;y,x=np.mgrid[0:n,0:n].astype('f8');g=np.random.default_rng(1)
def valley(xc,floor,slope,wall,step=(),dip=1e-3):
    """River running towards row 0 along the line xc(y)."""
    b=slope*y[:,0]+50
    for at,h in step:b=b+h*(y[:,0]>=at)
    d=np.abs(x-xc(y[:,0])[:,None]);return b[:,None]+np.maximum(0,d-floor)*wall+d*dip
def show(o,ks):return {k:(round(o[k],2) if isinstance(o[k],float) else o[k]) for k in ks}
inflow=[(n-1.,960.,5.)]
a=R.measure(valley(lambda s:0*s+960.,8,.01,.3,((600,12.),(1200,4.))),inflow);km=a['stream_km']['stream'];print('two falls',show(a,['falls5_stream','falls10_stream','steps3_river','highest_fall','winding','floor_width_river']),'river km %.2f'%km)
assert abs(a['highest_fall']-12)<1 and round(a['falls10_stream']*km)==1 and round(a['steps3_river']*a['stream_km']['river'])==2 and a['winding']<1.02
w=valley(lambda s:960+60*np.sin(2*np.pi*s/300),8,.005,.05);b=R.measure(w,inflow);g_=np.arange(0,300,.1);true=np.hypot(np.diff(g_),np.diff(60*np.sin(2*np.pi*g_/300))).sum()/300;print('winding',show(b,['winding','winding_max','bends','falls5_stream']),'true %.2f'%true);assert abs(b['winding']-true)<.12 and b['falls5_stream']==0
c=R.measure(valley(lambda s:0*s+960.,6,.01,1.5),inflow);print('gorge',show(c,['gorge_share','gorges_100m','deep_gorges_100m','width10_river']));assert c['gorge_share']>.95 and abs(c['width10_river']-(12+2*10/1.5))<6
h=valley(lambda s:0*s+960.,40,.003,.2);h[(np.abs(x-975)<12)&(np.abs(y-900)<40)]+=1.5;h[(np.abs(x-935)<4)&(np.abs(y-500)<60)]-=.8;d=R.measure(h,inflow);print('island',show(d,['river_islands','side_channels','terraces']));assert round(d['river_islands']*d['stream_km']['river'])==1 and round(d['side_channels']*d['stream_km']['river'])==2          # the cut one, and the one behind the island
e=valley(lambda s:0*s+960.,10,.01,.8,dip=.03);side=np.where(x<930,np.minimum(e,(50+.01*960)+35+.12*(930-x)+np.abs(y-960)*.5),e);f=R.measure(side,inflow+[(960.,0.,.6)]);print('hanging side stream',show(f,['side_streams','hanging','falls10_small','highest_fall']));assert f['side_streams']>=1 and f['hanging']>0
print('all shapes counted as built')
