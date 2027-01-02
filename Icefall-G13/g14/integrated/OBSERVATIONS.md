# Island Skeleton · Development observations

The [original 39 paired observations](FEATURES.md), [opposite-bank survey](BANKS.md) and [river cross sections](COURSE.md) together cover **44 of 176 geographic rows**, including 15 of the 95 for which the [earlier G14 inventory](../coverage/README.md) recorded no new evidence. Each value below links to its raw report. ID 21 uses I6 and IDs 29, 30, 34 and 40 use I5. The other 39 entries use I4. Each new observation is counted once, regardless of repeat histories or the number of sites. No acceptance grade follows.

**No verified generator probabilities for the 176 rows.** [Real-island reference](REFERENCE.md) at 60 m found peaks at different heights on 189/220, the mixed terrain proxy on 129/220, and both on 124/220. Another 29 outlines remain unresolved. The separate [Scottish catalogue](PROMINENCE.md) overlaps this sample. Both development islands were reused across experiments. The [six-draw pilot](PILOT.md) excludes them and separately estimates ten outcomes across nine inventory IDs, including a joint proxy. Its [maps and measurement rules](p1/MAPS.md) distinguish occurrence from validation. No fully matched population, complete detection audit or simultaneous equivalence test has been completed. A fraction below describes specific settings on one map. A missing test has no numerical value. Neither a positive proxy nor a measured zero establishes how often the requested feature occurs in nature.

Read the first number of a fraction as cases meeting the stated observation and the second as eligible cases. The exposed stream map uses 8 L/s annual mean unless marked otherwise. A junction needs at least two incoming and one outgoing mapped links. Daily supply uses the same threshold for each arm. Large basins have at least one hectare of horizontal area at spill. Daily observations use the full-start third year, with 365 dates, except the explicit three-year repeat for seasonal ponds. See the [initial-state test](WATER_YEAR.md) before extrapolating.

## Both islands by original ID

