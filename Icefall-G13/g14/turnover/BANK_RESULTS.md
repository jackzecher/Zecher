# Smaller bank cuts do not guarantee a stable river

[Plan](T15.md) · [Kernel](bank15.py) · [Accounting](record15.py) · [Fine comparisons](banks/precise/) · [Original atlas](RIVER_ATLAS.md)

**Retain the original bank rule as the reference.** The candidate did not preserve the original channels better on either island at either clock. It changed many local elevations. On one island it removed most of the discrepancy at the point that motivated the test while moving the largest discrepancy elsewhere. Neither bank treatment establishes convergence.

Each calculation starts at 3.025 Ma on the same 120 m geography as T11. The coast and all other processes use the T11 laws. Each advance thereafter evolves its own material and route. Gradual uses a partial bank sweep instead of waiting for the full column to fail. Shared holds the bank-direction random number for a physical 3,125 years, across two fine updates. The directions can still change if the geometry or flow changes. Both uses the two changes together. At eight steps the shared and native draw clocks already coincide.

| Island | Updates per 25 kyr | Rule | Pooled active | Original at end | Bank volume, km³ | Rock part, km³ | Largest single bank cut, m |
|---|---:|---|---:|---:|---:|---:|---:|
| 281115 | 8 | Atlas | 1.028% | 13.866% | 2.106 | 0.601 | 238.21 |
| | 8 | Gradual | 0.954% | 15.362% | 2.856 | 0.742 | 142.36 |
| | 16 | Atlas | 0.591% | 15.430% | 2.363 | 0.637 | 221.04 |
| | 16 | Shared | 0.520% | 17.037% | 2.350 | 0.628 | 221.52 |
| | 16 | Gradual | 0.550% | 17.349% | 3.193 | 0.679 | 129.20 |
| | 16 | Both | 0.508% | 17.265% | 3.210 | 0.680 | 128.35 |
| 321492 | 8 | Atlas | 1.812% | 17.117% | 1.458 | 0.380 | 299.44 |
| | 8 | Gradual | 1.829% | 18.359% | 1.933 | 0.429 | 88.38 |
| | 16 | Atlas | 0.861% | 17.134% | 1.609 | 0.400 | 366.70 |
| | 16 | Shared | 0.831% | 17.244% | 1.576 | 0.393 | 366.44 |
| | 16 | Gradual | 0.910% | 19.519% | 2.153 | 0.410 | 83.21 |
| | 16 | Both | 0.875% | 20.554% | 2.133 | 0.409 | 56.02 |

Both warnings retain the original 8 cm downstream rise test. Active pools discharge on the opening route of each update, scoring against its closing bed. Original holds the first T1 paths and weights fixed against the last bed. Bank volumes record transfer to pending material at the channel, including repeated transport. A single cut is the net lowering at one vertex during one bank call. The original bank quantities were measured in the unchanged [T17 control replay](boundary17.py), which reproduced every atlas update.

## At the same coordinates

The largest absolute change between eight and sixteen steps in the reference runs was 201.61 m on 281115 and 360.70 m on 321492. With gradual banks it became 166.13 and 359.42 m. With gradual banks and shared draws it became 180.06 and 359.49 m. On each eight-step main river, the peak change across these three pairs was 25.70 / 40.54, 28.86 / 36.76 and 39.15 / 44.69 m respectively. The comparison follows the same vertices within each pair. The selected eight-step rivers differ across bank models.

At the original extreme point 15177, gradual banks gave elevations of 167.88 and 157.86 m. The largest discrepancy moved to 19980. At 14979, gradual banks gave 568.64 and 209.22 m. With the matched draws, the second value was 209.15 m. Changing the timing of random bank choices cannot account for that difference alone. In a same-clock test on the fine terrain, changing both bank options altered more than 10 m across 36.16 and 34.16 km² of land in either closing survey. Of each fine atlas main catchment, 65.5% and 39.3% drained to the outlet inheriting its largest share of land.

The sweep is a numerical bound. A column receiving several attacks, an accumulated credit near one or a sudden change of neighbouring channel can still produce a large cut. A running bank credit belongs to a vertex in this formulation. It does not separately resolve which face or which channel undercut it. Cumulative bank removal can include loose ground delivered from the surrounding hills.

## Exact comparisons and failures

Eight new histories, 1,456 coupled updates and 32 independent drainage surveys. Every bank call compared two compilations of the original law on exactly the same entering arrays. Their bank credit, bed, sediment, pending mass and total were identical. Independent solid and loose volume changes matched delivery. Across these treatments the maximum whole-step relative solid discrepancy was below 1.37 × 10⁻¹¹, and the largest one-year fill discrepancy was below 0.0000017 m³. Inherited clipping persists, reaching 20,157 m³ summed over the gradual 281115 history at eight steps.

The 281115 eight-step run stopped with exit 137 at 86 updates. The first 86 log rows, initial state and both intervening saved beds matched the completed repeat byte for byte. One 321492 shared run also exited 137 during setup with no rows. Serial repeats finished.

The first all-pairs comparison on 281115 failed a strict subset check in the closing survey. A 120 m outlet radius received a fraction 0.34776808412530286 of the old supply, a 1 km radius 0.3477680841253028. The additional five samples were zeros. The 1,193 positive values were identical. [Accurate sums](finebanks.py) over the actual weights gave 0.34776808412530286 for both radii. Both islands passed the original comparison checks using these sums. No ratio was clipped and no inequality was relaxed.

## Reproduce

Read the [atlas prerequisites](RIVER_ATLAS.md#rebuild) first. Use a fresh output directory d, with both T11 reference histories there. The first three commands check the committed records. The comparison requires exact native atlas and bank histories. Each run must be in a separate process.

```bash
p=g14/turnover
python -B "$p/record15.py" "$p/banks"
python -B "$p/same16.py" banks "$p/banks/precise"
python -B "$p/bank15.py" build "$d/bank15"
BANK_BUILD="$d/bank15" python -B -m unittest discover -s "$p" -p test_bank15.py
for seed in 281115 321492
do
  for pair in "8 spread" "16 spread" "16 shared" "16 both"
  do
    set -- $pair
    key="bank15_${seed}_${1}_${2}"
    python -B "$p/bank15.py" run "$d" "$d/$key" "$d/bank15" "$seed" "$1" "$2"
    python -B "$p/network11.py" "$d/$key" "$seed" "$d/$key/water" 320 326 331 332 > "$d/survey$key.log"
    if test "$1" = 16 && test "$2" != shared
    then
      set -- "$d/bank15_${seed}_8_spread"
    else
      set --
    fi
    python -B "$p/record15.py" "$d/banks" "$d/$key" "$d/survey$key.log" "$d/island${seed}_8" "$@"
  done
  python -B "$p/finebanks.py" "$d/banks/precise" "$seed" "$d/island${seed}_16" \
    "$d/bank15_${seed}_16_spread" "$d/bank15_${seed}_16_shared" "$d/bank15_${seed}_16_both"
done
```
