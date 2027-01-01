"""Download references to a disposable cache and prepare equal-resolution windows.

Requires GDAL CLI with LERC support, numpy and Pillow. Never imported by formation.
"""
from pathlib import Path
import hashlib,json,subprocess,urllib.request,shutil,time,concurrent.futures
from PIL import Image
import numpy as np

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'cache'
LINZ='CB08_10000_0104'
NZURL='https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/'
TILES=[(44,168),(44,169),(45,167),(45,168),(46,166),(46,167)]
# Prospective test coordinates in EPSG:2193, nearest metre. These are new centers.
CENTERS={'Milford':[1195308,5044261,45], 'Doubtful':[1137292,4957998,46],
         'Clinton':[1190394,5016277,45], 'Haast':[1281459,5133809,44]}

def glo(lat,lon):
    return f'Copernicus_DSM_COG_10_S{lat}_00_E{lon}_00_DEM'
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def fetch(item):
    path,url=item
    if not path.exists():
        for k in range(3):
            try:
                copy=path.with_suffix('.part')
                with urllib.request.urlopen(url,timeout=90) as src, open(copy,'wb') as dst:
                    shutil.copyfileobj(src,dst)
                copy.replace(path)
                break
            except Exception:
                if k==2: raise
                time.sleep(2)
    return path.name,{'url':url,'bytes':path.stat().st_size,'sha256':sha(path)}
def run(*cmd):
    subprocess.run(list(map(str,cmd)),check=True)
def raster(path):
    with Image.open(path) as im: return np.array(im,dtype=np.float32)
def tile_squares():
    """Yield square coordinates x,y and 600² raw elevation, native 1 m grid."""
    tile=CACHE/(LINZ+'.tiff')
    out=CACHE/'square.tif'
    for y in range(300,7200-599,1050):
        for x in range(100,4800-599,850):
            run('gdal_translate','-q','-srcwin',x,y,600,600,'-of','GTiff','-co','COMPRESS=NONE',tile,out)
            z=raster(out)
            z[z==-9999]=np.nan
            yield x,y,z
def main():
    CACHE.mkdir(exist_ok=True)
    urls={CACHE/(glo(*p)+'.tif'):f'https://copernicus-dem-30m.s3.amazonaws.com/{glo(*p)}/{glo(*p)}.tif' for p in TILES}
    urls[CACHE/(LINZ+'.tiff')]=NZURL+LINZ+'.tiff'
    urls[CACHE/'cb.json']=NZURL+LINZ+'.json'
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        originals=dict(pool.map(fetch,urls.items()))
    stac=json.loads((CACHE/'cb.json').read_text())
    assert stac['assets']['visual']['file:checksum']=='1220'+originals[LINZ+'.tiff']['sha256']
    manifest=ROOT/'originals.json'
    if manifest.exists():
        assert json.loads(manifest.read_text())==originals, 'Source version changed. Check provenance before proceeding.'
    else:
        manifest.write_text(json.dumps(originals,indent=2)+'\n')
    windows={}
    for lat in sorted(set(p[0] for p in TILES)):
        run('gdalbuildvrt','-q','-overwrite',CACHE/f'{lat}.vrt',*[CACHE/(glo(*p)+'.tif') for p in TILES if p[0]==lat])
    for label,(x,y,lat) in CENTERS.items():
        out=CACHE/(label+'.tif')
        run('gdalwarp','-q','-overwrite','-et',0,'-t_srs','EPSG:2193','-te',x-11520,y-11520,x+11520,y+11520,
            '-ts',384,384,'-r','average','-ovr','NONE','-dstnodata',-9999,'-ot','Float32',CACHE/f'{lat}.vrt',out)
        z=raster(out)
        assert z.shape==(384,384) and z.min()>-9999 and np.isfinite(z).all()
        windows[label]=np.maximum(0,z)
    np.savez_compressed(ROOT/'controls.npz',**windows)
    print('Wrote',ROOT/'controls.npz')
if __name__=='__main__': main()
