# I7 · Development histories

The [closing material solve](README.md) changes which beds a river cuts through. The check integrates through the actual rock sequence before the next process modifies the ground. Fixing this calculation does not supply the missing short slopes. These islands are development cases. They do not enter the [frozen I5 pilot](../p1/RESULTS.md) or establish population probabilities.

[Full replay and viewer tests](REPLAY.md) · [cross-file verifier](../verify_checkpoint.py) · [previous solver](../i6/README.md) · [separate dry-input failure](../DRY.md)

[Offline map checks and places to visit](DELIVERY.md) · [tributary navigation](SOURCES.md) · [acceptance and missing tests](ACCEPTANCE.md)

## 321492

The [11 million year history](321492.json) ended at step 865 on 707,495 nodes. It has 110.11 km² of nonmarine ground and [four peaks with at least 150 m of prominence](321492-summits.json). Their elevations are 1,555, 1,545, 937 and 565 m. The [main coastline](321492-shore.json) is 71.01 km long on the closing mesh. This length depends on resolution.

| Original regional measure | Measured | Accepted interval | Verdict |
|---|---:|---:|---|
| Median slope, degrees | 33.07 | 26.45–44.09 | Pass |
| 90th percentile slope, degrees | 48.65 | 41.90–62.86 | Pass |
| Median elevation range over 33 × 33 cells, m | 861.25 | 759.60–1,410.69 | Pass |
| 90th percentile absolute G120, m | 47.10 | 30.65–63.65 | Pass |
| Median D8 grade | 0.260 | 0.163–0.381 | Pass |

The [gentle and steep patch tests](321492-pair.json) both pass. The largest connected gentle patch covers 19.7352 km² and the largest steep one spans 412 cells at 60 m. The large gentle extent merits caution given the [comparison islands](../p1/RESULTS.md). Potential majority grass occupies at most 3.24 contiguous ha at 60 m or 4.92 ha at 20 m in the mobile wind case.

| LINZ roughness ratio | 2 m | 10 m |
|---|---:|---:|
| Ranked sites | 0.3661 fail | 0.9351 pass |
| Random sites | 0.0871 fail | 0.2006 fail |

The [original measurements](321492-fine.json) keep the 0.5–2.0 interval. Integrating each square metre of [pixel area](321492-area.json) leaves all four decisions unchanged. At 2 m the median near-edge to interior ratio is 49.25 across 18 eligible site and slope groups. All 18 have larger residuals near edges. Much of the short-scale signal tracks the triangle boundaries. Compare [common locations](321492-fine-locations.json), [directions](321492-bearings.json) and [unchanged observation windows](321492-fixed.json) before attributing differences to a process.

### Rivers and water

The [work check](321492-work.json) covered 64,008,071 positive cuts including 12,779 contact crossings. There were zero wrong final segments and zero discrepancies above 10⁻⁸ m, down from 18,573 discrepancies on I6. Maximum error was 4.56 × 10⁻¹³ m or less. Every solve took one to six passes. The [lowest active water supply](321492-dry.json) was 74.31 m³/yr. The dry-input defect remains reproducible on constructed cases. The isolated fix was excluded.

The basal approximation still applies to 4.677 million m³ of cuts. The [process history](321492-processes.json) retains 2.092 million m³ of repeated sediment corrections over 724 steps. No date exceeded the proposed global solid residual limit. That balance does not validate local transport.

All four groundwater trials converged in 2,392, 2,085, 1,380 and 11,218 iterations respectively. The largest mapped annual outlet receives 1.501 m³/s from 7.621 km². In the channel audit all 70 adverse links above 8 cm were ponded. There were no ordinary dry adverse links at that threshold. The separate flow check found no rising water surface. The [catchment survey](321492-valleys.json) found 30 catchments of at least 1 km² reaching the sea. Both sides of all three major cols reached different streams and different outlets.

The [6.27 km route](321492-course.json) has 24 sections, five under shallow standing water. Eight support the strict valley-shape comparison. An [independent geometric check](321492-course-test.json) confirmed 104 crossings and 88 absent crossings to within 6 × 10⁻¹² m on the original surface. Valley widths above the bed are not water widths. Under the [adjacent bank rule](321492-banks.json), three of six eligible stations share at least one crystalline unit. None shares two. No sustained 30 m free fall or delta was established. [Inspection sites](321492-sites.json) are available on the map.

