# Icefall G13 · Evidence index

184 requirements per snapshot. The 176 geographic entries and eight direct inspection scales retain their identifiers in SPEC.md.

**Every item remains unverified.** Observations describe individual snapshots. Capability needs integrated causal evidence. Population rates need independent runs and matched controls. Direct inspection scales need linked visual and repeatability evidence.

## Coverage by evidence type

| Snapshot | Observed | Proxy | Zero | Missing | Other gaps | Verified |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 281115 · stage6 | 15 | 69 | 0 | 1 | 99 | 0 |
| 321492 · stage6 | 15 | 69 | 0 | 1 | 99 | 0 |

Observed means a direct measurement of the stated quantity. Proxy marks an indirect indication. Zero refers only to a scoped search. Missing includes unavailable inputs or invalid samples. Other gaps include absent detectors, unresolved mechanisms, display-only details and unrecorded inspections.

The full CSV also preserves each evaluation rule, input identity, physical time and status. Native observations use the stored flow mesh and unfiltered lake components. Unless otherwise stated, raster observations cover the central 25.6 km square at 20 m. The 60 m screens use the central 23.04 km. Coarse states are interpolated for these diagnostics. Interpolation cannot recover finer landforms.

A negative year indicates an intermediate simulation snapshot. The series is developmental. Repeated snapshots of one seed do not add independent evidence.

**281115 · stage6** · physical year 0.0 · native pitch 20.0 m · precipitation scale 1.0 · G13-observer-2

**321492 · stage6** · physical year 0.0 · native pitch 20.0 m · precipitation scale 1.0 · G13-observer-2

## Reading the topography measurements

Use `inventory-sites.csv` to revisit the measurements. Horizontal coordinates are metres east and north of map centre. Heights are relative to sea level at the snapshot time. Blank entries are undefined or inapplicable.

The 60 m summit tree follows the highest point in each connected region as the elevation threshold descends. At a merge, the lower summit’s prominence equals its elevation minus the joining level. Separate islands use sea level. Edge-censored maxima are excluded. The legacy count uses a smoothed 20 m raster.

Basin labels come from routed ocean outlets on the native mesh. Each 60 m cell takes the outlet of the largest-weight interpolation node at its centre. The divide graph joins shared cell edges above 300 m. The two-sweep path approaches the graph diameter and may underestimate it in loops.

The main stem follows the largest upstream drainage area from each outlet draining ≥1 km². Stations are spaced 120 m along ordinary reaches above 0.05 m³/s, omitting the first and last 180 m of each reach. Profiles are perpendicular to the 360 m chord, rejecting chords under 120 m. Left and right face upstream. Overlapping stations are correlated.

The 20 m interpolated bed profiles extend 720 m on either side. W30 and W100 are the distances between the first bank crossings at 30 m and 100 m above the centre. Missing crossings censor the width, so open valleys are underrepresented. Historical ice thickness is sampled at the centre only. Width distributions are descriptive and unmatched for drainage area, relief or geology. The separate D8 junction sample follows the original 60 m screen.

For steep faces, a ray runs in one of eight grid directions through adjacent dry cells over 50° with less than 10 cm of loose cover, excluding mapped lakes and ice thicker than 5 m. Every step must descend more steeply than 50°. A parallel span of zero means that a width was unresolved.


