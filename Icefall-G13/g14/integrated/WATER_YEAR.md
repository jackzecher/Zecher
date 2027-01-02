# Where is the water on an ordinary day?

Run the daily climate, snow, finite ice supply, soil and groundwater on the newly formed islands. Use the [five-year weather draw](../seasons/METHOD.md) with seed 20270101 and its original length. Use days 1–730 for adjustment, then inspect all 365 days of the third water year. Preserve initial stocks once at day 1, without a year-boundary reset. The precipitation tail is too strong in the station comparison. The sequence is a stress experiment. A dry day is one step of the model. A zero daily integral can rule out continuous flow on these paths but a positive daily integral cannot rule out interruptions within a day.

Use the annual mobile solution only to start aquifer storage, define the main river, and freeze comparison coordinates. Keep the original annual controls and archive their budgets separately. The modern shape is fixed for a hydrological experiment. Melt draws down the remaining water equivalent. Ice topography and outlet positions do not migrate with this short experiment. Groundwater uses the [implicit face balance](../transient/README.md). The annual one-way pond boundary is held at the survey level. It does not receive level feedback. This approximation is suspect where the lake empties. No falling-water claim follows from a routed daily value.

## Storage

Run the inherited disjoint pond-chain calculation and the full geometric control on the same source water. Give each connected below-sill depression one common pool and one spill vertex, retaining every tributary. Where the physical topology fails this assumption, stop that calculation and keep the failed case. Use the bed plus all surveyed ice for this control so that the survey's ice surface cannot become stored water. Count disagreement with the earlier 5 m ice convention. Use projected triangular areas and integrate only the submerged fraction as in the [lake survey](../lakes/README.md). Initially fill to sill. Use the aggregate sill face width of contributing exit links and the inherited implicit rectangular rating with 1.6 coefficient. The approximation does not resolve backwater or the downstream cross section. Log the range above and below the sill, direct ocean returns, evaporation, every discharge and change in storage. Use one storage change per depression. Do not display the inherited routed inflow through internal submerged links as surface current.

Aggregate local supply independently along the whole native river graph and at the boundary of each connected reservoir. Check their water balances on every date. Keep both wet-day and dry-day extremes, and the zero-supply controls, even in cases where only a small tributary fails. Show sensitivity to initial lake fill for the same weather and groundwater. A dry initial pool is a numerical end member with other stores held fixed.

## Map

Use the same control areas, material columns, catchments and survey coordinates as the exact final realization. Freeze all annual candidates using the 4 L/s archive floor plus all mouths, the main river and independently sampled sites before consulting weather response. Count days of nonzero flow and days reaching 8, 30 and 300 L/s. Preserve the original fall tests. Use daily values to compare ordinary channels, the first displayed points and the strongest outlet. Keep the distinction between coarse drainage paths, physically estimated storage and a resolved water surface. No additional source may be inserted at any scale. Data attached to a different raw input hash must fail.

## Inspect the routed water

Select **Water** to load the calendar at the main annual outlet. **Peak** and **Low** refer to the selected daily series. Select a river vertex to see its mean discharge on each date. Select a point assigned to a basin to see release across its sill, even when the selected point is exposed. Use **Notes** for storage and level at that pool. The **First flow** shortcut uses the highest annual discharge at a first-visible vertex under the 8 L/s convention. **Largest lake** uses storage capacity at spill. Selection always follows the terrain index. An unrecorded location is unknown, even if a neighbor or another date has a value. On smaller screens the chart replaces the station panel. Returning to the field camera leaves the overlay.

The surface calculation integrates the positive part of depth over every incident triangle. For each pool and date it inverts volume by bisection on the full three-dimensional geometry with one common head. For three dates in each archive it checks all these volumes by clipping polygons independently. An empty lake has no drawn face. Above the sill the excess storage uses a vertical-wall rating. Only the extent up to the sill is drawn. With a partially empty lake, separate lower pockets still share a modeled stage. Wetting fronts, shallow travel time and mobile pool boundaries need additional tests. All marine and reservoir stages are in metres in the island datum.

The packed daily flux has a dedicated zero and separate ranges below 8, from 8 to 30, from 30 to 300 and at or above 300 L/s. The first three positive intervals use linear bins, the last logarithmic bins with an exclusive ceiling of 4096 m³/s. Reject overflow and any preserved-cutoff classification error. Test every code and the neighbors of each threshold. Above 8 L/s require relative representation error below 0.0003. This controls encoding error only. Statistics use the original doubles. Models use a 365-day water year beginning in April. The inherited annual conversion uses 31,560,000 seconds. Each daily volume uses 86,400 seconds.

## Reproduction

Start from the full [I2 or I4](TREATMENTS.md) history, annual factor-one mobile supply, cover and frozen site registration, never another island's state. Use separate subdirectories for each history. If a base map has already been generated, use it directly. The calendar cannot overwrite an existing run. No network is needed to use the final HTML.

