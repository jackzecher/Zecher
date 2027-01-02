"""Gentle ground, rolling foothills and ordinary open shore on whole islands, from their saved 30 m grids (items 5, 167, A05, A07).  gentle.py real OUT.jsonl | gentle.py ours GRID.npz OUT.json
Gentle ground as the project's inventory has it: on 60 m cells, below 200 m and under 8 degrees."""
import sys,os,glob,json,numpy as np
from scipy import ndimage as ndi
S=os.environ['COAST_WORK']+'/riv/whole/';H=30.;E8=np.ones((3,3),bool)
def measure(z,land,lake,sea):
    o={};n=[v//2 for v in z.shape];c=lambda v:v[:n[0]*2,:n[1]*2].reshape(n[0],2,n[1],2).mean((1,3));z6=c(np.where(sea,0,z).astype('f8'));L=c((land&~lake).astype('f8'))>=.5;gy,gx=np.gradient(z6,60.);s=np.degrees(np.arctan(np.hypot(gx,gy)));A=L.sum()*.0036
    g=L&(z6<200)&(s<8);lab,k=ndi.label(g,E8);a=np.bincount(lab.ravel())[1:]*.0036 if k else np.zeros(1);steep=L&(s>=45);near=ndi.binary_dilation(steep,iterations=3)
    o['gentle_share']=float(g.sum()*.0036/A);o['gentle_largest_km2']=float(a.max());o['broad_lowlands']=int((a>=4).sum());o['narrow_plains']=int(((a>=.1)&(a<4)).sum());o['gentle_by_cliff']=float((g&near).sum()/max(g.sum(),1));o['rolling_share']=float((L&(s>=8)&(s<25)).sum()/L.sum());o['land_km2']=float(land.sum()*9e-4);o['top_m']=float(z[land].max())
    shore=land&ndi.binary_dilation(sea,E8);d=ndi.distance_transform_edt(~land)*H<=300;cl=~(ndi.distance_transform_edt(d)*H>300);far=ndi.distance_transform_edt(land)*H>300;op=ndi.distance_transform_edt(~far)*H<=300   # closed and opened outline at 300 m
    bay=(ndi.distance_transform_edt(d)*H>300)&~land;head=land&~op;odd=ndi.binary_dilation(bay|head,iterations=2);hi=ndi.maximum_filter(np.where(sea,0,z),5);o['open_shore']=float((~odd&(hi<15))[shore].mean());o['gentle_shore']=float((hi<15)[shore].mean());return o
def load(f):
    a=np.load(f);z=a['z'].astype('f4')/(10. if a['z'].dtype.kind=='i' else 1.);return z,a['land'] if 'land' in a.files else a['l'],a['lake'] if 'lake' in a.files else a['k'],a['sea'] if 'sea' in a.files else a['s'],a
if __name__=='__main__':
    if sys.argv[1]=='ours':z,l,k,s,_=load(sys.argv[2]);json.dump(measure(z,l,k,s),open(sys.argv[3],'w'),indent=1)
    else:
        out=open(sys.argv[2],'a');part,parts=map(int,sys.argv[3:5]) if len(sys.argv)>4 else (0,1)
        for f in sorted(glob.glob(S+'g/*.npz')+glob.glob(S+'galone/*.npz'))[part::parts]:
            z,l,k,s,a=load(f);r=dict(id=str(a['id']),lat=float(a['lat']),lon=float(a['lon']),**measure(z,l,k,s&~l));out.write(json.dumps(r)+'\n');out.flush()
