# I6 · Two layered histories with a failed river-work check

Both [layered histories](../SHEETS.md) ran from 11 Ma to the present in 865 advances using the [recorded build](build.json). **Neither is a valid test of whether layers improve the landscape.** The river operator used an inappropriate material law during some cuts in both histories. Keep these measurements as evidence of what the original calculation produced. Neither history enters the [I5 evaluation](../PILOT.md).

## Where the calculation fails

On 281115 the work test found 29,675 cuts with discrepancies above 10⁻⁸ m in 734 steps. On 321492 it found 18,573 in 712. The [independent work check](../interfaces/README.md) reproduces the fault on all ten captured inputs. A candidate correction passed those inputs. It has no effect on the histories reported here. The solver also used a single effective material beyond some sedimentary contacts, affecting 14.82 and 4.58 million m³ of cuts respectively. Repeated sediment corrections in the [process histories](processes.json) are a separate problem. A global volume balance cannot detect all three errors.

## What grew on these meshes

| Measure | [281115](281115.json) | [321492](321492.json) |
|---|---:|---:|
| Nonmarine area, km² | 158.625 | 111.262 |
| Highest terrain, m | 1,576.9 | 1,597.0 |
| Regional screens passed | 4/5 | 5/5 |
| Median elevation range in 33 × 33 cells, m | 740.93 | 845.25 |
| Largest gentle patch, km² | 37.0764 | 20.4156 |
| Largest steep patch, 60 m cells | 124 | 261 |
| Prominent peaks, native / 60 m survey | 6 / 5 | 2 / 2 |
| Catchments ≥1 km² reaching the sea | 26 | 30 |
| Major cols leading to distinct streams ≥8 L/s after 50 m descent | 3/5 | 1/1 |
| Largest potential majority-grass patch, 60 m / 20 m, ha | 3.96 / 6.56 | 3.96 / 6.48 |
| Closing channel bed rises >8 cm at ≥30 L/s | 130 | 76 |
| Rises in pond / ice only / ordinary dry | 130 / 0 / 0 | 76 / 0 / 0 |
| Mean inherited link warning since 2.7 Ma | 2.08% | 2.48% |

The median range fell below the 759.60 m threshold on 281115. Both islands passed the gentle and steep patch screens. Both mobile annual flow estimates converged. The tenfold transmissivity sensitivity on 281115 reached the 30,000-iteration ceiling. Its result is missing even though the total budget residual was small. The corresponding 321492 trial settled in 10,046 iterations. Annual discharge and potential habitat do not establish year-round flow or visible meadow.

* **281115** · [sites](281115-sites.json) · [peaks](281115-summits.json) · [paired terrain](281115-pair.json) · [drainage](281115-valleys.json) · [shore](281115-shore.json) · [bank stations](281115-banks.json)
* **321492** · [sites](321492-sites.json) · [peaks](321492-summits.json) · [paired terrain](321492-pair.json) · [drainage](321492-valleys.json) · [shore](321492-shore.json) · [bank stations](321492-banks.json)

With the stricter [opposite-bank support rule](../BANKS.md), only one of three eligible stations per island shared a single crystalline unit. No eligible station shared two units under that rule. The [coast survey](../ICE_COAST.md) found no direct contact with ice thicker than 5 m at the six dated coastlines of either run. Both observations are incomplete tests of the intended features.

## Roughness

Each entry gives a ratio to the original LINZ measurement for the corresponding three sites. Keep all decisions from the independent [281115](281115-fine.json) and [321492](321492-fine.json) observations.

| Seed and site selection | 2 m | 10 m |
|---|---:|---:|
| 281115 ranked | .290 fail | .724 pass |
| 281115 random | .248 fail | .720 pass |
| 321492 ranked | .226 fail | .621 pass |
| 321492 random | .084 fail | .214 fail |

Every ratio is lower than in [I5](../i5/README.md) when each history selects its own sites. Cross the original locations between histories for [281115](281115-fine-locations.json) and [321492](321492-fine-locations.json) before interpreting those differences. The [directional test](../BEARINGS.md) gives a further check. For the 35–50° low-elevation band the median downslope component goes from .04556 to .04966 at the older 281115 sites but from .04182 to .03640 at the newer sites. The corresponding pairs on 321492 are .03374 to .03869 and .04763 to .04421. Changing the sites can reverse the direction. These figures use each surface's own eligible pixels.

* **281115** · [orientation](281115-bearings.json) · [fixed locations, common masks and projections](281115-fixed.json)
* **321492** · [orientation](321492-bearings.json) · [fixed locations, common masks and projections](321492-fixed.json)

## Replay

Start with [I5](../CONTACT.md) and [I6](../SHEETS.md) in separate directories. Keep all six uncompressed stage files and the final history for both. Use the original [inputs and attribution](../../../SPEC.md#conditions-and-sources) and [single-thread environment](../REPLAY.md). The expected failure below is specific to the fourth sensitivity trial. Compare the complete saved records including the failed trial after removing only elapsed times.

```bash
set -eu
d=g14/integrated
w="$W/sheetsa"
p="$W/review-i6"
mkdir "$p"
for s in 321492 281115; do
    f="$w/primary/$s"
    a="$w/audits/$s"
    for n in 1 2 3 4 5 6; do python -B "$d/audit.py" "$f" "$a" "$n"; done
    python -B "$d/screens.py" "$f" "$a"
    python -B "$d/check_water.py" "$f" "$a/water"
    python -B "$d/summits.py" "$w" "$s" "$p/$s-summits.json"
    python -B "$d/pairing.py" "$w" "$s" "$p/$s-pair.json"
    python -B "$d/shorelines.py" "$w" "$s" "$p/$s-shore.json"
    python -B "$d/fine_native.py" "$f" "$a/fine-native.json"
    cmp "$a/fine-native.json" "$d/i6/$s-fine.json"
    python -B "$d/fine_locations.py" "$s" "$W/contact" "$w" "$p/$s-fine-locations.json"
    if ! python -B "$d/water.py" "$w" "$s" --extended; then
        test "$s" = 281115
        python -B - "$w/supply/281115-trial4.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r['number']==4 and r['factor']==10 and r['failed']=='iteration ceiling' and r['iterations']==30000
PY
    fi
    python -B "$d/cover.py" "$w/primary" "$w/supply" "$s" "$a"
    python -B "$d/valleys.py" "$w" "$s" "$p/$s-summits.json" "$p/$s-valleys.json"
    python -B "$d/bearings_native.py" "$w" "$s" "$p/$s-bearings.json"
    python -B "$d/fixed_sites.py" "$W/contact" "$w" "$s" "$d/i5/$s-bearings.json" "$p/$s-bearings.json" "$p/$s-fixed.json"
    python -B "$d/atlas.py" "$w" "$s"
    python -B "$d/banks.py" "$w" "$s" "$p/$s-banks.json"
done
python -B "$d/processes.py" "$p/processes.json" "$w/primary/281115" "$w/primary/321492"
python -B "$d/evidence.py" "$w" "$p"
python -B - "$p" "$d/i6" <<'PY'
import json,sys
from pathlib import Path
def data(f):
    a=json.loads(f.read_text())
    if f.stem in ('281115','321492'):
        for row in a['stages']:row.pop('elapsed_s')
    return a
for f in Path(sys.argv[1]).glob('*.json'):
    assert data(f)==data(Path(sys.argv[2])/f.name),f.name
PY
```
