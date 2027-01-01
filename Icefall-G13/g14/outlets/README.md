# The waterline

1 January 2027 • Offline inspection of daily S1 outlet ratings on both original G13 development islands. 
   
![Basin 93173 at day index 54](preview.jpg)

The page contains all 753 [S3 components](../lakes/README.md). Each has its assigned saddle, all surrounding faces including holes, an island locator, the S5 ideal whole-boundary experiment and links to downstream depressions. Switch between reported end head, the least steady head permitting that **same** rate, and the level reached in the [S5 experiment](../lakes/ENERGY.md). There is no S1 inverse for the 75 multi-group and 144 zero-group basins. The water tint clips the displayed triangles to a horizontal plane inside the test section, including any disconnected low corners. It does not extend beyond that section and cannot reconstruct a shoreline when storage falls below spill. It is possible to see water against the boundary even if the real pathway would be blocked. The saddle chart is a partial section, with explicit axes and a clipped upper extent. It does not determine the rating by itself.

The builder reproduces the S5 outputs from archived S1 input. It checks the active spill and the endpoints, lengths and saddle membership of every external edge. It reintegrates clipped volume and area, compares all eligible counts with published S5, and verifies the trial rating. The six curves and readings use little-endian binary64. The browser check decodes all 274,845 basin-days, checks S1 reconstruction and classification on 194,910 eligible single-group records before the day/rate filter, independently counts the 33,554 failures on 39,299 qualifying records, and tests six fixed comparisons in four layouts. [Verified file and browser version](offline.json).

Rebuild [S1](../seasons/), [daily S4 inputs](../lakes/RESPONSE.md) and the [two relief images](../basin/README.md) from the same release before building. Only the locator uses a raster. From Icefall-G13 run

    d=runs/g14-outlets
    mkdir -p "$d"
    python -B g14/outlets/pack.py /path/to/G13/release runs/g14-seasons/primary runs/g14-lakes runs/g14-atlas "$d/maps"
    python -B g14/outlets/build.py "$d/maps" "$d/Icefall-Outlets.html"
    python -B g14/outlets/verify.py "$d"

Use a recent browser with gzip DecompressionStream and a little-endian platform. Playwright Chromium can be supplied via ICE_CHROMIUM. No web access needed for use. The methods link opens GitHub only on request. This is a diagnostic built from fixed terrain, not a regenerated world.