## Island and regions

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 1 | Irregular, asymmetric outline | **OBSERVED** Radial extent 5.61–9.94 km, coefficient of variation 0.130 in 72 sectors. | **OBSERVED** Radial extent 4.05–9.32 km, coefficient of variation 0.252 in 72 sectors. |
| 2 | Dominant range and secondary branches | **PROXY** 52.92 km of mapped divides between ≥1 km² outlet basins above 300 m. 22 branch vertices in 3 components. A dominant mountain range is unconfirmed. | **PROXY** 50.94 km of mapped divides between ≥1 km² outlet basins above 300 m. 20 branch vertices in 6 components. A dominant mountain range is unconfirmed. |
| 3 | Mountain groups separated by valleys | **PROXY** 7 subordinate summits over 300 m with ≥150 m prominence. Linking col p10/50/90 344/627/804 m. Merge-tree groups need valley inspection. | **PROXY** 2 subordinate summits over 300 m with ≥150 m prominence. Linking col p10/50/90 752/770/788 m. Merge-tree groups need valley inspection. |
| 4 | Prominent peaks at different heights | **PROXY** 8 local peaks above 300 m with at least 150 m prominence on the smoothed grid. Highest 1459.8 m. 60 m, eight neighbors, sea base. 8 summits above 300 m with ≥150 m prominence. Height p10/50/90 683/871/1222 m. 0 edge-censored maxima excluded. Equal heights use row-major order. | **PROXY** 3 local peaks above 300 m with at least 150 m prominence on the smoothed grid. Highest 1422.4 m. 60 m, eight neighbors, sea base. 3 summits above 300 m with ≥150 m prominence. Height p10/50/90 1047/1365/1414 m. 0 edge-censored maxima excluded. Equal heights use row-major order. |
| 5 | Broad lowlands and narrow coastal plains | **OBSERVED** 55.524 km² of gentle land at 20 m. Largest connected patch 47.513 km². | **OBSERVED** 32.056 km² of gentle land at 20 m. Largest connected patch 25.142 km². |
| 6 | Regional terrain contrasts | **OBSERVED** Precipitation p5–p95 across above-water cells 1.96–6.93 m/yr. Native water stress p5–p95 0.000–0.553. | **OBSERVED** Precipitation p5–p95 across above-water cells 1.78–6.35 m/yr. Native water stress p5–p95 0.000–0.553. |
| 7 | Ranges reaching the ocean | **PROXY** 11.00% of coastal cells within a 51-cell square of terrain over 300 m. | **PROXY** 4.51% of coastal cells within a 51-cell square of terrain over 300 m. |
| 8 | Peninsulas, offshore islands and exposed reefs | **PROXY** 1 secondary land components over four 20 m cells. Reef and peninsula types unresolved. | **PROXY** 1 secondary land components over four 20 m cells. Reef and peninsula types unresolved. |
| 9 | Deep inlets and sheltered bays | **PROXY** 8 coastal indentations over 0.1 km² in a morphological closing. Shelter not established. | **PROXY** 4 coastal indentations over 0.1 km² in a morphological closing. Shelter not established. |
| 10 | Distinct drainage basins | **OBSERVED** 24 sea outlets draining >1 km². Largest observed outlet area 34.546 km². | **OBSERVED** 23 sea outlets draining >1 km². Largest observed outlet area 9.021 km². |
| 11 | Wet and dry regions with different drainage density | **OBSERVED** Flow above 0.05 m³/s, 0.963 km/km² wettest node quartile and 0.402 driest, using mesh area. | **OBSERVED** Flow above 0.05 m³/s, 0.787 km/km² wettest node quartile and 0.459 driest, using mesh area. |
| 12 | Large areas without significant rivers | **PROXY** 64.386 km² more than 1.5 km from rasterized river links above 0.5 m³/s. | **PROXY** 53.532 km² more than 1.5 km from rasterized river links above 0.5 m³/s. |

## Mountains, slopes and ice

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 13 | Jagged peaks | **PROXY** 4/8 such summits are dry with <10 cm sediment and ≥250 m local relief in 11×11 cells. Fracture and crest detail unresolved. | **PROXY** 2/3 such summits are dry with <10 cm sediment and ≥250 m local relief in 11×11 cells. Fracture and crest detail unresolved. |
| 14 | Long continuous ridgelines | **PROXY** Longest two-sweep path on 60 m basin boundaries 18.66 km. Grid stair-stepping inflates path length. Summit continuity unverified. | **PROXY** Longest two-sweep path on 60 m basin boundaries 18.48 km. Grid stair-stepping inflates path length. Summit continuity unverified. |
| 15 | Knife-edge ridges | **PROXY** 0 of 304 interior samples on the longest divide descend ≥120 m on both sides in 120 m. Subcell crest width unresolved. | **PROXY** 0 of 303 interior samples on the longest divide descend ≥120 m on both sides in 120 m. Subcell crest width unresolved. |
| 16 | Passes and saddles | **PROXY** 5/7 summit merges with opposing 60 m descents at 300 m radius. Crossing into distinct valleys needs inspection. | **PROXY** 2/2 summit merges with opposing 60 m descents at 300 m radius. Crossing into distinct valleys needs inspection. |
| 17 | Broad mountain shoulders | **PROXY** 0.230 km² of dry upland >300 m sloping <15° within 600 m of and 60–240 m below nearest prominent summit. Largest patch 0.068 km². Continuity unverified. | **PROXY** 0.025 km² of dry upland >300 m sloping <15° within 600 m of and 60–240 m below nearest prominent summit. Largest patch 0.011 km². Continuity unverified. |
| 18 | Bowl-shaped depressions | **PROXY** 3 ice-covered-in-past floor candidates over 0.02 km² at >500 m below ≥250 m local relief. Bowl geometry unverified. 28 connected dry candidate hollows with slope <20° and ≥100 m rise at ≥12/16 bearings 720 m away. Largest patch 0.194 km². Outlets untested. | **PROXY** 0 ice-covered-in-past floor candidates over 0.02 km² at >500 m below ≥250 m local relief. Bowl geometry unverified. 9 connected dry candidate hollows with slope <20° and ≥100 m rise at ≥12/16 bearings 720 m away. Largest patch 0.248 km². Outlets untested. |
| 19 | Steep escarpments | **OBSERVED** 5.994 km² steeper than 50° at 20 m sampling. | **OBSERVED** 6.732 km² steeper than 50° at 20 m sampling. |
| 20 | Massive uninterrupted cliff faces | **PROXY** 117 connected steep patches exceed 100 m relief. Patch extent alone does not establish face continuity. Largest eight-direction straight drop with every segment >50°, both endpoints dry and sediment <10 cm, 469.5 m. Span of adjoining parallel >100 m rays with start levels within 40 m of tallest 28.3 m. | **PROXY** 68 connected steep patches exceed 100 m relief. Patch extent alone does not establish face continuity. Largest eight-direction straight drop with every segment >50°, both endpoints dry and sediment <10 cm, 649.3 m. Span of adjoining parallel >100 m rays with start levels within 40 m of tallest 28.3 m. |
| 21 | Exposed bands of different rock | **PROXY** 0.02% of dry land has the sedimentary cover unit and under 10 cm loose material. Exposed bands unverified. | **PROXY** 0.00% of dry land has the sedimentary cover unit and under 10 cm loose material. Exposed bands unverified. |
| 22 | Isolated pinnacles | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 23 | Sloping plateaus with abrupt margins | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 24 | Avalanche chutes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 25 | Landslide scars | **PROXY** 0.0864 km² of mesh scar-age field under 500 yr. | **PROXY** 0.0048 km² of mesh scar-age field under 500 yr. |
| 26 | Debris fields below cliffs | **PROXY** 0.7472 km² with cover over 3 m and slope >25°. Provenance unverified. | **PROXY** 0.6060 km² with cover over 3 m and slope >25°. Provenance unverified. |
| 27 | Seasonal and permanent snowfields | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 28 | Glaciers extending down selected valleys | **PROXY** 0.048 km² with more than 5 m ice at this time. 3 patches, largest underlying relief 226.9 m. Ice motion, budget and valley context unverified. | **PROXY** 0.008 km² with more than 5 m ice at this time. 3 patches, largest underlying relief 43.8 m. Ice motion, budget and valley context unverified. |

