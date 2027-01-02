# Does a correct river inlet preserve downhill grade?

[Design](T14.md) · [Implementation](jet14.py) · [Field atlas](FIELDMAP.md) · [Stored evidence](arrival/) · [Original reference](RIVER_ATLAS.md)

**The terminal water balance holds. The grade improvement on both islands disappears on the finer clock.** Keep this inlet treatment experimental. It addresses a water-direction inconsistency and changes real terrain. It does not resolve time sensitivity.

The reference is T11 at the **same** clock over 3.025 to 2.700 Ma on the 120 m mesh. At a productive tide the jet uses water still arriving on dry links, including water diverted around a new bar. Water already surrounded by sea contributes no preferred direction. The test still leaves upstream drainage unchanged between land solves. No change to bank erosion or cliff retention is included.

| Island | Steps per 25 kyr | Active, atlas → trial | Original links, atlas → trial | Wave rock, km³ | Supply changed, % of load | Largest immediate bed effect, m |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 8 | 1.028 → 0.963% | 13.866 → 13.408% | 2.496 | 13.08 | 34.46 |
| 281115 | 16 | 0.591 → 0.530% | 15.430 → 13.003% | 2.164 | 19.57 | 37.39 |
| 321492 | 8 | 1.812 → 1.765% | 17.117 → 16.686% | 2.707 | 8.29 | 12.52 |
| 321492 | 16 | 0.861 → 0.862% | 17.134 → 17.707% | 2.409 | 13.58 | 11.28 |

The two warning columns retain the [atlas definitions](RIVER_ATLAS.md). Both flag links rising downstream by more than 8 cm. The first pools flow along each update's opening network. The second scores the original T1 routes at the end. A low active warning can hide loss of old channels. The reference island for each row has exactly the same opening terrain.

Supply changed measures the sediment at inputs with a change in discharge or its directional components, divided by the total sediment sent to the plume. It includes material from waves. The immediate bed effect compares the two deposits on the very same incoming ground before subsequent spreading. Across all 624 advances the disabled kernel matched the original terrain, loose column and eight accounting entries exactly.

On 281115 no water had to take a new route through dry land. Submergence of formerly active donors still changed the inlet. On 321492 the redirected volume fell from 140.58 to 6.00 km³ at finer steps. Sediment entering a newly directed inlet fell from 17.23 to 0.177 million m³. None of these totals represents a measured modern flow.

## Follow the same land

At eight steps, the largest final bed changes versus T11 are 117.50 and 145.74 m. At sixteen they are 101.62 and 159.86 m. At sixteen, 24.95 and 23.44 km² of land in either closing survey change by more than 10 m. On the corresponding fine atlas river, the largest changes are 23.13 and 49.99 m. The outlet inheriting the largest share of the original main catchment drains 86.82% and 67.31% of that original area. These are tests of a whole history after feedback, far from just the last deposition.

At the two worst vertices of the original atlas refinement test, changing only the plume moves the **fine** terrain by +0.022 and +0.016 m. Comparing the trial at eight and sixteen still gives 196.95 and 360.69 m at those points. The [bank question](T15.md) remains.

The n=8 coast records compare T11 with T14 at eight. The n=16 coast records compare T14 at eight with T14 at sixteen. The separate fine records compare T11 with T14 at sixteen. The original time step was 3,125 years and the finer step 1,562.5 years. The number of draws and meteorological updates can change on refinement.

## Limits and checks

Seven inlet tests passed. Across the four histories, the largest relative whole-step solid discrepancy was 1.30 × 10⁻¹¹ or less. The sum of absolute discrepancies in water attribution at all outlets in any one update stayed below 0.000131 m³. The independent annual surveys at four dates per trajectory closed within 0.00000136 m³. The inherited clipping ledger is nonzero. It totals 16,693 and 10,517 m³ at eight, 8,669 and 8,521 m³ at sixteen. No conservation check cancels that failure. The flow surveys do not demonstrate continuous discharge. No population tests or held-out seeds.

## Reproduce

Run from Icefall-G13. For read-only checks use the first four commands. For the full calculation, continue with a fresh output directory d and the [atlas prerequisites and reference histories](RIVER_ATLAS.md#rebuild). Keep assertions enabled and use one simulation process at a time.

```bash
p=g14/turnover
python -B -m unittest discover -s "$p" -p test_jet14.py
python -B "$p/record14.py" "$p/arrival"
python -B "$p/same16.py" arrival "$p/arrival"
python -B "$p/jet14.py" build "$d/jet14"
for seed in 281115 321492
do
  base="$d/island${seed}_8"
  for n in 8 16
  do
    key="flow14_${seed}_${n}_1"
    python -B "$p/jet14.py" run "$d/jet14" "$d" "$d/$key" "$seed" "$n" 1
    python -B "$p/network11.py" "$d/$key" "$seed" "$d/$key/water" 320 326 331 332 > "$d/survey$key.log"
    python -B "$p/record14.py" "$d/arrival" "$seed" "$n" "$d/$key" "$base" "$d/survey$key.log"
    base="$d/$key"
  done
  python -B "$p/same16.py" arrival "$d/arrival" "$seed" "$d/island${seed}_16" "$base"
done
```

The fine comparison also checks every update against its committed JSON. A changed native math build may diverge and should be reported separately.
