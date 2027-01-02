# What stays in place between two wave attacks?

[Plan](T16.md) · [Observation code](track16.py) · [Measurements](piles/) · [Debris law](DEBRIS.md) · [Independent full-history report](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8291574648)

**The volume in place can be large while the exposed area shrinks.** On these histories, dividing the step in half did not increase the summed minimum volume lost from fresh debris footprints in the immediate spreading operation. This does not settle the origin of the extra land loss in the independent engine. That comparison changed a much later period, and the present test stops tracking each pile at the next attack. Old debris can subsequently move. Only retained depths are measured, without tracking wave access to the next cliff.

The two 120 m islands are followed for the same 325,000 years. The rock interface independently identifies each new failure. Before following a site, verify the count, original column cut, broken rock, placed material and remaining stock against that attack's recorded totals. Match all 832 complete T12 updates, including the full bed digest and accounting, during passive replay. Six small column tests include partial removal, burial and a sea-level rise with unchanged sediment.

## How much of the local deposit survived?

Each line below omits the final cohort, which has no subsequent attack. Counts are collapse events. A location can contribute more than once. Stock is loose volume left after waves complete their attack, in million m³, including any old cover in the collapsed column. Spread is the percentage of that stock that could no longer fit at those sites after the immediate loose spreading operation. The range at the next attack is evaluated just **before** waves act again.

| Island | Steps per 25 kyr | Fraction kept | Events | Stock | Spread loss | Local stock remaining | Still above sea |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 8 | ½ | 13,097 | 334.31 | 10.22% | 88.00–88.44% | 53.00% |
| | 8 | 1 | 11,828 | 720.32 | 4.55% | 93.01–93.15% | 70.58% |
| | 16 | 1 | 11,408 | 811.42 | 3.58% | 95.13–95.23% | 84.22% |
| 321492 | 8 | ½ | 14,146 | 296.31 | 3.75% | 94.74–95.57% | 54.92% |
| | 8 | 1 | 12,378 | 560.57 | 2.45% | 95.72–96.02% | 68.85% |
| | 16 | 1 | 11,802 | 684.58 | 2.01% | 96.89–97.07% | 85.06% |

The last column uses the summed area initially above the attack's waterline. Count how much is above the next sea level at the end of the following land calculation. A buried pile counts if the ground there is high enough. At full retention with eight updates, measuring instead the minimum remaining height above the **original** level, capped by the initial height at every site, gives 95.28% and 97.60% of the original exposed **volume**. The area fraction and the volume fraction have different denominators. Neither measures the duration of wave shielding.

At each process boundary the maximum carried stock is capped by the local loose volume. The lower estimate removes fresh material first from each net loss. No fresh credit is ever given for net additions to the column. Both estimates assume the net change represents a single transfer. Internal exchange, sorting or simultaneous removal and replacement within a process could violate this assumption. The method cannot measure the fate of individual grains.

## Finer steps

The fine calculations observe half as many years to the next wave. Include the last cohort when summing only the immediate spread, which is available for every step. The minimum loss summed over the full 325 kyr changed from 33.16 to 29.25 million m³ and from 14.07 to 14.00 million m³ at full retention. The amount still present just after the final wave, excluded from next-wave comparisons, was 92.53 and 75.00 million m³ at eight and 66.23 and 44.83 million m³ at sixteen. For the half-retention pair it was 43.63 and 37.42 million m³.

## Reproduce

Use the [atlas](RIVER_ATLAS.md#rebuild) and [debris build](DEBRIS.md#checks-and-reproduction). The first three commands check the stored data and tests without re-running formation.

```bash
p=g14/turnover
python -B -m unittest discover -s "$p" -p test_track16.py
python -B "$p/track16.py" "$p/piles"
for seed in 281115 321492
do
  for pair in "8 1" "8 0.5" "16 1"
  do
    set -- $pair
    python -B "$p/track16.py" "$d/piles" "$d" "$d/debris" "$d/pile_${seed}_${1}_${2}" "$seed" "$1" "$2"
  done
done
```

Each file contains stage and field names, followed by rows in time order. The two examples per nonempty group are selected for the largest initial remaining volume and largest immediate loss of upper stock under spreading. Each site records bed, loose thickness, low and high remaining stock in metres. In each stage list the dry field is an area in m². The remaining fields are in m³.