## Valley forms

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 29 | Broad U-shaped glacial valleys | **PROXY** 1.136 km² gently sloping with peak ice >100 m. Shape classification unverified. Peak ice >100 m n=52, W100 253/414/702 m, W30/W100 0.27/0.43/0.54. Peak ≤5 m n=30, W100 404/656/910 m, W30/W100 0.26/0.42/0.52. Width p10/50/90. U shape and carving history unverified. | **PROXY** 0.304 km² gently sloping with peak ice >100 m. Shape classification unverified. Peak ice >100 m n=28, W100 224/482/645 m, W30/W100 0.42/0.51/0.58. Peak ≤5 m n=17, W100 379/1055/1185 m, W30/W100 0.30/0.42/0.53. Width p10/50/90. U shape and carving history unverified. |
| 30 | Narrow V-shaped river valleys | **PROXY** Paired bank crossings at 30/100 m above bed. All n=113, W100 264/490/860 m, W30/W100 0.25/0.43/0.53. Narrowing alone cannot establish a V profile or river origin. | **PROXY** Paired bank crossings at 30/100 m above bed. All n=104, W100 197/410/1075 m, W30/W100 0.30/0.47/0.57. Narrowing alone cannot establish a V profile or river origin. |
| 31 | Deep winding gorges | **PROXY** 45/401 stations rise ≥150 m on both sides within 360 m. Longest sampled run 1080 m along route, chord 956 m, 2 stations turning >20°. No continuous-wall claim. | **PROXY** 43/333 stations rise ≥150 m on both sides within 360 m. Longest sampled run 1080 m along route, chord 801 m, 6 stations turning >20°. No continuous-wall claim. |
| 32 | Hanging tributary valleys | **PROXY** 10 of 54 unequal junctions with the smaller arm rising over 60 m more within 300 m. Difference p10/50/90 3/20/75 m. Glacial origin unverified. | **PROXY** 2 of 24 unequal junctions with the smaller arm rising over 60 m more within 300 m. Difference p10/50/90 -2/19/57 m. Glacial origin unverified. |
| 33 | Tributary valleys joining larger ones | **PROXY** 54 unequal D8 junctions on the 60 m surface. Native river junctions are counted separately. | **PROXY** 24 unequal D8 junctions on the 60 m surface. Native river junctions are counted separately. |
| 34 | Floors narrowing and widening irregularly | **PROXY** Absolute changes in width 100 m above bed, 95 adjacent pairs 120 m apart. p10/50/90 13/51/195 m. Floor margins unresolved. | **PROXY** Absolute changes in width 100 m above bed, 87 adjacent pairs 120 m apart. p10/50/90 10/59/173 m. Floor margins unresolved. |
| 35 | Interlocking spurs | **PROXY** 2 sign reversals in 28 pairs 120 m apart with opposing-wall midpoint >60 m off channel on both sections at +100 m. Spur geometry unverified. | **PROXY** 2 sign reversals in 17 pairs 120 m apart with opposing-wall midpoint >60 m off channel on both sections at +100 m. Spur geometry unverified. |
| 36 | Flat-bottomed basins enclosed by mountains | **PROXY** 0.018 km² in 3 dry patches under 5° with >1 m sediment and 12/16 raised bearings at 720 m. Largest 0.007 km². Basin fill and drainage history unverified. | **PROXY** 0.000 km² in 0 dry patches under 5° with >1 m sediment and 12/16 raised bearings at 720 m. Largest 0.000 km². Basin fill and drainage history unverified. |
| 37 | Large natural amphitheaters | **PROXY** 0 ice-covered-in-past floor candidates over 0.1 km² at >500 m below ≥250 m local relief. Bowl geometry unverified. 0 dry patches over 0.1 km² above 500 m with ≥250 m rise over a sampled semicircle at 720 m and some rise <100 m opposite or aside. Headwall continuity unverified. | **PROXY** 0 ice-covered-in-past floor candidates over 0.1 km² at >500 m below ≥250 m local relief. Bowl geometry unverified. 0 dry patches over 0.1 km² above 500 m with ≥250 m rise over a sampled semicircle at 720 m and some rise <100 m opposite or aside. Headwall continuity unverified. |
| 38 | Rock walls hundreds of meters high | **PROXY** 47 steep patches exceed 200 m relief, largest relief 1094.4 m. Maximum uninterrupted drop on the same exposed-ray screen 469.5 m. Orientation and raster spacing limit this measurement. | **PROXY** 36 steep patches exceed 200 m relief, largest relief 1192.7 m. Maximum uninterrupted drop on the same exposed-ray screen 649.3 m. Orientation and raster spacing limit this measurement. |
| 39 | Dry abandoned valleys | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 40 | Partially flooded valleys | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |

## Drainage networks

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 41 | Hundreds of tiny drainage channels | **OBSERVED** 175 heads and 125.24 km of routed links above 0.05 m³/s excluding lakes and ice. | **OBSERVED** 131 heads and 82.23 km of routed links above 0.05 m³/s excluding lakes and ice. |
| 42 | Tree-like branching | **PROXY** 48 nodes with two or more incoming river links above 0.05 m³/s. Branch shape untested. | **PROXY** 25 nodes with two or more incoming river links above 0.05 m³/s. Branch shape untested. |
| 43 | Small streams merging into rivers | **OBSERVED** 48 junctions. Maximum absolute residual of outgoing minus incoming and local runoff 5.56e-16 m³/s. Snapshot only. | **OBSERVED** 25 junctions. Maximum absolute residual of outgoing minus incoming and local runoff 1.01e-16 m³/s. Snapshot only. |
| 44 | Rivers following valley lows | **PROXY** 401 main-stem transects in 22 basins. Bed at routed centre >5 m above minimum within ±120 m on 1. Centre excess p10/50/90 0.0/0.0/0.1 m. 20 m raster and interpolation error apply. | **PROXY** 333 main-stem transects in 22 basins. Bed at routed centre >5 m above minimum within ±120 m on 8. Centre excess p10/50/90 0.0/0.0/0.7 m. 20 m raster and interpolation error apply. |
| 45 | Bends around resistant rock | **PROXY** 127 main-stem turns >20° on 180 m arms. Saved erodibility 100 m inside versus outside p10/50/90 0.65/2.42/4.84 vs 0.64/2.40/4.57. Causality and actual exposure unverified. | **PROXY** 107 main-stem turns >20° on 180 m arms. Saved erodibility 100 m inside versus outside p10/50/90 0.53/1.38/6.40 vs 0.58/1.76/8.46. Causality and actual exposure unverified. |
| 46 | Snowfield and glacier sources | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 47 | Hillside springs | **PROXY** 59242896.2 m³ of aquifer water beneath nonlake land nodes. Spring emergence unlocated. | **PROXY** 41336875.9 m³ of aquifer water beneath nonlake land nodes. Spring emergence unlocated. |
| 48 | Rivers passing through lakes | **PROXY** 94 of 346 raw mesh lake components receive river flow above 0.05 m³/s and have routed outflow. No storage test. | **PROXY** 72 of 277 raw mesh lake components receive river flow above 0.05 m³/s and have routed outflow. No storage test. |
| 49 | Intermittent streams and dry creek beds | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 50 | Narrow streams opening into broad lowland rivers | **PROXY** Width scaling 7.8√Q gives 1.98 to 16.37 m, p10 to maximum. Within-reach widening unverified. | **PROXY** Width scaling 7.8√Q gives 1.90 to 8.29 m, p10 to maximum. Within-reach widening unverified. |
| 51 | Meandering rivers | **PROXY** 228 lowland 800 m samples over 0.5 m³/s. Median raw sinuosity 1.17, legacy corrected 1.07. 0.00% over 1.5 after legacy correction. Samples overlap. | **PROXY** 113 lowland 800 m samples over 0.5 m³/s. Median raw sinuosity 1.17, legacy corrected 1.08. 0.00% over 1.5 after legacy correction. Samples overlap. |
| 52 | Braided reaches | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 53 | River islands | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 54 | Abandoned channels | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 55 | Floodplains | **OBSERVED** 1.8688 km² with ≥1 modeled flood day/yr and recorded overbank input. Largest patch 0.2560 km². Native area 1.6824 km². Exposure is a smoothed proxy. G12 routed relief above links over 0.2 m³/s, 1.732 km² under 3 m with sediment >1 m and slope <5°. | **OBSERVED** 1.2532 km² with ≥1 modeled flood day/yr and recorded overbank input. Largest patch 0.1392 km². Native area 1.1368 km². Exposure is a smoothed proxy. G12 routed relief above links over 0.2 m³/s, 0.996 km² under 3 m with sediment >1 m and slope <5°. |
| 56 | Deltas and estuaries | **PROXY** 5.3672 km² dry with net marine-stage change and cover both >1.5 m. No provenance attribution. | **PROXY** 3.8328 km² dry with net marine-stage change and cover both >1.5 m. No provenance attribution. |