| ID | Required feature | Observation | 281115 | 321492 | Scope and limits |
|---|---|---|---:|---:|---|
| [1](../../SPEC.md#L232) | Irregular, asymmetric outline | Land lost on half-turn and best reflection | [12.0% · 7.6%](i4/281115-shore.json) | [24.0% · 8.4%](i4/321492-shore.json) | [60 m outline](SHORELINES.md). Discrete axes |
| [3](../../SPEC.md#L234) | Mountain groups separated by valleys | Key cols with two lower and two upper arcs | [5 / 5](i4/281115-valleys.json) | [2 / 2](i4/321492-valleys.json) | [Summit group joins](VALLEYS.md). No range classification |
| [4](../../SPEC.md#L235) | Prominent peaks at different heights | Summits with ≥150 m prominence | [6 peaks · 1309.8 m span](i4/281115-summits.json) | [3 peaks · 1146.2 m span](i4/321492-summits.json) | [Scottish catalogue](PROMINENCE.md) and [larger survey](REFERENCE.md). No full setting match |
| [5](../../SPEC.md#L236) | Broad lowlands and narrow coastal plains | Frontage remaining below or at 20 m through 100 m inland | [45.38 / 84.00 km](i4/281115-shore.json) | [47.81 / 69.88 km](i4/321492-shore.json) | [Broad lowland survey](README.md#how-much-gentle-ground-is-connected) is separate. No slope requirement here |
| [6](../../SPEC.md#L237) | Regional terrain contrasts | Mean loose depth, drier and wetter quarters | [2.21 · 0.74 m](i4/281115-valleys.json) | [1.68 · 0.99 m](i4/321492-valleys.json) | Unequal elevations and slopes |
| [8](../../SPEC.md#L239) | Peninsulas, offshore islands and exposed reefs | Exposed nonmarine components beyond largest | [55](i4/281115-spatial.json) | [52](i4/321492-spatial.json) | Includes tiny fragments. No reef or peninsula identification |
| [9](../../SPEC.md#L240) | Deep inlets and sheltered bays | Concave coast with four or more restricted directions | [4.22 km](i4/281115-shore.json) | [4.10 km](i4/321492-shore.json) | Geometric shelter only. No inlet depth test |
| [10](../../SPEC.md#L241) | Distinct drainage basins | Outlet and nested catchments ≥1 km² | [24 · 166](i4/281115-valleys.json) | [23 · 95](i4/321492-valleys.json) | Nested at exposed 8 L/s junctions. Areas overlap |
| [11](../../SPEC.md#L242) | Wet and dry regions with different drainage density | Channel density in drier and wetter quarters, km/km² | [1.41 · 2.33](i4/281115-valleys.json) | [1.43 · 2.89](i4/321492-valleys.json) | Annual, area-weighted rainfall quarters, including ties |
| [12](../../SPEC.md#L243) | Large areas without significant rivers | Largest exposed patch over 1.5 km from a 500 L/s annual link | [37.21 km²](i4/281115-spatial.json) | [31.19 km²](i4/321492-spatial.json) | Lumped areas. Distance can cross water |
| [16](../../SPEC.md#L254) | Passes and saddles | Exposed major cols descending 50 m to two separate streams | [3 / 5](i4/281115-valleys.json) | [2 / 2](i4/321492-valleys.json) | [Paired descent](VALLEYS.md) before any interruption |
| [19](../../SPEC.md#L257) | Steep escarpments | Largest 60 m steep patch | [0.407 km²](i4/281115.json) | [1.404 km²](i4/321492.json) | No exposed face or break in grade inferred |
| [21](../../SPEC.md#L259) | Exposed bands of different rock | I6 bank stations sharing a crystalline unit with adjacent support on each side | [1 / 3](i6/281115-banks.json) | [1 / 3](i6/321492-banks.json) | [Station rules](BANKS.md). Shared material does not establish visible bands. Both I6 histories failed river work |
| [25](../../SPEC.md#L263) | Landslide scars | Deep failures in last step and earlier within 2,000 years | [7.01 · 36.44 ha](i4/281115-valleys.json) | [7.83 · 13.86 ha](i4/321492-valleys.json) | Last failure clock. No scarp visibility test |
| [29](../../SPEC.md#L274) | Broad U-shaped glacial valleys | Median width at +20 m / width at +80 m, peak ice >5 m | [0.426 (10 stations)](i5/281115-course.json) | [0.428 (9 stations)](i5/321492-course.json) | [Cross sections](COURSE.md). Shape proxy only. Ice exposure cannot identify the agent |
| [30](../../SPEC.md#L275) | Narrow V-shaped river valleys | Median width at +20 m / width at +80 m, peak ice ≤5 m | [0.312 (2 stations)](i5/281115-course.json) | [No eligible station](i5/321492-course.json) | [Cross sections](COURSE.md). Shape proxy only. Ice exposure cannot identify the agent |
| [34](../../SPEC.md#L279) | Floors narrowing and widening irregularly | Consecutive sections wider · narrower · within 1 m upstream | [9 · 11 · 0](i5/281115-course.json) | [4 · 8 · 0](i5/321492-course.json) | [Cross sections](COURSE.md). Width 40 m above the route. Does not measure a flat floor directly |
| [40](../../SPEC.md#L285) | Partially flooded valleys | Route stations with ≥5 cm standing water | [0 / 44](i5/281115-course.json) | [7 / 27](i5/321492-course.json) | [Cross sections](COURSE.md). Current inland storage only. No history of drowning inferred |
| [41](../../SPEC.md#L293) | Hundreds of tiny drainage channels | Starts in exposed annual stream network | [744](i4/281115-tributaries.json) | [547](i4/321492-tributaries.json) | A break at a pool restarts the count |
| [42](../../SPEC.md#L294) | Tree-like branching | Junctions and maximum Strahler order | [386 · 4](i4/281115-tributaries.json) | [275 · 4](i4/321492-tributaries.json) | Single-receiver paths force branching |
| [43](../../SPEC.md#L295) | Small streams merging into rivers | Junctions simultaneously supplied at least once | [386 / 386](i4/281115-tributaries.json) | [275 / 275](i4/321492-tributaries.json) | Two inputs and one output at the cutoff |
| [48](../../SPEC.md#L300) | Rivers passing through lakes | Large basins with co-occurring mapped inflow and spill | [14 / 14](i4/281115-tributaries.json) | [15 / 16](i4/321492-tributaries.json) | No in-lake parcel tracking |
| [49](../../SPEC.md#L301) | Intermittent streams and dry creek beds | Annual links with a zero day | [1,489 / 15,074](i4/281115-tributaries.json) | [1,208 / 11,262](i4/321492-tributaries.json) | A routed zero does not prove a dry bed |
| [65](../../SPEC.md#L324) | Large waterfalls | Supplied sites with enough ideal low-flow head | [0 / 2,282](i4/281115-clearance.json) | [0 / 913](i4/321492-clearance.json) | 131 unresolved approaches. No verified flight · 58 unresolved approaches. No verified flight |
| [68](../../SPEC.md#L327) | Winding channels | Median path / chord, thin cover and other reaches ≥150 m | [1.082 · 1.133](i4/281115-spatial.json) | [1.069 · 1.129](i4/321492-spatial.json) | Thin cover is under 5 cm on over half the length |
| [74](../../SPEC.md#L333) | Tributary junctions | Junctions simultaneously supplied on every date | [23 / 386](i4/281115-tributaries.json) | [17 / 275](i4/321492-tributaries.json) | Repeated observations of the same network |
| [75](../../SPEC.md#L334) | Channels through marshland | Low-gradient stream length in potential wet cover | [116.09 km](i4/281115-spatial.json) | [80.16 km](i4/321492-spatial.json) | Potential habitat only |
| [96](../../SPEC.md#L369) | Connected lake chains | Direct large-basin pairs with a positive transfer | [3 / 3](i4/281115-tributaries.json) | [3 / 3](i4/321492-tributaries.json) | Sill routing. Each source has one downstream route |
| [99](../../SPEC.md#L372) | Islands within lakes | Basins enclosing a peak above annual high water | [0 / 437](i4/281115-spatial.json) | [0 / 332](i4/321492-spatial.json) | Wet ring at annual low water. Native vertices only |
| [100](../../SPEC.md#L373) | Partially submerged rock | Thin-cover vertices crossing the waterline | [0 / 1,144](i4/281115-spatial.json) | [0 / 3](i4/321492-spatial.json) | Inside spill footprints. No resolved rock shape |
| [101](../../SPEC.md#L374) | Multiple tributaries | Large basins with multiple simultaneous incoming links | [14 / 14](i4/281115-tributaries.json) | [13 / 16](i4/321492-tributaries.json) | Adjacent inputs may enter the same physical mouth |
| [102](../../SPEC.md#L375) | Single overflow outlet | Basins with actual release at modeled sill | [437 / 437](i4/281115-tributaries.json) | [332 / 332](i4/321492-tributaries.json) | One sill per basin by model design |
| [105](../../SPEC.md#L378) | Seasonal ponds | Basins with both dry and wet dates in each of years 3–5 | [44 / 437](i4/281115-carry.json) | [34 / 332](i4/321492-carry.json) | [Repeated changes](CARRY.md) on the same map. Seasonality unverified |
| [125](../../SPEC.md#L412) | Sheer sea cliffs | Coast rising over 45° continuously for 30 m vertically | [0.60 km](i4/281115-shore.json) | [3.16 km](i4/321492-shore.json) | Native normal. No sheer face demonstrated |
| [127](../../SPEC.md#L414) | Headlands | Sharp convex runs with at least half thin cover | [41 / 57](i4/281115-shore.json) | [30 / 50](i4/321492-shore.json) | 250 m arc in both directions. No size classification |
| [128](../../SPEC.md#L415) | Rocky coves | Restricted recesses with at least half thin cover | [15 / 48](i4/281115-shore.json) | [8 / 49](i4/321492-shore.json) | No proof of bedrock control or storm protection |
| [140](../../SPEC.md#L427) | River mouths | Terrestrial exits carrying ≥30 L/s annual mean | [40 / 4,151](i4/281115-tributaries.json) | [40 / 3,519](i4/321492-tributaries.json) | Edges are not independent river systems |
| [144](../../SPEC.md#L431) | Steep underwater drops | Marine profiles descending 100 m by 100 m offshore | [0 / 3,558](i4/281115-shore.json) | [0 / 2,978](i4/321492-shore.json) | Uninterrupted sampled normals only |
| [166](../../SPEC.md#L474) | Grassland | Largest patch of lowland grass at 20 m | [5.88 ha](i4/281115.json) | [4.04 ha](i4/321492.json) | Potential grass ≥50%, eight neighbors |
| [167](../../SPEC.md#L475) | Connected gentle land alongside steep cliffs | Nearest qualifying gentle and steep ground, plan and terrain path | [300 m · 333 m](i4/281115-pair.json) | [134 m · 168 m](i4/321492-pair.json) | [60 m survey](PAIRING.md). No cliff contact or access proof |
| [A03](../../SPEC.md#L484) | Unconfined lowland meadows | Largest lowland grass patch with four neighbors | [4.92 ha](i4/281115.json) | [3.84 ha](i4/321492.json) | Stricter contact only. No access survey |
| [A04](../../SPEC.md#L485) | Forest, shrubland and open woodland | Potential forest and shrub shares in gentle lowlands | [43.3% · 23.7%](i4/281115.json) | [34.3% · 28.6%](i4/321492.json) | No shadow validation |
| [A07](../../SPEC.md#L488) | Ordinary open shoreline | Open, moderate shoreline sites | [183 / 4,200](i4/281115-shore.json) | [357 / 3,495](i4/321492-shore.json) | [Geometric filter](SHORELINES.md) cannot exclude every landmark |
| [A11](../../SPEC.md#L492) | Groundwater seeps and losing reaches | Annual modeled land seepage | [114.59 million m³](i4/281115.json) | [77.17 million m³](i4/321492.json) | Does not locate distinct springs or losing reaches |

The earlier G14 inventory had no new evidence for IDs 16, 9, 127, 128, 8, 12, 42, 68, 75, 96, 99, 100, 101, 21, 34.

**Initial water matters.** In year three the largest 281115 lake spills on all 365 dates when initialized full and on none when initialized empty. [Years four and five](CARRY.md) test how long this difference lasts. The number of exposed stations meeting 30 L/s on every date changes from 2,413 to 2,344. See the [paired full and empty series](i4/281115-year.json) and [opportunity checks](i4/281115-clearance.json) before interpreting any full-start value.

## Remaining geographic rows

This survey makes no new numerical observation for the rows below. The last column preserves the earlier evidence type for lookup. Earlier trials use different models or supports and are kept out of the paired counts.

| ID | Required feature | Earlier evidence |
|---|---|---|
| [2](../../SPEC.md#L233) | Dominant range and secondary branches | inspection |
| [7](../../SPEC.md#L238) | Ranges reaching the ocean | none |
| [13](../../SPEC.md#L251) | Jagged peaks | inspection |
| [14](../../SPEC.md#L252) | Long continuous ridgelines | none |
| [15](../../SPEC.md#L253) | Knife-edge ridges | proxy |
| [17](../../SPEC.md#L255) | Broad mountain shoulders | inspection |
| [18](../../SPEC.md#L256) | Bowl-shaped depressions | proxy |
| [20](../../SPEC.md#L258) | Massive uninterrupted cliff faces | proxy |
| [22](../../SPEC.md#L260) | Isolated pinnacles | none |
| [23](../../SPEC.md#L261) | Sloping plateaus with abrupt margins | none |
| [24](../../SPEC.md#L262) | Avalanche chutes | experiment |
| [26](../../SPEC.md#L264) | Debris fields below cliffs | experiment |
| [27](../../SPEC.md#L265) | Seasonal and permanent snowfields | experiment |
| [28](../../SPEC.md#L266) | Glaciers extending down selected valleys | proxy |
| [31](../../SPEC.md#L276) | Deep winding gorges | proxy |
| [32](../../SPEC.md#L277) | Hanging tributary valleys | proxy |
| [33](../../SPEC.md#L278) | Tributary valleys joining larger ones | proxy |
| [35](../../SPEC.md#L280) | Interlocking spurs | none |
| [36](../../SPEC.md#L281) | Flat-bottomed basins enclosed by mountains | proxy |
| [37](../../SPEC.md#L282) | Large natural amphitheaters | none |
| [38](../../SPEC.md#L283) | Rock walls hundreds of meters high | proxy |
| [39](../../SPEC.md#L284) | Dry abandoned valleys | none |
| [44](../../SPEC.md#L296) | Rivers following valley lows | measurement |
| [45](../../SPEC.md#L297) | Bends around resistant rock | none |
| [46](../../SPEC.md#L298) | Snowfield and glacier sources | experiment |
| [47](../../SPEC.md#L299) | Hillside springs | experiment |
| [50](../../SPEC.md#L302) | Narrow streams opening into broad lowland rivers | none |
| [51](../../SPEC.md#L303) | Meandering rivers | none |
| [52](../../SPEC.md#L304) | Braided reaches | none |
| [53](../../SPEC.md#L305) | River islands | none |
| [54](../../SPEC.md#L306) | Abandoned channels | none |
| [55](../../SPEC.md#L307) | Floodplains | proxy |
| [56](../../SPEC.md#L308) | Deltas and estuaries | experiment |
| [57](../../SPEC.md#L316) | Shallow headwaters | proxy |
| [58](../../SPEC.md#L317) | Rocky creek beds | inspection |
| [59](../../SPEC.md#L318) | Narrow constrictions | none |
| [60](../../SPEC.md#L319) | Deep calm stretches | none |
| [61](../../SPEC.md#L320) | Gravel bars | none |
| [62](../../SPEC.md#L321) | Exposed bedrock | proxy |
| [63](../../SPEC.md#L322) | Rapids | proxy |
| [64](../../SPEC.md#L323) | Small cascades | proxy |
| [66](../../SPEC.md#L325) | Plunge pools | none |
| [67](../../SPEC.md#L326) | Boulder fields | none |
| [69](../../SPEC.md#L328) | Steep outside banks | none |
| [70](../../SPEC.md#L329) | Gradually sloping inside banks | none |
| [71](../../SPEC.md#L330) | Splitting and rejoining channels | none |
| [72](../../SPEC.md#L331) | Quiet backwaters | none |
| [73](../../SPEC.md#L332) | Sandbanks | none |
| [76](../../SPEC.md#L335) | Mouth widening toward the ocean | none |
| [77](../../SPEC.md#L343) | Tall uninterrupted free falls | measurement |
| [78](../../SPEC.md#L344) | Wide falls spanning a river | none |
| [79](../../SPEC.md#L345) | Thin falls dropping hundreds of meters | none |
| [80](../../SPEC.md#L346) | Parallel falls separated by rock | none |
| [81](../../SPEC.md#L347) | Falls from hanging valleys | none |
| [82](../../SPEC.md#L348) | Falls entering lakes | none |
| [83](../../SPEC.md#L349) | Falls into the ocean | none |
| [84](../../SPEC.md#L350) | Open space behind falling water | proxy |
| [85](../../SPEC.md#L351) | Intermediate shelf impacts | proxy |
| [86](../../SPEC.md#L352) | Irregular stepped cascades | none |
| [87](../../SPEC.md#L353) | Deep asymmetric plunge pools | none |
| [88](../../SPEC.md#L354) | Recessed cliff faces | none |
| [89](../../SPEC.md#L355) | Large fallen masses beneath falls | experiment |
| [90](../../SPEC.md#L356) | Secondary streams joining partway | none |
| [91](../../SPEC.md#L357) | Seasonal falls that disappear | experiment |
| [92](../../SPEC.md#L358) | Cliff extending far beyond the water | none |
| [93](../../SPEC.md#L366) | Alpine tarns | none |
| [94](../../SPEC.md#L367) | Long narrow glacial lakes | none |
| [95](../../SPEC.md#L368) | Irregular mountain basin lakes | proxy |
| [97](../../SPEC.md#L370) | Lakes enclosed by sheer cliffs | none |
| [98](../../SPEC.md#L371) | Shallow wetland lakes | none |
| [103](../../SPEC.md#L376) | Landslide dams | none |
| [104](../../SPEC.md#L377) | Moraine dams | none |
| [106](../../SPEC.md#L379) | Remnants of former lakes | none |
| [107](../../SPEC.md#L387) | Continuous exposed bedrock | proxy |
| [108](../../SPEC.md#L388) | Horizontal, tilted and folded layers | none |
| [109](../../SPEC.md#L389) | Vertical fractures | proxy |
| [110](../../SPEC.md#L390) | Naturally fractured blocks | experiment |
| [111](../../SPEC.md#L391) | Rounded river boulders | none |
| [112](../../SPEC.md#L392) | Angular mountain debris | none |
| [113](../../SPEC.md#L393) | Overhangs | none |
| [114](../../SPEC.md#L394) | Undercut faces | none |
| [115](../../SPEC.md#L395) | Recesses and shallow caves | none |
| [116](../../SPEC.md#L396) | Rock bridges | none |
| [117](../../SPEC.md#L397) | Crumbling edges | none |
| [118](../../SPEC.md#L398) | Partially detached slabs | experiment |
| [119](../../SPEC.md#L399) | Partially buried boulders | none |
| [120](../../SPEC.md#L400) | Boulder clusters at unstable slopes | none |
| [121](../../SPEC.md#L401) | Gravel grading to finer sediment | proxy |
| [122](../../SPEC.md#L402) | Small erosion channels across rock | none |
| [123](../../SPEC.md#L403) | Water-carved potholes | none |
| [124](../../SPEC.md#L404) | Soil-filled cracks | none |
| [126](../../SPEC.md#L413) | Fjords | none |
| [129](../../SPEC.md#L416) | Sandy beaches | none |
| [130](../../SPEC.md#L417) | Pebble beaches | none |
| [131](../../SPEC.md#L418) | Boulder beaches | none |
| [132](../../SPEC.md#L419) | Sea stacks | none |
| [133](../../SPEC.md#L420) | Sea arches | none |
| [134](../../SPEC.md#L421) | Sea caves | none |
| [135](../../SPEC.md#L422) | Offshore rock formations | none |
| [136](../../SPEC.md#L423) | Wave-cut platforms | experiment |
| [137](../../SPEC.md#L424) | Tidal pools | none |
| [138](../../SPEC.md#L425) | Sand spits | none |
| [139](../../SPEC.md#L426) | Coastal lagoons | none |
| [141](../../SPEC.md#L428) | Estuaries | none |
| [142](../../SPEC.md#L429) | Mudflats | none |
| [143](../../SPEC.md#L430) | Submerged mountain ridges | none |
| [145](../../SPEC.md#L432) | Shallow continental shelves | proxy |
| [146](../../SPEC.md#L440) | Ancient dry channels | none |
| [147](../../SPEC.md#L441) | Eroded remnants of older mountains | none |
| [148](../../SPEC.md#L442) | Older slides with softened edges | none |
| [149](../../SPEC.md#L443) | Recent slides with sharp edges | experiment |
| [150](../../SPEC.md#L444) | Empty glacial valleys | none |
| [151](../../SPEC.md#L445) | Raised former shorelines | none |
| [152](../../SPEC.md#L446) | Partially filled lakes | proxy |
| [153](../../SPEC.md#L447) | Exposed roots of buried formations | none |
| [154](../../SPEC.md#L448) | Abandoned waterfall cliffs | none |
| [155](../../SPEC.md#L449) | Old plunge pools | none |
| [156](../../SPEC.md#L450) | Large isolated glacial erratics | none |
| [157](../../SPEC.md#L451) | Overlapping generations of erosion | proxy |
| [168](../../SPEC.md#L476) | Sediment-built deltas | experiment |
| [A01](../../SPEC.md#L482) | Alluvial fans | proxy |
| [A02](../../SPEC.md#L483) | Wetland complexes | experiment |
| [A05](../../SPEC.md#L486) | Ordinary hillslopes and rolling foothills | proxy |
| [A06](../../SPEC.md#L487) | Unremarkable river runs | proxy |
| [A08](../../SPEC.md#L489) | Simple river mouths | proxy |
| [A09](../../SPEC.md#L490) | River terraces | proxy |
| [A10](../../SPEC.md#L491) | Natural levees and backswamps | proxy |
| [A12](../../SPEC.md#L493) | Moraines and glacial outwash plains | experiment |
| [A13](../../SPEC.md#L494) | Talus cones and debris-flow tracks | experiment |
| [A14](../../SPEC.md#L495) | Coastal dunes and backshore hollows | none |
| [A15](../../SPEC.md#L496) | Tidal creeks and salt marshes | none |
| [A16](../../SPEC.md#L497) | Submerged river-mouth bars and delta fronts | experiment |

## Eight separate inspection tests

Neither navigability nor magnification certifies a scale. See the [field tests](FIELD.md), [fine failures](i4/README.md) and [local disturbance geometry](THROW.md). Original criteria apply at every site.

| ID | Required inspection |
|---|---|
| [158](../../SPEC.md#L459) | 20 km · island, ranges and watersheds |
| [159](../../SPEC.md#L460) | 5 km · valleys, ice, drainage and coast |
| [160](../../SPEC.md#L461) | 1 km · gorges, cliffs, lakes, tributaries and falls |
| [161](../../SPEC.md#L462) | 100 m · bends, pools, debris and shelves |
| [162](../../SPEC.md#L463) | 10 m · boulders, undercuts, gravel bars and cascades |
| [163](../../SPEC.md#L464) | 1 m · fractures, sediment and small channels |
| [164](../../SPEC.md#L465) | 10 cm · pebbles, cracks, weathering and small streams |
| [165](../../SPEC.md#L466) | 1 cm · minerals, grains and fine irregularities |