```bash
d=g14/integrated
python -B "$d/test_pool.py"
python -B "$d/test_gauge.py"
w="$W/pond"  # or "$W/head"
s=321492     # also run 281115
python -B "$d/atlas.py" "$w" "$s"
python -Bu "$d/year.py" "$w" "$s" season --steps 1095
mkdir -p "$w/gauges"
g="$w/gauges/${s}_seasona"
python -Bu "$d/hydrograph.py" "$w" "$s" season "$g"
python -Bu "$d/atlas.py" "$w" "$s" --season "$g" --out "$w/scenes/${s}_calendar.html"
python -Bu "$d/test_water_browser.py" "$w/scenes/${s}_calendar.html" "$g" "$w/previews/${s}_desktop"
python -Bu "$d/test_water_browser.py" "$w/scenes/${s}_calendar.html" "$g" "$w/previews/${s}_mobile" --mobile
```

Use ATLAS_BROWSER as in [the field test](FIELD.md). To replay the eight-day software pilot use I2 321492, label trial, a fresh output directory, and 8 steps. The pilot cannot speak for the third year. The island ledger checks account for direct aquifer discharge into the sea separately from terrestrial mouths. No below-sill vertex reports an internal surface current. The [additional dry-day audit](DRY_BALANCE.md) preserves every original ratio flag.

## Eight-day software check

The I2 321492 [pilot record](pilot.json) covers 21,663 stations and 208 reservoirs. The basin network and first eight ledger entries matched the longer run byte for byte. The main outlet ranged from 0.09037 to 3.04867 m³/s, compared with an annual value of 2.14336 m³/s. The maximum daily difference at the ocean after including direct seepage and any sea sill was 6.99 × 10⁻¹⁰ m³. End-level recovery on 9,753 faces gave a worst independent polygon discrepancy of 5.83 × 10⁻¹⁰ m³ on the first, middle and last dates. The greatest calculated rise above sill level in the rating was 0.594 m.

Three independent software tests check all 65,536 discharge codes, inferred levels on 525 single-face cases including ties and thin wedges, and deliberately broken ledger entries. The first pilot reader incorrectly assumed at least twelve days. It now groups actual weather months, including short or partial months. The first stage test fixture omitted the area needed for the excess-head report. It now supplies the exact area from the clipping calculation.

On the same pilot file, Chromium decoded the station values, switched days, played and paused, inspected the largest pool and revisited the annual river and formation record in both the desktop and narrow touch layouts. The desktop test also restored the selected day and place from local storage after reload. The first framing placed land under the chart. The corrected calculation left 28.6 and 105.7 CSS pixels between the lowest projected land vertex and the chart. Startup took 9.26 and 6.48 s on a shared software renderer. Emulation and one startup on each layout cannot verify real device performance.

## Independent comparison of starting volumes

Keep the original solutions, including the empty-start arm. Archive the maximum absolute daily difference in each channel and in each pool. Compare the 8, 30 and 300 L/s screens without substituting one arm for another. In particular inspect the deepest and largest pool separately at all three year ends and during every day in the third year. This decision followed seeing the large day 365 difference on I4 281115. Recover the dry-start sill releases using the actual archived dry storage before each step, common external inflow (subtract upstream full-start releases), dry upstream releases and potential loss. Verify each end volume and each gauge by independently routing the difference in sill release. Reject the reconstruction on disagreement. Report a separate count of affected gauges outside reservoirs, excluding the sea and ice. Empty or full refers only to the beginning of the first year. This comparison does not vary the groundwater boundary.

## Paired surveys in the field atlas

Open **Water**, then **Largest lake** and **Notes**. **Full** and **Empty** refer to lake volumes at the start of the simulation, two years before the first displayed day. The graph, flow lines, storage polygons and ocean discharge all follow that switch. **Biggest gap** selects the archived exposed channel with the largest absolute daily difference and the date with the largest difference at displayed precision. When the exposed gauge records agree exactly, the button reads **No flow gap**. Potential leakage is always shown as a separate [annual sensitivity](LEAKAGE.md). Click a pool to check for the warning. The absence of a warning does not confirm uninterrupted flow.

The empty-start archive uses sparse differences of encoded gauge values. The full and empty arrays are checked against the same daily warning classes. Stored lake volumes are separately archived. The model did not save empty-start releases for each pool individually. [Reconstruction](twin.py) takes the measured full-start input less the full-start releases arriving from upstream. It adds reconstructed upstream empty-start releases, applies the existing daily loss demand and implicit rating and checks the result against the saved daily volume. For every date it follows each spill to the next pool or the sea and tests its contribution to the flow difference at every archived vertex. The existing daily solver, pressure tests, terrain and calendars remain unchanged.