## Riverbeds and banks

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 57 | Shallow headwaters | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 58 | Rocky creek beds | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 59 | Narrow constrictions | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 60 | Deep calm stretches | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 61 | Gravel bars | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 62 | Exposed bedrock | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 63 | Rapids | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 64 | Small cascades | **PROXY** Maximum sampled 40 m approach loss 57.86 m at 0.051 m³/s. Cascade geometry unmeasured. | **PROXY** Maximum sampled 40 m approach loss 76.12 m at 0.095 m³/s. Cascade geometry unmeasured. |
| 65 | Large waterfalls | **PROXY** 20/20 records at or above 0.03 m³/s. 20 with two usable flight heights. Largest lower value across 1 and 0.5 m samples in original ranks 1–3 is 2.35 m, in the extended sample 3.40 m. 0 reported geometric matches clearing 30 m on both, within 10%. Same-ledge contact coordinates, sustained jet supply and representativeness unverified. | **PROXY** 28/28 records at or above 0.03 m³/s. 28 with two usable flight heights. Largest lower value across 1 and 0.5 m samples in original ranks 1–3 is 9.97 m, in the extended sample 9.97 m. 0 reported geometric matches clearing 30 m on both, within 10%. Same-ledge contact coordinates, sustained jet supply and representativeness unverified. |
| 66 | Plunge pools | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 67 | Boulder fields | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 68 | Winding channels | **PROXY** 228 lowland 800 m samples over 0.5 m³/s. Median raw sinuosity 1.17, legacy corrected 1.07. 0.00% over 1.5 after legacy correction. Samples overlap. | **PROXY** 113 lowland 800 m samples over 0.5 m³/s. Median raw sinuosity 1.17, legacy corrected 1.08. 0.00% over 1.5 after legacy correction. Samples overlap. |
| 69 | Steep outside banks | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 70 | Gradually sloping inside banks | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 71 | Splitting and rejoining channels | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 72 | Quiet backwaters | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 73 | Sandbanks | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 74 | Tributary junctions | **OBSERVED** 48 junctions at the 0.05 m³/s threshold, excluding lake and ice cells. | **OBSERVED** 25 junctions at the 0.05 m³/s threshold, excluding lake and ice cells. |
| 75 | Channels through marshland | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 76 | Mouth widening toward the ocean | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |

