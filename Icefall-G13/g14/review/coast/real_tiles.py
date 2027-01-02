"""Coarse look at every 1 m tile of the Southland survey, from its small built-in previews, to find the coast.
Run this, real_sea.py and real_pick.py in COAST_WORK/real. coll.json is the collection.json beside the tiles (address U below)."""
import json,os,numpy as np,rasterio
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tiff')
U='https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/'
n=[l['href'][2:-5] for l in json.load(open('coll.json'))['links'] if l['rel']=='item']
def go(t):
    try:
        with rasterio.open('/vsicurl/'+U+t+'.tiff') as s:
            ov=s.overviews(1);k=[o for o in ov if o<=16][-1];a=s.read(1,out_shape=(s.height//k,s.width//k)).astype('f4');a[a==s.nodata]=np.nan;return t,k,s.bounds[:],a,ov
    except Exception as e:return t,None,str(e)[:90],None,None
with ThreadPoolExecutor(16) as p:R=list(p.map(go,n))
bad=[r for r in R if r[1] is None];print('tiles',len(R),'failed',len(bad),bad[:2]);R=[r for r in R if r[1]]
print('preview step',{r[1] for r in R},'shape',R[0][3].shape,'levels',R[0][4]);np.save('prev.npy',np.array([(r[0],r[1],r[2],r[3]) for r in R],dtype=object),allow_pickle=True)
low=[r for r in R if np.isnan(r[3]).any()];print('tiles with gaps',len(low),'| lowest values',sorted(float(np.nanmin(r[3])) for r in R)[:6],'| share of cells within 0.3 m of zero',np.mean([np.nanmean(np.abs(r[3])<.3) for r in low]).round(3))