| Third-year daily measurement | [I2 281115](i2/281115-year.json) | [I2 321492](i2/321492-year.json) | [I4 321492](i4/321492-year.json) |
| --- | ---: | ---: | ---: |
| Minimum at main outlet, m³/s | 0.499 | 0.179 | 0.137 |
| Median, m³/s | 1.738 | 0.927 | 0.642 |
| Maximum, m³/s | 80.839 | 33.099 | 34.345 |
| Highest annual first-flow station, days at 8 L/s | 218 | 320 | 191 |
| Same station, days at 30 L/s | 103 | 235 | 80 |
| Same station, days at 300 L/s | 2 | 38 | 4 |
| Total absolute lake volume difference at day 365, m³ | 0.356 | 0 | 354.328 |
| At days 730 and 1095, m³ | 0 | 0 | 0 |
| Largest third-year flow difference by initial storage, m³/s | 0 | 0 | 0 |

On I4 321492, 971 of 21,731 exposed monitored stations reached 30 L/s on every day. None reached 300 L/s on every day. At the main outlet 286 days reached 300 L/s. The wettest daily value comes from synthetic weather with an overly strong tail. All 365-day values are archived means for the third year only. These counts do not test waterfall stability. Initial storage on I4 281115 must be assessed independently because at day 730 its largest lake still differs by more than 45 million m³ between treatments.

## Build with both comparisons

Start with the commands above through the 1,095-day run and [wind replay](THROW.md) on the same I4 root. Here `w` is the I4 directory. The example labels match the archived run, and existing files must be retained. Create the base atlas before the daily encoder.

```sh
d=g14/integrated
mkdir -p "$w/gauges"
f="$w/wood/$s"
h="$w/gauges/${s}_seasona"
t="$w/gauges/${s}_twinb"
python -Bu "$d/hydrograph.py" "$w" "$s" season "$h"
python -Bu "$d/twin.py" "$w" "$s" "$t"
python -Bu "$d/leak.py" "$w" "$s" "$w/audits/$s/leaka.json"
python -Bu "$d/stormpack.py" "$w" "$s" mesh2 river4 "$f/view1"
o="$w/scenes/${s}_both2.html"
python -Bu "$d/atlas.py" "$w" "$s" --season "$h" --twin "$t" --leak "$w/audits/$s/leaka.json" --ground "$f/view1" --out "$o"
python -Bu "$d/test_water_browser.py" "$o" "$h" "$w/checks/$s/water"
python -Bu "$d/test_water_browser.py" "$o" "$h" "$w/checks/$s/water-small" --mobile
python -Bu "$d/test_storm_browser.py" "$w" "$s" "$o" "$w/checks/$s/ground"
python -Bu "$d/test_storm_browser.py" "$w" "$s" "$o" "$w/checks/$s/ground-small" --mobile
```

Only run an encoder or leakage test once for a particular destination. Reuse an identical existing packet when assembling the map. Any seed, stage, network or compression identity conflict stops assembly. Browser checks require Playwright, Chromium with WebGL 2 and an offline file URL. The narrow viewport is an emulation and supplies no physical device performance evidence.

## A large basin still remembers its starting stage

[281115 on I4](i4/281115-year.json) completed the same 1,095 days. Full and empty refer only to initial lake storage. Both cases start with the same aquifer, snow and ice and receive identical synthetic weather. The difference in total lake volume decreases from 75.865 million m³ at the end of year one to 45.462 million at year two and 9.057 million at year three. Daily routing from different initial stages is **still different** throughout the third year.

| Third-year quantity | Full start | Empty start |
|---|---:|---:|
| Main outlet daily minimum, m³/s | 0.382 | 0.326 |
| Median | 1.710 | 1.078 |
| Mean | 3.356 | 2.202 |
| Maximum | 54.902 | 38.632 |
| Exposed stations always at or above 30 L/s | 2,413 | 2,344 |
| Largest basin, days with overflow | 365 | 0 |
| Largest basin, final stored million m³ | 108.849 | 99.852 |

The largest basin is number 240 on the map, zero-based index 239, spill vertex 402360. It has 108.770 million m³ of capacity to its sill. The wet storage can exceed that when discharge through the sill is finite. The dry trajectory is still below capacity. The maximum instantaneous difference in mean daily discharge is 19.873 m³/s at a monitored exposed site and 16.271 m³/s at the principal outlet. Of 29,506 exposed gauges, 351 differ by over 1 L/s on at least one day. The count meeting the threshold differs at 69 stations across 14,472 station-days at 30 L/s, and at 308 across 24,448 station-days at 300 L/s. First-flow vertex 514874 meets the 8, 30 and 300 L/s thresholds on 273, 158 and 19 full-start dates.

The daily rating reaches 8.07 m of surcharge at its most extreme basin. The storage relation has vertical sides above the sill. The map clips the water footprint to the surveyed spill extent. Neither the floodplain extent nor potential extra outlets are resolved by this approximation. The two starts are sensitivity cases. No natural lake level or long-term persistence estimate is inferred.