## Waterfalls

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 77 | Tall uninterrupted free falls | **PROXY** 20/20 records at or above 0.03 m³/s. 20 with two usable flight heights. Largest lower value across 1 and 0.5 m samples in original ranks 1–3 is 2.35 m, in the extended sample 3.40 m. 0 reported geometric matches clearing 30 m on both, within 10%. Same-ledge contact coordinates, sustained jet supply and representativeness unverified. | **PROXY** 28/28 records at or above 0.03 m³/s. 28 with two usable flight heights. Largest lower value across 1 and 0.5 m samples in original ranks 1–3 is 9.97 m, in the extended sample 9.97 m. 0 reported geometric matches clearing 30 m on both, within 10%. Same-ledge contact coordinates, sustained jet supply and representativeness unverified. |
| 78 | Wide falls spanning a river | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 79 | Thin falls dropping hundreds of meters | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 80 | Parallel falls separated by rock | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 81 | Falls from hanging valleys | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 82 | Falls entering lakes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 83 | Falls into the ocean | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 84 | Open space behind falling water | **UNRESOLVED** Three-dimensional airborne water clearance behind the curtain unresolved. | **UNRESOLVED** Three-dimensional airborne water clearance behind the curtain unresolved. |
| 85 | Intermediate shelf impacts | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 86 | Irregular stepped cascades | **PROXY** Maximum sampled 40 m approach loss 57.86 m at 0.051 m³/s. Cascade geometry unmeasured. | **PROXY** Maximum sampled 40 m approach loss 76.12 m at 0.095 m³/s. Cascade geometry unmeasured. |
| 87 | Deep asymmetric plunge pools | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 88 | Recessed cliff faces | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 89 | Large fallen masses beneath falls | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 90 | Secondary streams joining partway | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 91 | Seasonal falls that disappear | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 92 | Cliff extending far beyond the water | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |

## Lakes and wetlands

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 93 | Alpine tarns | **PROXY** 10 raw lake patches with maximum bed above 500 m. Tarn origin unverified. | **PROXY** 9 raw lake patches with maximum bed above 500 m. Tarn origin unverified. |
| 94 | Long narrow glacial lakes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 95 | Irregular mountain basin lakes | **PROXY** 6 raw lake patches >1 ha and 285 total, maximum 0.0312 km². Four neighbors, before viewer filtering. Shape unverified. | **PROXY** 2 raw lake patches >1 ha and 237 total, maximum 0.0724 km². Four neighbors, before viewer filtering. Shape unverified. |
| 96 | Connected lake chains | **PROXY** 229 positive-flow lake outlet links reach another mesh lake. Independent persistent basins unverified. | **PROXY** 182 positive-flow lake outlet links reach another mesh lake. Independent persistent basins unverified. |
| 97 | Lakes enclosed by sheer cliffs | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 98 | Shallow wetland lakes | **PROXY** 0.0956 km² of lake edge ≤1 m deep next to shallow groundwater. Wetland types unverified. | **PROXY** 0.0664 km² of lake edge ≤1 m deep next to shallow groundwater. Wetland types unverified. |
| 99 | Islands within lakes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 100 | Partially submerged rock | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 101 | Multiple tributaries | **PROXY** 3 of 346 lake components receive at least two links above 0.05 m³/s. Distinct tributaries require inspection. | **PROXY** 2 of 277 lake components receive at least two links above 0.05 m³/s. Distinct tributaries require inspection. |
| 102 | Single overflow outlet | **PROXY** 309 of 346 raw mesh lake components have one positive-flow outlet link. 0 have none, 37 have several. Sill selection and lake storage untested. | **PROXY** 248 of 277 raw mesh lake components have one positive-flow outlet link. 0 have none, 29 have several. Sill selection and lake storage untested. |
| 103 | Landslide dams | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 104 | Moraine dams | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 105 | Seasonal ponds | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 106 | Remnants of former lakes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |

## Rock, debris and sediment

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 107 | Continuous exposed bedrock | **PROXY** 15.46% under 10 cm of loose cover. Lithology and actual exposure require inspection. | **PROXY** 17.88% under 10 cm of loose cover. Lithology and actual exposure require inspection. |
| 108 | Horizontal, tilted and folded layers | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 109 | Vertical fractures | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 110 | Naturally fractured blocks | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 111 | Rounded river boulders | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 112 | Angular mountain debris | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 113 | Overhangs | **UNRESOLVED** The heightfield cannot establish an overhang. | **UNRESOLVED** The heightfield cannot establish an overhang. |
| 114 | Undercut faces | **UNRESOLVED** A single-valued surface cannot establish a recessed undercut. | **UNRESOLVED** A single-valued surface cannot establish a recessed undercut. |
| 115 | Recesses and shallow caves | **UNRESOLVED** No enclosed rock void represented. | **UNRESOLVED** No enclosed rock void represented. |
| 116 | Rock bridges | **UNRESOLVED** A single-valued surface cannot establish a rock bridge. | **UNRESOLVED** A single-valued surface cannot establish a rock bridge. |
| 117 | Crumbling edges | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 118 | Partially detached slabs | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 119 | Partially buried boulders | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 120 | Boulder clusters at unstable slopes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 121 | Gravel grading to finer sediment | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. | **DISPLAY ONLY** Subgrid detail is descriptive. No directly measured formation-scale detector. |
| 122 | Small erosion channels across rock | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 123 | Water-carved potholes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 124 | Soil-filled cracks | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |

