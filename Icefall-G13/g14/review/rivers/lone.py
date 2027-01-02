"""Outline items on real islands by how alone they stand, old rock only. Ours beside them.  lone.py OURS.json"""
import json,sys,os,glob,numpy as np
import wholetab as wt
from volcanic import volcanic
from scipy import ndimage as ndi
S=os.environ['COAST_WORK']+'/riv/whole/';C=S+'near.json';N=json.load(open(C)) if os.path.exists(C) else {}
for d in('g','galone'):
    for f in glob.glob(S+d+'/*.npz'):
        i=os.path.basename(f)[:-4]
        if i in N:continue
        try:a=np.load(f);land,sea=a['land'],a['sea'];r=ndi.distance_transform_edt(~land)*30;k=(r>0)&(r<=3000);N[i]=float((~land&~sea)[k].mean())
        except Exception as e:print(i,repr(e)[:80])
json.dump(N,open(C,'w'));seen=set();R=[]
for r in wt.real('real',0)+wt.real('alone',0):
    if str(r['id']) in seen or str(r['id']) not in N or volcanic(r['lat'],r['lon']):continue
    seen.add(str(r['id']));r['near']=N[str(r['id'])];R.append(r)
K=('shore_km','bays','coves','headlands','points','islets','inlets','lagoons','sea_cliff_30m');o=json.load(open(sys.argv[1]));per=lambda r,k:r[k]*(1 if k in wt.SAME else 159./r['land_km2'])
print('ours'.ljust(44),' '.join('%s %.3g'%(k,per(o,k)) for k in K))
for top in(0,400,600):
    for lo,hi in((0,.03),(.03,.08),(.08,.2),(.2,1.)):
        q=[r for r in R if r['top_m']>=top and lo<=r['near']<hi]
        if len(q)>=4:print('top %d+ m, other land %2.0f to %3.0f%%: %3d islands |'%(top,100*lo,100*hi,len(q)),' '.join('%s %.3g (%.2g to %.3g)'%(k,np.median([per(r,k) for r in q]),*np.percentile([per(r,k) for r in q],[10,90])) for k in K))
print('the lone ones with mountains:');[print('   %.2f %.2f near %.3f km2 %.0f top %.0f shore %.0f bays %d coves %d islets %d'%(r['lat'],r['lon'],r['near'],r['land_km2'],r['top_m'],r['shore_km'],r['bays'],r['coves'],r['islets'])) for r in R if r['near']<.05 and r['top_m']>=400]
