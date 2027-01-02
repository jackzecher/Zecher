# Independent reconnaissance for inventory row 4

## Fixed before retrieving the island list and counting peaks

**Which islands have prominent summits at different heights?** Use the British Marilyn definition of at least 150 m of topographic prominence. Set the second criterion to 50 m or more between the highest and lowest of those summits on the same island. This round number is a proposed separation for this investigation, not part of the original tests. Also show the number of qualifying summits, their height distribution and whether there are two regardless of spacing in height. Report heights, col elevations and drops when available. Count ties only once within a contiguous summit. Compute the indicator both among all islands and among those whose highest point reaches 150 m, including the share with that exposure.

Use the complete list of Scottish marine islands with published area from 50 through 300 km² inclusive, joined at high water. Treat land connected only by a constructed crossing as separate. Use tabulated geographic islands, excluding inland, intertidal fragments and artificial reclamation. Include uninhabited islands. Preserve the counts separately for islands off the northern and western coasts, and identify outliers in geology and relief. This is a finite maritime, formerly glaciated comparison population. It is a reference for the observation method, **not** a matched sample of active continental uplifts in the South Pacific. Different rock, uplift, climate and time since glaciation can change both height and number of summits. No geological setting is to be selected by peak counts. No island may be removed for lack of accessible data.

Seek a complete geographic roster and a comprehensive topographic prominence inventory, then cross-check highest points and positive and negative determinations separately. Heights below 150 m exclude a qualifying peak by definition. Unknown peak coverage on higher ground remains unknown. Resolve disagreements explicitly. Give bounds assuming all unresolved are negative and then all positive. Count islands as units. Do not pool peaks as independent samples. Show results by geographic group to expose regional dependence. This finite enumeration has observation uncertainty, not sampling error within the roster. Do not extend it beyond the roster. Check sensitivity to a 10 m uncertainty on the drop and on each individual summit height if the inventory supports this. Record censoring close to threshold. Do not infer an unseen summit from a blank.

For the two I4 development worlds, use only the largest contiguous nonmarine piece by projected area on the native triangulation at the present. Use terrain elevation including sediments, excluding standing water and ice thickness. Keep separate ocean islands out of the main summit count. Activate vertices in descending elevation. Join components along every exposed edge, recording the first col to higher ground for every losing component. The overall summit has sea level as its base. Check plateaus, negatives, threshold equality, isolated islands and translation / order using an independent maximin path calculation. Check the area band and cutoff sensitivities. Record the horizon of observation and do not claim submesh accuracy or a survey of fine spires.

The generated sample is two pre-existing test cases. Report them individually. Do not infer a generator rate or score equivalence from them. No reserved seed, fitted margin, independent-site inflation or population pass. Reference measurements are for this survey alone, with no generator feedback. Other inventory rows retain their evidence requirements.

## Results of the [predeclared test](https://github.com/jackzecher/Zecher/blob/490143a0d383736833a8dd0008594891e68566c5/Icefall-G13/g14/integrated/PROMINENCE.md)

**Five of eleven real islands (45.5%)** have a pair of qualifying summits. Seven of eleven have enough elevation even for one such summit. Among those seven, five have a pair (71.4%). The western count is 3/7 overall and 3/4 among those high enough, the northern count is 2/4 and 2/3. Weight each listed island equally. These are descriptive fractions for this finite roster. All five with multiple qualifying peaks also clear the 50 m height difference. Three clear a joint 160 m drop and 70 m difference. Six clear 140 m and 30 m using the known near misses. The range 3–6 is a threshold sensitivity, not a confidence interval. Removing a borderline summit can change both the count and the range. See the [data](isle_sample.csv) and [calculations including col heights](isle_sample.json).

| Island | km² | Group | Summit heights at ≥150 m prominence in m | At least 50 m apart |
|---|---:|---|---|---|
| Barra | 58.75 | W | 384, 332, 206 | Yes |
| Benbecula | 82.03 | W | None | No |
| Bute | 122.17 | W | 278 | No |
| Coll | 76.85 | W | None | No |
| Hoy | 134.58 | N | 481, 435, 399 | Yes |
| Raasay | 64.05 | W | 444, 254 | Yes |
| Rùm | 104.63 | W | 812, 781, 702, 571, 304 | Yes |
| Sanday | 50.43 | N | None | No |
| Tiree | 78.34 | W | None | No |
| Unst | 120.68 | N | 284, 216 | Yes |
| Yell | 212.11 | N | 210 | No |
| [I4 281115](i4/281115-summits.json) | 160.17 | Dev | 1518.6, 1319.2, 958.9, 847.1, 823.8, 208.8 | Yes |
| [I4 321492](i4/321492-summits.json) | 110.98 | Dev | 1519.3, 1505.2, 373.1 | Yes |

The generated main pieces show ranges of 1,310 m and 1,146 m against a largest observed span of 508 m. Both generated outcomes remain positive in both sensitivities. In the second case the two high peaks differ by just 14 m. Its lower summit is essential to this result. The current worlds are much taller than anything on this external roster. There is **no common support near the simulated highest elevations**. Neither the 2/2 nor the contrast with 5/11 estimates excess production for the intended setting. No population pass, failure or island tuning follows.