## Coasts and seabed

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 125 | Sheer sea cliffs | **PROXY** 4.13% of coastal pixels near slopes above 45° and elevations above 30 m. | **PROXY** 5.83% of coastal pixels near slopes above 45° and elevations above 30 m. |
| 126 | Fjords | **PROXY** 0.000 km² indented coast below −20 m with peak ice >40 m. Excavation origin unverified. | **PROXY** 0.000 km² indented coast below −20 m with peak ice >40 m. Excavation origin unverified. |
| 127 | Headlands | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 128 | Rocky coves | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 129 | Sandy beaches | **PROXY** 0.2332 km² in beach candidates. | **PROXY** 0.2091 km² in beach candidates. |
| 130 | Pebble beaches | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 131 | Boulder beaches | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 132 | Sea stacks | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 133 | Sea arches | **UNRESOLVED** A single-valued surface cannot establish a sea arch. | **UNRESOLVED** A single-valued surface cannot establish a sea arch. |
| 134 | Sea caves | **UNRESOLVED** No enclosed sea cave represented. | **UNRESOLVED** No enclosed sea cave represented. |
| 135 | Offshore rock formations | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 136 | Wave-cut platforms | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 137 | Tidal pools | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 138 | Sand spits | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 139 | Coastal lagoons | **PROXY** 0.9116 km² in combined lagoon, estuary and lake class without isolation history. | **PROXY** 0.5708 km² in combined lagoon, estuary and lake class without isolation history. |
| 140 | River mouths | **OBSERVED** 36 mesh links enter the ocean above 0.03 m³/s, 24 also drain ≥1 km². Links may share a mouth. | **OBSERVED** 47 mesh links enter the ocean above 0.03 m³/s, 23 also drain ≥1 km². Links may share a mouth. |
| 141 | Estuaries | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 142 | Mudflats | **PROXY** 0.4049 km² in tidal-flat or salt-marsh candidates. | **PROXY** 0.5502 km² in tidal-flat or salt-marsh candidates. |
| 143 | Submerged mountain ridges | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 144 | Steep underwater drops | **PROXY** Seabed slope p99 below 30 m water depth 3.20° with G12 elevation clamp at −50 m. | **PROXY** Seabed slope p99 below 30 m water depth 2.67° with G12 elevation clamp at −50 m. |
| 145 | Shallow continental shelves | **PROXY** 210.809 km² of water shallower than 130 m in this window. | **PROXY** 215.181 km² of water shallower than 130 m in this window. |

## Visible landscape history

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 146 | Ancient dry channels | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 147 | Eroded remnants of older mountains | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 148 | Older slides with softened edges | **PROXY** 7.4300 km² last disturbed 5–60 kyr ago. Edge softening unmeasured. | **PROXY** 5.8824 km² last disturbed 5–60 kyr ago. Edge softening unmeasured. |
| 149 | Recent slides with sharp edges | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 150 | Empty glacial valleys | **PROXY** 14.006 km² formerly under >50 m ice, now under <1 m. Valley form unverified. | **PROXY** 8.118 km² formerly under >50 m ice, now under <1 m. Valley form unverified. |
| 151 | Raised former shorelines | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 152 | Partially filled lakes | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 153 | Exposed roots of buried formations | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 154 | Abandoned waterfall cliffs | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 155 | Old plunge pools | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 156 | Large isolated glacial erratics | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| 157 | Overlapping generations of erosion | **PROXY** 46.5898 km² with nonzero cumulative ice cutting and river-stage change. Order and causal overlap unverified. | **PROXY** 34.7654 km² with nonzero cumulative ice cutting and river-stage change. Order and causal overlap unverified. |

## Required inspection scales

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 158 | 20 km · island, ranges and watersheds | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 159 | 5 km · valleys, ice, drainage and coast | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 160 | 1 km · gorges, cliffs, lakes, tributaries and falls | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 161 | 100 m · bends, pools, debris and shelves | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 162 | 10 m · boulders, undercuts, gravel bars and cascades | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 163 | 1 m · fractures, sediment and small channels | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 164 | 10 cm · pebbles, cracks, weathering and small streams | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |
| 165 | 1 cm · minerals, grains and fine irregularities | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. | **REVIEW REQUIRED** No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient. |

## Mature terrain

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| 166 | Grassland | **OBSERVED** At 60 m, gentle 58.180 km², grass equivalent 6.842 km², modeled fraction ≥50% on 0.000 km², largest patch 0.000 km². | **OBSERVED** At 60 m, gentle 33.797 km², grass equivalent 3.586 km², modeled fraction ≥50% on 0.000 km², largest patch 0.000 km². |
| 167 | Connected gentle land alongside steep cliffs | **OBSERVED** 60 m engineering check. Gentle patch 50.1876 km² (minimum 1), largest steep patch 91 cells (minimum 3). True cliff geometry uninspected. | **OBSERVED** 60 m engineering check. Gentle patch 26.7948 km² (minimum 1), largest steep patch 524 cells (minimum 3). True cliff geometry uninspected. |
| 168 | Sediment-built deltas | **MISSING** No matched pre-deposition ocean mask and uniquely river-derived emergent deposit record. Net marine change alone is insufficient. | **MISSING** No matched pre-deposition ocean mask and uniquely river-derived emergent deposit record. Net marine change alone is insufficient. |

