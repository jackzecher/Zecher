# Six new islands · I5 pilot results

**Six complete terrain histories. Four usable annual water surveys. No island passed either original 2 m check.** The [registered experiment](../PILOT.md) measures a fixed generator setting. Its six draws are separate from the development pair and from both reserved regression series. The observation counts below describe this pilot alone.

[All 30 estimates and island measurements](TABLES.md) · [Band comparisons](GROUPS.md) · [Water failures](STAGE.md) · [Basin shapes](../BASINS.md) · [Reproduction](README.md) · [Private map assembly](MAPS.md)

## What emerged

Every island had multiple prominent summits of different heights, a gentle patch, a steep patch, both kinds on the same map, multiple terminal catchments of at least 1 km² and evidence of recent and earlier exposed slope failures. These are six separate observations per island, including the joint one. The largest connected gentle patches ranged from 7.18 to 35.01 km². The six catchment counts were 25, 22, 32, 24, 34 and 24.

In the four completed annual surveys the wetter quarter had greater stream density, at least one qualifying pass reached two separate streams, the largest connected grass patch exceeded a hectare and the grass and mixed terrain proxies coincided. On the 60 m grid the largest patches were 1.08, 12.24, 2.88 and 2.88 hectares. They represent potential cover. They do not establish persistence or accessibility. The last two annual surveys stopped at [five shallow-water vertices](STAGE.md) in total. Neither survey was replaced.

| Whole-island results | Observed | Unknown | Possible six-draw share | Marginal exact 95% envelope | Simultaneous 95% envelope |
|---|---:|---:|---:|---:|---:|
| Each of the six complete questions | 6 of 6 | 0 | 100% | 54.07–100% | 30.68–100% |
| Each of the four water-dependent questions | 4 of 4 | 2 | 66.67–100% | 22.28–100% | 8.96–100% |

Each row groups identical counts. The uncertainty calculation treats islands as the independent unit. The six questions in the first row include features that are dependent by construction. No multiplication into 36 independent draws is justified. The wider envelopes protect all 30 estimates, including setting frequency and the outcome given a setting. The [separate recount](../recount.py) checked all 30 estimates from the raw measurements and finite binomial sums. The [summary](summary.json) binds all six packet hashes.

## Where the simulation fails or remains unresolved

* Only islands **1 and 5** passed all five regional tests. Island 2 missed the high slope percentile. Islands 3, 4 and 6 missed the local elevation range. Island 4 also missed the drainage gradient. All passed the mixed patch test.
* The three ranked and three randomly selected patches per island yielded **0/12** passing group comparisons at 2 m. At 10 m, the ranked groups passed on all six and the random groups on 1 and 4 only. The [independent pixel calculation](../PIXELS.md) is on the two separate development histories. It cannot replace these results.
* No recorded step exceeded the stated solid budget residual limit, yet deposition corrections occurred on 648–779 steps per island. The balance alone does not verify the process. The frozen I5 model predates the I6 sheet experiment and the I7 river work. No change to those experiments can repair these observations retroactively.
* In the common height and area bands the median largest gentle patch was 17.19 km² versus 1.67 km² among 21 real islands. The median gentle share of dry land was 21.59% versus 6.52%. Height, climate, ice and material histories still differ. Real comparisons are descriptive, and satellite cover is distinct from potential habitat.
* Of the 176 geographic entries, **zero have verified probabilities** under [G06](../../../SPEC.md#generator-and-population). Six draws, missing annual measurements, incomplete reference matching, incomplete detection validation and the absence of justified equivalence margins all matter. No result here establishes a substantial continuous waterfall, a delta or the realism of fine relief.

## Reproduce the tables

After the [draw and observation recipe](README.md) let `p` contain the six packets and their newly generated summary. The reports are exclusive writes. The [separate reference script](../group_context.py) documents the external groups used for context.

```sh
d=g14/integrated
python -B "$d/recount.py" "$p" "$p/summary.json"
python -B "$d/survey_tables.py" "$p" "$p/summary.json" "$p/TABLES.md"
python -B "$d/sample_groups.py" "$p" "$p/summary.json" "$p/GROUPS.md"
python -B "$d/stage_audit.py" "$w" "$p" "$p/stages.json"
```

The [alignment comparison](../BASINS.md) was specified after four draws were visible and before their basin alignment. Its shape and profile summaries are exploratory.
