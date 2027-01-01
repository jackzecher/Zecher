# Where G13 relief differs from the reference valleys

**Development diagnostics, January 1, 2027 UTC.** The two islands rise more abruptly near the bottoms of their sampled valleys and reach lower shoulders farther out than three Fiordland mountain windows. Their slopes show *more* short-range relief across the fall line than expected. Adding detail indiscriminately could worsen that difference. These are tests of archived Generation 13 terrain. They make no changes to formation and establish no acceptance pass.

## The regional comparison has a limit

![Unmatched north-up context including both G13 islands, Haast and three Fiordland mountain windows](results/region-315.jpg)

[Reverse the light](results/region-65.jpg) · [Exact coverage](results/context.csv)

On 281115, a wide smooth strip separates the central heights from a narrow southeastern ridge. On 321492, short ribs converge on a pronounced northern spine. Both have broad, gently curved shoreline sectors. The regional crop cuts the east side of 281115. The Fiordland windows include long, deep troughs, subsidiary valleys and steep sides over much of their extent. Haast combines a relatively straight shore and broad flats with distinct isolated hills. Some smooth regions and regular ridges occur in nature. None of these mainland references supplies a target island outline.

**No 19.98 km matched comparison was possible.** The central frames have 40.1% and 27.3% of their area above zero against 72.8–100% on the mainland. Both generated frames miss the existing 55% minimum for matching. These pictures are open-label context. Keep this document, all coordinates, code and these figures away from blind reviewers.

## A test of valley shape

![Six geographic examples with actual cross-valley profiles and no vertical exaggeration](results/examples.jpg)

The two views of each site use different lights. The orange dot marks the right-hand end of each plotted profile. We traced the steeper downhill neighbor among eight directions on a 60 m elevation grid, independently of modeled discharge. We replayed all 3,837 B1 sections across paths draining 1–5 km² and recovered both original 720 m shoulder rises and both inner maxima exactly. A routed low point need not carry a stream.

For profiles with both shoulders at least 60 m above the center at 720 m and the cross section above zero, we measured how much of that mean rise had already occurred at 240 m. Each plot shows the section nearest its field's median fraction. Each median below is computed separately. These are observations from the [exploratory analysis](CONTEXT.md).

| Field | Sections retained / total above 60 m | Median rise at 720 m | Median fraction by 240 m | After thinning, fraction (n) |
|---|---:|---:|---:|---:|
| 281115 | 252 / 419 | 302 m | 36.3% | 34% (16) |
| 321492 | 152 / 242 | 204 m | 40.6% | 43% (10) |
| Milford | 825 / 977 | 420 m | 17.2% | 16% (54) |
| Doubtful | 613 / 780 | 385 m | 27.4% | 28% (52) |
| Clinton | 758 / 1,025 | 479 m | 19.6% | 21% (66) |
| Haast | 89 / 394 | 184 m | 60.3% | 58% (11) |

[Full section evidence](results/sections.csv) includes the >400 m subset. Only one section on 321492 reaches this elevation. Keeping centers at least 1,440 m apart weakens local dependence and leaves few observations. Even then, several can belong to the same basin. Haast shows that faster relative rise is compatible with real terrain in a different setting. No glacial classification, river width, individual ledge, water depth or waterfall follows from these numbers.

## The original hypothesis was wrong

The [frozen diagnostic](PROTOCOL.md) asked whether G13 lacked relief transverse to the broad fall line. Take two points 120 m on either side of a highland cell and measure the absolute difference of their average height from the center. Compute the median across contours' local tangent directions (T), then separately along slope (L). Division comes after taking the medians. Only groups of at least 500 cells enter estimates. The three reference mountains contribute equal weight.

| Smoothed slope | T/L on 281115 | T/L on 321492 | Fiordland median T/L | Haast T/L |
|---|---:|---:|---:|---:|
| 8–20° | 1.36 | 1.37 | 0.74 | 1.06 |
| 20–35° | 1.44 | 1.39 | 0.96 | 1.95 |
| 35–50° | 1.59 | 1.77 | 0.85 | 1.34 |
| 50–70° | Insufficient (17) | Insufficient (117) | 0.58 | Insufficient (15) |