## Additional coverage

| ID | Requirement | 281115 · stage6 | 321492 · stage6 |
| --- | --- | --- | --- |
| A01 | Alluvial fans | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| A02 | Wetland complexes | **PROXY** 32.550 km² estimated water table within 30 cm of ground, largest patch 1.199 km². Saturation duration and wetland complex boundaries unverified. | **PROXY** 19.722 km² estimated water table within 30 cm of ground, largest patch 0.490 km². Saturation duration and wetland complex boundaries unverified. |
| A03 | Unconfined lowland meadows | **PROXY** 0 connected low grass candidates, largest 0.000 km². Confinement, access and persistence unverified. | **PROXY** 0 connected low grass candidates, largest 0.000 km². Confinement, access and persistence unverified. |
| A04 | Forest, shrubland and open woodland | **OBSERVED** Modeled forest / shrub by mesh area, below 200 m 45.97% / 11.89%, 200 to 600 m 32.70% / 8.26%, higher 18.89% / 7.94%. Distinguishing open woodland requires direct review. | **OBSERVED** Modeled forest / shrub by mesh area, below 200 m 48.72% / 11.47%, 200 to 600 m 30.64% / 7.56%, higher 15.84% / 7.80%. Distinguishing open woodland requires direct review. |
| A05 | Ordinary hillslopes and rolling foothills | **OBSERVED** 29.64% of exposed land slopes from 8° to below 25°. | **OBSERVED** 33.55% of exposed land slopes from 8° to below 25°. |
| A06 | Unremarkable river runs | **PROXY** 37.83% of river-link length has downhill grade under 3%. Obstructions untested. | **PROXY** 20.51% of river-link length has downhill grade under 3%. Obstructions untested. |
| A07 | Ordinary open shoreline | **PROXY** 95.87% of coastal pixels outside steep-face proxy. Landmark inventory incomplete. | **PROXY** 94.17% of coastal pixels outside steep-face proxy. Landmark inventory incomplete. |
| A08 | Simple river mouths | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| A09 | River terraces | **PROXY** 2.612 km² candidate benches 0–5 m above nearby rasterized channel bed, within 300 m, under 3° and 200 m. No terrace history. G12 routed relief above links over 0.2 m³/s, 4.641 km² between 5 and 40 m with sediment >2 m and slope <6°. | **PROXY** 1.695 km² candidate benches 0–5 m above nearby rasterized channel bed, within 300 m, under 3° and 200 m. No terrace history. G12 routed relief above links over 0.2 m³/s, 0.950 km² between 5 and 40 m with sediment >2 m and slope <6°. |
| A10 | Natural levees and backswamps | **PROXY** 0.4219 km² of 1.6824 km² flood-exposed alluvium with effective water table ≤0.30 m. Levees and origin unverified. | **PROXY** 0.1716 km² of 1.1368 km² flood-exposed alluvium with effective water table ≤0.30 m. Levees and origin unverified. |
| A11 | Groundwater seeps and losing reaches | **PROXY** Slow component 3.7685 m³/s across 3912 outlet links, 22.53% of outlet flow. Seep locations and losing reaches unverified. | **PROXY** Slow component 2.4659 m³/s across 3310 outlet links, 21.96% of outlet flow. Seep locations and losing reaches unverified. |
| A12 | Moraines and glacial outwash plains | **NO DETECTOR** This observer has no validated integrated detector for this requirement. | **NO DETECTOR** This observer has no validated integrated detector for this requirement. |
| A13 | Talus cones and debris-flow tracks | **PROXY** 0.7472 km² with cover over 3 m and slope >25°. Provenance unverified. | **PROXY** 0.6060 km² with cover over 3 m and slope >25°. Provenance unverified. |
| A14 | Coastal dunes and backshore hollows | **PROXY** 0.0325 km² in modeled dune cover >0.5 m. | **PROXY** 0.0518 km² in modeled dune cover >0.5 m. |
| A15 | Tidal creeks and salt marshes | **PROXY** 0.4049 km² in combined intertidal class without tidal creek identification. | **PROXY** 0.5502 km² in combined intertidal class without tidal creek identification. |
| A16 | Submerged river-mouth bars and delta fronts | **PROXY** 5.8348 km² of shallow seabed with net marine-stage change >2 m. No bar geometry identified. | **PROXY** 6.6812 km² of shallow seabed with net marine-stage change >2 m. No bar geometry identified. |
