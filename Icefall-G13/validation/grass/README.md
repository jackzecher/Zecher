# Why lowland grass is scattered

**Finding.** Wet, mature conditions favour woody cover. The model confines majority grass to a narrow groundwater range that occurs in scattered patches. Block averaging then removes every majority-grass cell. I reproduced the grass statistics in both the [281115](../../evidence/maturity/281115-stage6/survey.md) and [321492](../../evidence/maturity/321492-stage6/survey.md) surveys and found no mask or classification error. One timing defect limits what the model can demonstrate.

| Present-day gentle lowland | 281115 | 321492 |
|---|---:|---:|
| Area at 60 m, km² | 57.384 | 32.908 |
| Median rainfall, m/year | 2.87 | 2.49 |
| Zero modeled drought | 98.3% | 97.9% |
| Forest / shrub / wetland | 45.6 / 12.2 / 27.2% | 49.2 / 12.0 / 23.8% |
| Mean grass cover | 11.8% | 10.6% |
| Largest majority patch at 20 m, km² | 0.0040 | 0.0024 |
| Maximum grass fraction at 60 m | 48.0% | 43.7% |

[Habitat](../../engine/habitat.py) assigns grass the space left after forest, marsh and shrubs. Suppressing only forest closure in a diagnostic copy leaves shrubs competing and produces just 0.0396 and 0 km² of majority grass at 60 m. Suppressing both woody types gives 45.52 and 27.05 km². These controls isolate competition without changing the production runs.

**Fragmentation.** On both islands, every native node contributing to the gentle mask with at least 50% grass has a modeled water table 14–42 cm deep. Only 14.0% and 12.7% of their contributing neighbours also reach 50% grass. The [head calculation](../../engine/watershed.hpp) routes recharge to one downstream node. Across 44.9% and 48.4% of those neighbour comparisons the modeled depth changes by over 28 cm. Such sharp local contrasts need a check on alternate meshes before treating the patch sizes as real.

**Timing defect.** [Standard runs](../../run.py) end with 400-year steps. The [standard test site](../../engine/test_habitat.py) reaches majority grass only in years 3–17 of an annual sweep from age 0 through 500. Every contributing node has both disturbance ages either zero or at least 400 years. The scar clock tracks slide erosion and the flood clock resets on individual overbank deposits over 5 cm. These clocks cannot represent short recovery windows or the full history of exposed land. Last-step resets affect only 1.14% and 1.71% of the mask. Assigning those nodes 100% grass gives largest 60 m patches of 0.144 and 0.1368 km². These are upper bounds for changing the timing of just those resets.

[McGlone (2001)](https://newzealandecology.org/nzje/2113) describes patchy grass in moist pre-settlement South Island forest. [Buxton et al. (2008), p. 6](https://www.doc.govt.nz/documents/science-and-technical/drds294.pdf#page=6) also describe open wet or frosty alluvial flats. These analogues support the broad tendency. The predicted absence of extensive meadows remains unvalidated.

Run `python -B validation/grass/diagnose.py` from G13 with both release states and timing files. [281115 results](281115.json) and [321492 results](321492.json) weight native-node statistics by interpolation contributions to eligible 60 m cells. The neighbour statistic weights each such source node, then gives its eligible neighbours equal shares.
