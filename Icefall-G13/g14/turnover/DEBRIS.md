# Does a collapsing cliff change the river?

[Physical assumptions](T12.md) · [Coupled model](candidate12.py) · [Material audit](record12.py) · [Basin tracking](pairs12.py) · [Data](talus) · [Atlas reference](RIVER_ATLAS.md)

**The cliff treatment cuts erosion, but one island still loses slightly more grade on its original river links.** All six histories start from the same T1 checkpoint per seed, 3.025 million years ago. They advance everything together for 325,000 years. No changes to the atlas or scoring rules. The control uses the T6 bar rule. The atlas used T5. Compare zero with full retention to isolate the change of cliff law.

Each collapse puts a fraction of the broken column back at the base immediately. When enough piles up to stand above sea level it shelters that face until wave action removes the exposed pile. A high cliff can create a long delay at the assumed 1.10 m attack band. Compare absolute erosion alongside sensitivity to time step. Stability at near-zero activity would be weak evidence.

| Island | Retained | Wave rock km³ | Released km³ | Active uphill | Original uphill at end | Main river km | Basin km² |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 0 | 2.248 | 3.822 | 0.870% | 17.384% | 12.65 | 29.36 |
| | Half | 1.386 | 2.393 | 0.589% | 17.205% | 20.86 | 48.76 |
| | All | 1.299 | 1.958 | 0.660% | 15.529% | 10.95 | 29.58 |
| 321492 | 0 | 2.320 | 4.179 | 1.128% | 17.211% | 12.65 | 33.51 |
| | Half | 1.336 | 2.472 | 0.936% | 17.344% | 12.40 | 27.16 |
| | All | 1.238 | 2.081 | 0.826% | 17.319% | 11.91 | 17.55 |

Active pools the opening discharge on eligible inland links where the ending downstream bed is more than 8 cm higher, divided by discharge on all eligible links across all 104 updates. Original uses the same test against interval 320 T1 paths and the ending bed. Released counts all eroded material entering marine transfer, including old loose material. Full retention placed 0.986 and 0.907 km³ in new debris piles. Waves cleared 0.173 and 0.272 km³ from those piles in their birth updates. The differences need not be present at the end because the material continues moving.

## Follow the same land when basin rank changes

Trace every inland vertex in the closing survey to its first sea vertex. Pick the receiving outlet with the largest share of the original basin's land. Measure its straight-line offset, rank among all outlets by supply, and the share of original local runoff generated on land still reaching it. Previously dry sources now beneath the sea count in the original denominator. The runoff weights stay fixed. They are diagnostic and do not imply actual discharge at that destination.

| Island | Reference → trial | Largest basins overlap | Original area to one outlet | Original source weight | Outlet offset | New rank | Same main river edges |
|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | Atlas → zero | 0.020% | 74.21% | 88.20% | 338 m | 2 | 73 / 144 |
| | Atlas → full | 0.026% | 58.15% | 63.56% | 330 m | 2 | 75 / 144 |
| | Zero → full | 89.82% | 95.05% | 98.09% | 2,571 m | 1 | 66 / 92 |
| 321492 | Atlas → zero | 47.39% | 74.61% | 85.13% | 488 m | 1 | 47 / 87 |
| | Atlas → full | 8.34% | 64.95% | 76.83% | 1,111 m | 3 | 46 / 87 |
| | Zero → full | 48.26% | 49.62% | 52.07% | 460 m | 1 | 42 / 95 |

Largest basins overlap is intersection divided by union with outlets included. Same edges counts original main-stem links that still have the same receiver. On 281115 a nearly empty intersection with the atlas largely reflects river rank. In the zero-to-full comparison, a high overlap nevertheless coexists with a large change in outlet position. On 321492 less than half the zero-control basin remains together. Terrain changes reach 57.47 and 42.70 m on the two zero-control stems.

## Checks and reproduction

All 208 zero-retention updates ran the T6 attack again on copies of the same inputs. The returned arrays, diagnostic counts and complete transfer ledgers matched. The largest relative whole-step solid residual across the six histories was below 7 × 10⁻¹². The 24 closing surveys independently checked the flood, receivers, source totals, annual fill and bed hashes. All six terminal main rivers had enough calculated annual supply to meet the next bed on each uphill link. Persistent flow remains unverified.

The first zero-retention launch for 281115 stopped at one update with exit 137 and a second attempt produced no data. The successful run reproduced the first saved update byte for byte. Six additional unit tests check the signed loose inventory and detect corrupted records. The original climatic and contact limitations remain. The data cover only two development islands and the end of stage one.

From [the atlas environment](RIVER_ATLAS.md#rebuild), check the stored records and then, for fresh outputs, build the wave kernels and integrate the three treatments.

```bash
p=g14/turnover
python -B "$p/record12.py" "$p/talus"
python -B "$p/pairs12.py" "$p/talus"
python -B "$p/debris.py" "$d/debris"
export DEBRIS_BUILD="$d/debris"
python -B -m unittest discover -s "$p"
for seed in 281115 321492
do
  atlas="$d/island${seed}_8"
  for spec in "0 0" "0.5 50" "1 100"
  do
    set -- $spec
    key="talus${seed}_${2}_8"
    out="$d/$key"
    python -B "$p/candidate12.py" island "$d" "$d/debris" "$seed" "$1" 8 "$out"
    python -B "$p/network11.py" "$out" "$seed" "$out/water" 320 326 331 332 > "$d/survey$key.log"
    python -B "$p/record12.py" "$d/talus" "$out" "$d" "$seed" 8 "$1" "$atlas" "$out"
  done
  python -B "$p/pairs12.py" "$d/talus" "$seed" "$atlas" \
    "$d/talus${seed}_0_8" "$d/talus${seed}_50_8" "$d/talus${seed}_100_8"
done
```

In the pair files, indices 0, 1, 2, 3 denote atlas, zero, half and full. The five entries for area and source are the fraction newly submerged, fraction reaching the outlet that retains the most original land, fraction reaching the largest new river, and fractions reaching outlets within 120 m and 1 km. These overlap. Do not add them.