### Independent evidence and qualifications

1. Compare the [Transport Scotland island area appendix](https://www.transport.gov.scot/media/43453/meeting-papers-october-2018-12-islands-passport-paper-islands-transport-forum.pdf) to the [geographic table](https://en.wikipedia.org/wiki/List_of_islands_of_Scotland) including islands without residents. Retain only marine islands. The [uninhabited size check](https://nsip-documents.planninginspectorate.gov.uk/published-documents/EN010125-002467-20.5%20Guillemot%20and%20Razorbill%20Compensation%20Secondary%20Shortlist%20Site%20Refinement%20Report%281%29.pdf#page=15) is below the cutoff. The 14,318 ha administrative Hoy entry includes South Walls. Use geographic Hoy separately at 13,458 ha. Either choice is inside. South Ronaldsay at 49.80 km² and North Uist at 303.05 km² are outside. No island is omitted for a missing observation.
2. Compare [Dawson's counts by island](https://www.rhb.org.uk/marilyns/rhb199207.htm) with the [2018 DoBIH table](https://en.wikipedia.org/wiki/List_of_Marilyns_in_the_British_Isles) at the listed Ordnance Survey grid references. The former uses Rhum for Rùm. Use the latter frozen heights and drops for scoring. See the [present definition](https://www.hill-bagging.co.uk/hill-list/the-marilyns/) and [near misses](https://www.rhb.org.uk/submarilyns/submarilyns.htm). The counts agree for all eleven. These sources share a classification lineage. They cannot independently establish the false-negative rate. This is an inventory version, without claims about subsequent survey revisions. Heights of cols are arithmetic differences, not new surveys.
3. Checks on positives include [Barra](https://www.graupel.org.uk/hill_details.php?searchHill=1631), [Hoy](https://www.orkney.com/things/leisure/walking/cuilags-old-man-of-hoy-rackwick), [Raasay](https://www.graupel.org.uk/hill_details.php?searchHill=1238), [Rùm](https://www.isleofrum.com/things-to-do/walk/) and [Unst](https://www.walkhighlands.co.uk/sub2000/valla-field-unst). Negatives include single peaks on [Bute](https://www.ettericksmiddy.co.uk/content/about-the-isle-of-bute) and [Yell](https://www.walkhighlands.co.uk/sub2000/hill-of-arisdale-yell) and limited elevation on [Benbecula](https://outaboutscotland.com/reuval-benbecula/), [Coll](https://visitcoll.co.uk/DS/documents/Coll_Dark_Sky_Application.pdf#page=3), [Tiree](https://www.isleoftiree.com/attractions/146269-ben-hynish) and [Sanday](https://www.orkney.gov.uk/uploads/documents/Planning-and-building/Land-development-planning/Planning-policy-advice/landscape-capacity-study-for-wind-energy-in-orkney_compressed.pdf#page=89). The geographic roster gives 383 instead of 384 m for Barra, 443 instead of 444 m for Raasay, 205 instead of 210 m for Yell and 106 m on Coll versus 104 in the local account. None changes the decisions. No classification is missing in the catalogues, so assigning unknowns either way still gives 5/11. Independent imagery, field verification and matched-resolution validation of positive and negative detections remain outstanding. The evidence cannot bound systematic omissions.
4. W includes the Hebrides and Bute, N the Orkney and Shetland groups. See [climate context](https://www.metoffice.gov.uk/api/assets/file/northern-scotland_-climate-met-officepdf?prefix=assets#page=6), [Outer Hebrides ice and basement](https://www.nature.scot/sites/default/files/2021-08/NatureScot%20LCA%20Review%20-%20OUTER%20HEBRIDES%20-%20Landscape%20Evolution%20and%20Influences%20-%20pdf%20-%20August%202021%20%28A3518472%29.pdf#page=9), [Rùm volcanism and ice](https://www.nature.scot/rum-nnr-management-planning-documents) and [Hoy sandstone and volcanic units](https://earthwise.bgs.ac.uk/index.php/Upper_Old_Red_Sandstone_of_Orkney). This combines diverse settings and related island groups. There is no island-specific matching for climate, lithology, age, erosion, ice or survey resolution. The only shared selection variable with the modeled islands is the area band.

### Reproduction

For each simulated island use native control areas to determine which connected piece is largest. Sweep all its vertices, treating exact summit ties by lowest index. Clip a negative escape level to sea. Repeat the escape search at each recorded col, excluding then including that exact height. A path to an older summit must exist only in the inclusive search. [Independent tests](test_summits.py) check all sites of 100 small random graphs and reordered copies against an all-pairs bottleneck calculation, plus plateaus, equalities, a masked island, submarine terrain and a vertical shift. All three groups pass.

```bash
d=g14/integrated
python -B "$d/test_summits.py"
python -B "$d/isle_sample.py" "$W/isle_sample.json"
cmp "$W/isle_sample.json" "$d/isle_sample.json"
for s in 281115 321492; do
    python -B "$d/summits.py" "$W/head" "$s" "$W/$s-summits.json"
    cmp "$W/$s-summits.json" "$d/i4/$s-summits.json"
done
```
