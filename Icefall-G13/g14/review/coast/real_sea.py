"""Where the sea is, from the satellite height map (its water is flat at exactly zero), on the survey's grid at 32 m."""
import os,numpy as np,rasterio
from rasterio.transform import from_origin;from rasterio.warp import reproject,Resampling
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1')
R=np.load('prev.npy',allow_pickle=True);b=np.array([r[2] for r in R if np.isnan(r[3]).any()]);x0,y0,x1,y1=b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()
ny,nx=int((y1-y0)/32)+1,int((x1-x0)/32)+1;G=np.full((ny,nx),np.nan,'f4');T=from_origin(x0,y1,32,32)
for la in(45,46,47):
    for lo in(167,168,169):
        n=f'Copernicus_DSM_COG_10_S{la}_00_E{lo}_00_DEM'
        try:
            with rasterio.open(f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif') as s:
                q=np.full(G.shape,np.nan,'f4');reproject(rasterio.band(s,1),q,dst_transform=T,dst_crs='EPSG:2193',resampling=Resampling.nearest,dst_nodata=np.nan);m=np.isfinite(q);G[m]=q[m];print(la,lo,'zero %.3f'%(np.abs(q[m])<.01).mean())
        except rasterio.errors.RasterioIOError as e:print(la,lo,str(e)[:60])
print('covered %.3f'%np.isfinite(G).mean());np.save('glo.npy',G)