The final archive SHA-256 is `b82221275cafda4c984b369cd7385c3c1f1c83559d930c2a80068959662a4923`. The standalone river viewer SHA-256 is `2d052c921051a7866772e913de5ab583b50e2612deb6a5f2134f55db11f55fca`.

## 281115

The second 11 million year history also reached step 865. It has 854,464 vertices and 158.85 km² of nonmarine ground. The [three prominent peaks](281115-summits.json) reach 1,525, 1,000 and 826 m. The [main coast](281115-shore.json) is 79.30 km on this mesh.

| Original regional measure | Measured | Accepted interval | Verdict |
|---|---:|---:|---|
| Median slope, degrees | 31.46 | 26.45–44.09 | Pass |
| 90th percentile slope, degrees | 45.05 | 41.90–62.86 | Pass |
| Median elevation range over 33 × 33 cells, m | 750.92 | 759.60–1,410.69 | **Fail** |
| 90th percentile absolute G120, m | 43.37 | 30.65–63.65 | Pass |
| Median D8 grade | 0.219 | 0.163–0.381 | Pass |

Both [mixed terrain criteria](281115-pair.json) pass. The largest gentle patch has 37.3428 km² and the largest steep patch 117 cells. The median range is higher than the 740.93 m in I6 and remains too low.

| LINZ roughness ratio | 2 m | 10 m |
|---|---:|---:|
| Ranked sites | 0.2635 fail | 0.6190 pass |
| Random sites | 0.0960 fail | 0.2340 fail |

The [original samples](281115-fine.json) include a new failure at 10 m on random sites compared with I6. Compare the [same locations](281115-fine-locations.json) across both histories before assigning a cause. The [square-metre integration](281115-area.json) leaves all four decisions unchanged. All 21 comparable groups have a larger 2 m signal near a triangle edge, with a median ratio of 50.01.

### River work and limitations

The [work check](281115-work.json) covered 81,229,919 positive cuts and 20,129 contact crossings over 865 advances. The count of discrepancies above 10⁻⁸ m fell from 29,675 in I6 to zero. No final material mismatch occurred. The largest error was below 4.55 × 10⁻¹³ m. The solver used one to eight passes. The [minimum active supply](281115-dry.json) was 71.16 m³/yr. Neither island tested the synthetic dry edge case in formation.

Below basal contact, 13.942 million m³ still used an effective material. The [process record](281115-processes.json) includes 1.513 million m³ of repeated corrections over 736 dates, even with zero dates above the proposed global solid limit. The final archive SHA-256 is `74942676543c446757322945d7743ac2bc2eeb84dc50c046e34ca5d0ba057226`.

### Main river and coast

The [drainage survey](281115-valleys.json) recorded 27 catchments of at least 1 km² reaching the sea. One of two major cols led to distinct streams and separate sea exits at 8 L/s after 50 m descent. The largest annual outlet receives 3.660 m³/s from 29.041 km². The largest potential majority-grass patch spans 2.88 ha on the 60 m grid and 3.68 ha at 20 m.

Of 55 stations on the [14.04 km main route](281115-course.json), eight lie under shallow water, 24 supply a valley-width ratio and nine qualify for the stricter subset. The [independent geometry test](281115-course-test.json) confirmed 203 crossings and 237 absent crossings. Maximum difference was below 1.20 × 10⁻¹¹ m. Of nine eligible [opposite bank stations](281115-banks.json), two share one or more crystalline units and one shares at least two. No verified sustained 30 m free fall or verified newly formed delta is established.

The [survey sites](281115-sites.json) and [directional sampling](281115-bearings.json) retain the same physical surface. The base offline river viewer SHA-256 is `1b584cea15d270e78313d744c65d69b92d856e6af0e809a7d37ce7ce66576000`.

### Water and joint interpretation

The [complete 281115 packet](281115.json) records convergence in 3,143, 3,041, 863 and 14,459 iterations respectively. All 74 channel links with bed rises above 8 cm were ponded, with zero dry adverse links and no rise in hydraulic head. The field `tenfold_rejected` records detection of a deliberately corrupted runoff and flow record. The separate tenfold transmissivity trial converged on both I7 islands. No result establishes year-round discharge.

Together the histories have 145,237,990 positive cuts, including 32,908 crossing contacts. The new selection calculation removed the detected work errors. It did not produce a passing terrain. All four 2 m samples and both random 10 m samples fail, as does the 281115 regional range. Surface triangles still control much of the short-scale variation. The [fixed 281115 windows](281115-fixed.json) preserve the two observation frames. These histories provide no new independent population probabilities.