* T alone was 23–49% higher than the Fiordland median in all six supported island/slope groups. L was 56–100% of the reference median. The distinction concerns direction as well as total relief.
* G13's T/L divided by the Fiordland median T/L was 1.44–2.08 at 120 m half-span and 1.45–2.21 at 300 m. The sign persisted with either raster direction group, spatial block medians and a 60 m Gaussian blur, including when applied to controls alone. The steepest smoothed slope band remains unsupported on both models.
* After further **post hoc** reweighting by 5° inclination and 100 m local relief bins, all 18 supported Fiordland comparisons retained higher model T/L at 120 m. These comparisons share data. Haast reverses the direction at 20–35° on both islands. Adding elevation matching reduces common support considerably.
* These results warrant isolating changes to valley widening and downslope profile smoothing in controlled runs that hold the other processes fixed. Real climate, lithology, ice history, relief, canopy and observation differences confound a causal interpretation. There is no basis here for stamping broader valleys into the map or setting a target T/L.

[Field results and signed tails](results/fields.csv) · [Reference ratios](results/ratios.csv) · [Exploratory reweighting and support](results/conditioned.csv) · [Native mesh checks](results/mesh.json)

## What remains open

The blinded trial has 8 anonymous sites at 4.98 km and 16 at 1.02 km, each with two lights and one vote per reviewer. The [packet commitment](results/lock.json) preserves the first draw without its answer key. Its SHA-256 values were reproduced exactly from the private key. [Coordinator instructions](REVIEW.md) cover sealing, independent rating, label leakage, disagreement and geographic replay. **G07 remains unverified here.** No ballot is included in this evidence. At 1.02 km the 17×17 samples cannot certify a river reach. There are no matched ground views or films in this test, no held-out claims and no frequency inference. All original failures stand.

## Replay

From Icefall-G13 with Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0 and DejaVu Sans. Optional native replay uses Numba 0.68.1. All numeric comparisons read the included B1 grids. The large original stage files stay external.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python g14/relief/test_relief.py -v
python g14/relief/directional.py
python g14/relief/regional.py
python g14/relief/valleys.py
python g14/relief/preview.py
# Optional if both stage6.npz files are available
python g14/relief/mesh_check.py --release ../../G13/release
```

Results go under `runs/g14-relief`. Twelve synthetic checks covered planes, ridge and hollow signs, rotations, masking, orientation inversion, vote boundaries and tampering, leakage, weighting, tracing and separation. The native replay used the existing verified G13 projection and matched all 147,456 cells of each archived surface, bed, water and sea mask on both islands. This confirms archive consistency, not physical validity. Numerical diagnostics do not read the lossy previews. [Runtime and hashes](results/run.json) cover observation only. No island was generated or selected in this test.

## Sources and limits

* [B1 source provenance and coordinates](../../validation/reference/benchmark/README.md) and [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM). The 2021 public DSM includes canopy and structures. We used the supplied GLO-30 data averaged to 60 m in NZTM2000. The simulated grid represents a mesh with standing water. Neither product validates the other's fine topography.
* The [New Zealand Department of Conservation](https://www.doc.govt.nz/parks-and-recreation/places-to-go/fiordland/places-to-go/milford-sound-piopiotahi-area/nature-and-history/) documents glacial excavation and hard rock in the Milford region. The [Mackinnon Pass view](https://teara.govt.nz/en/photograph/9877/mackinnon-pass) shows a long valley floor between steep shoulders. A [Milford aerial](https://graymalin.com/products/milford-sound-mountains-queenstown-new-zealand) shows a sinuous river across a low valley floor. [Crooked Arm](https://www.mediastorehouse.com/danita-delimont/crooked-arm-malaspina-reach-doubtful-sound-5778097.html) shows steep vegetated spurs alternating with bends in the waterway. [Haast](https://www.nzgeo.com/stories/spring-in-haast/) shows a low gravel spit along a smooth open shore. Photographs were qualitative checks only, neither registered to specific cells nor reproduced here.
* [Perron, Kirchner and Dietrich](https://doi.org/10.1038/nature08174) examine physical controls on ridge spacing. [Controls on Zero-Order Basin Morphology](https://doi.org/10.1029/2017JF004453) addresses support and directional curvature. [Multi-scale curvature for automated identification of glaciated mountain landscapes](https://pmc.ncbi.nlm.nih.gov/articles/PMC3991310/) motivates checking multiple scales. The symmetric chord and normalized 240 m rise here are project diagnostics, with no calibrated process classifier or literature-derived acceptance bands.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. Changes include reprojection, averaging, clamping, cropping, orientation, interpolation, profile analysis, shading and display compression.
