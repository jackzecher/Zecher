# Field checks at three scales

[Review](README.md) · [Frozen window selection](../terraincheck/PLAN.md) · [B1 reference data](../../validation/reference/benchmark/README.md)

The four B1 areas on New Zealand's South Island provide physical examples of deeply cut mountain ranges, fjords and low plains. They are mainland crops. They do not reproduce the boundary conditions of small islands. The photographs check scale, shape and ambiguity. Only the first has a camera alignment, and that alignment is approximate. No photographs are bundled.

## Over the water toward Rahotu / Mitre Peak

[Pseudopanax, Freshwater Basin, 12 January 2016](https://commons.wikimedia.org/wiki/File:Mitre_Peak_from_Freshwater_Basin_in_Milford_Sound.jpg) shows successive shoulders at different depths, a narrow high point and a steep, irregular flank meeting the water. Haze separates ridges that collapse into a single outline in the projection. Foreground trees hide ground. A silhouette alone cannot tell us which slope continues to which valley or which dark face is a sheer cliff.

![Manual photo skyline and B1 surface under seven camera assumptions](evidence/anchor.webp)

Using [the listed summit location and elevation](https://climbnz.org.nz/nz/si/darrans/llawrenny-mountains/rahotu-mitre-pk), I aimed a pinhole camera by requiring the summit itself to project onto one point I read in the 960 × 640 photo preview. The other 18 hand-read skyline points played no part in aiming. The 60 m surface reproduces the overall rise and descent but misses the apex and the right shoulder. At image column 596 the predicted top is 14 pixels below the manual point. At column 700 the predicted shoulder is **47 pixels above** the manual point. Moving the eye 60 m in each of the four cardinal directions or changing focal length by 5% in either direction and realigning the single point put that shoulder at rows 186–192. The manual point was at 236. These are sensitivity cases, not uncertainty bounds.

[Camera calculation](anchor.py) · [Pose and local high point](evidence/anchor.json) · [All 19 points](evidence/anchor.csv)

* The photo geotag (−44.667556, 167.926389) and summit (−44.632881, 167.856238), latitude first, were treated as NZGD2000 geographic coordinates. PROJ conversion from EPSG 4167 to 2193 gives approximate east/north pairs (1197809.853, 5041443.929) and (1192005.069, 5044946.322) m. Extra decimal places are for reproducing a calculation. They overstate field accuracy.
* Use 10 m camera elevation by assumption, reported peak elevation 1,683 m, and horizontal grid range 6,780 m. The highest sampled DSM point within 100 m of the peak is 1,648 m. The 960-pixel width, EXIF focal length 31.5 mm and [X-Pro1 sensor width 23.6 mm](https://dl.fujifilm-x.com/support/manual/x/fujifilm_xpro1_manual_en.pdf#page=127) imply about 1,281 pixels of focal length assuming an uncropped image. The inferred optical axis points 295.86° clockwise from grid north and 4.00° above horizontal.
* The manual apex was (596,96) measured right and down from the upper left. The projection uses square pixels, zero roll, centered optics, a flat local metric frame and straight rays. [The Milford square](../relief/fields.py) supplies a 384 × 384 DSM, spaced 60 m, with center E 1195308, N 5044261. Use the upper envelope of projected grid edges and NW–SE diagonals with both endpoint depths between 1 and 11 km. Some background and foreground are excluded.
* A mistaken peak identity, approximate geotags, vertical datum, perspective, vegetation, cropping, lens distortion, missed foreground and sampling can each alter this comparison. A silhouette mismatch here cannot be assigned to a particular source. It warns against treating even a measured 60 m height grid as the photographic truth at a sharp crest.

## Down the Clinton Valley

[View from Mackinnon Pass, Gordon Roberts / Department of Conservation, via Te Ara](https://teara.govt.nz/en/photograph/9877/mackinnon-pass) looks along the valley from above. Successive projections of the walls partially hide the floor. Small side cuts interrupt the taller walls. A winding watercourse occupies a fraction of a broad floor. The photo gives a useful check on scale separation. In both versions of 321492, repeated short transverse cuts are easy to pick out above large smooth slopes. Continuity of the intervening valley floor is much harder to demonstrate. The 60 m height grid cannot verify an individual channel. The photographs' view axis, lighting, geology and timing differ from all model cutouts.

## From the sea over the Haast mouth

[West Coast Natural Character assessment, coastal terrestrial unit C14, page 22](https://ttpp.nz/wp-content/uploads/2022/01/NC-Combined-Coastal-TerrestrialONC-HNC-Matrix-2013.pdf#page=22) includes an oblique looking inland across the river mouth toward the bridge, and a view of a low wet strip behind the beach. Branching channels, light bars, a narrow shore barrier and the inland plain occupy different widths. The change in texture at the water's edge is useful context. The simulated lowland controls offer much less evidence for connected channels or sedimentary origin. Smooth topography or flat color cannot establish either. The B1 Haast comparisons are matched to broad lowland relief. They are not registrations to those specific views.

## Data credit

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
