"""Slope of low ground on whole real islands, measured as in low_slopes.py and compared with model islands. Nothing here goes into formation.
Needs rasterio and downloads Copernicus GLO-30 tiles into CACHE.   Run:  python real_islands.py G13_ROOT CACHE OUT.json NAME=FOLDER [NAME=FOLDER ...]
Produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
"""
import json, os, sys, urllib.request
from pathlib import Path
import numpy as np

EDGE = (0, 2, 4, 6, 8, 12, 20, 91)
ISLANDS = {   # a point on the island, half width of the window in km, UTM zone. Tiles are the 1 degree cells the window touches.
    'Stewart': (-46.99, 167.85, 50, 32758), 'Auckland': (-50.72, 166.10, 32, 32758), 'Great Barrier': (-36.20, 175.42, 26, 32760), 'Arran': (55.58, -5.24, 20, 32630),
    'Mull': (56.43, -5.95, 34, 32629), 'Skye': (57.27, -6.20, 50, 32629), 'Flinders': (-40.00, 148.05, 42, 32755)}


def tile(lat, lon, cache):
    n = 'Copernicus_DSM_COG_10_%s%02d_00_%s%03d_00_DEM' % ('N' if lat >= 0 else 'S', abs(lat), 'E' if lon >= 0 else 'W', abs(lon)); p = Path(cache) / (n + '.tif')
    if not p.exists():
        try: urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', p)
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            return None   # a tile that is all sea does not exist
    return p


def real(name, cache):
    import rasterio
    from rasterio.warp import reproject, Resampling, transform
    from rasterio.transform import from_origin
    from scipy.ndimage import label
    lat, lon, r, epsg = ISLANDS[name]; (x,), (y,) = transform('EPSG:4326', f'EPSG:{epsg}', [lon], [lat]); n = int(2 * r * 1000 / 60); T = from_origin(x - r * 1000, y + r * 1000, 60, 60); z = np.zeros((n, n), 'f4')
    la, lo = r / 111.2, r / (111.2 * np.cos(np.deg2rad(lat))); used = []
    for i in range(int(np.floor(lat - la)), int(np.floor(lat + la)) + 1):
        for j in range(int(np.floor(lon - lo)), int(np.floor(lon + lo)) + 1):
            p = tile(i, j, cache)
            if p is None: continue
            used.append(p.name); q = np.full((n, n), np.nan, 'f4')
            with rasterio.open(p) as s: reproject(rasterio.band(s, 1), q, dst_transform=T, dst_crs=f'EPSG:{epsg}', dst_nodata=np.nan, resampling=Resampling.average)
            z = np.where(np.isfinite(q), np.maximum(z, q), z)
    lab, _ = label(z > .5, np.ones((3, 3))); c = n // 2; near = lab[c - 8:c + 9, c - 8:c + 9]; k = np.bincount(near[near > 0]).argmax(); return z.astype(float), lab == k, used


def main(root, cache, target, *runs):
    os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(cache).resolve() / 'numba')); Path(cache).mkdir(parents=True, exist_ok=True); sys.path[:0] = [str(Path(root).resolve() / 'validation')]
    from measure import Field, avg, B
    def classes(z, d):
        a = B.angles(np.maximum(z, 0.), 60); d = d & (a >= .05); m = d & (z < 200); c = [float(100 * (m & (a >= u) & (a < v)).sum() / m.sum()) for u, v in zip(EDGE, EDGE[1:])]; p = [q / (v - u) for q, u, v in zip(c, EDGE, EDGE[1:])]
        return dict(land_km2=round(float(d.sum() * .0036), 1), highest=round(float(z[d].max())), low_km2=round(float(m.sum() * .0036), 1), classes=[round(x, 1) for x in c], peak='%d to %d' % EDGE[int(np.argmax(p)):][:2], gentle_share_of_land=round(float(100 * (m & (a < 8)).sum() / d.sum()), 1), median_slope=round(float(np.median(a[d])), 1))
    rep = dict(edges=EDGE, real={}, model={})
    for n in ISLANDS: z, d, used = real(n, cache); rep['real'][n] = dict(classes(z, d), tiles=used); print('%-16s' % n, {k: v for k, v in rep['real'][n].items() if k != 'tiles'}, flush=True)
    M = np.median([v['classes'] for v in rep['real'].values()], 0); rep['middle_of_real'] = [round(float(x), 1) for x in M]; print('middle of real  ', rep['middle_of_real'])
    for g in runs:
        n, path = g.split('=')
        with np.load(Path(path) / 'stage6.npz') as a:
            b, w, land = a['f_bed'], a['l_w'], a['l_ocean'] != 1; lake = land & (a['l_mode'] == 2); f = Field(a['xy'], a['tri']); bed = f(b); wet = f(lake) > .5; z = avg(np.where(wet, f(np.where(lake, w, b)), bed))
        rep['model'][n] = classes(z, (z > 0) & ~wet[65:-64:3, 65:-64:3]); print('%-16s' % n, rep['model'][n], flush=True)
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
