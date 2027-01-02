# I5 · Measuring the material a river actually reaches

I5 looks up rock properties beneath the loose material before each erosion step. Both [contact histories](../CONTACT.md) ran from 11 Ma to the present with all 865 advances. They keep the [I4 pressure test](../i4/README.md). The area of direct changes was small on dry ground. Entire drainage and erosion histories changed.

| Output | [281115](281115.json) | [321492](321492.json) |
|---|---:|---:|
| Nonmarine area, km² | 159.809 | 110.436 |
| Highest terrain, m | 1,551.8 | 1,572.5 |
| Regional screens passed | 5/5 | 5/5 |
| Largest gentle patch, km² | 34.481 | 18.421 |
| Largest steep patch, 60 m cells | 103 | 360 |
| Native prominent peaks, I4 → I5 | 6 → 4 | 3 → 4 |
| Closest qualifying gentle and steep cells, center to center, m | 180 | 85 |
| Catchments of at least 1 km² reaching the sea | 24 | 29 |
| Major cols reaching two distinct 8 L/s streams after a 50 m descent | 2/3 | 3/3 |
| Largest potential majority-grass patch at 60 m, ha | 1.44 | 2.88 |
| Same measure at 20 m, ha | 2.00 | 5.04 |
| Closing bed rises above 8 cm on channels ≥30 L/s | 74 | 56 |
| Of these, ponds / ice / ordinary dry links | 71 / 3 / 0 | 56 / 0 / 0 |
| Mean warning over inherited links since 2.7 Ma | 2.04% | 2.50% |
| Largest local rise after marine spreading, m | 385.6 | 322.2 |

Both mixed screens passed. The sampled channel networks have annual supply. They have no daily persistence evidence for this treatment. The elevations are the native terrain with loose material. Vegetation is the result of the offline succession calculation with the revised groundwater and central wind scenario. No multiyear grassland, delta, substantial waterfall, feature frequency or geological validation follows from this table.

* **281115** · [locations](281115-sites.json) · [peaks](281115-summits.json) · [paired terrain](281115-pair.json) · [drainage and cols](281115-valleys.json) · [shoreline](281115-shore.json)
* **321492** · [locations](321492-sites.json) · [peaks](321492-summits.json) · [paired terrain](321492-pair.json) · [drainage and cols](321492-valleys.json) · [shoreline](321492-shore.json)

## Ordinary sites and site selection

Keep all four original results for each seed. Each cell reports the ratios for 2 m then 10 m relative to the LINZ reference. The entries pairing each history with its own sites repeat the original unaltered three-site groups. The remaining entries apply the identical observer to fixed horizontal coordinates on the other formation. In this comparison the hillsides, elevations, slope bands and channels can change at those coordinates. Only those same-history entries qualify as results of each treatment's selected-site test.

| Island | Sites | I4 ranked | I5 ranked | I4 ordinary | I5 ordinary |
|---|---|---:|---:|---:|---:|
| [281115](281115-fine-locations.json) | I4 | .353 / .929 | .354 / .971 | .138 / .321 | .149 / .345 |
| 281115 | I5 | .313 / .636 | .326 / .777 | .311 / .591 | .291 / .725 |
| [321492](321492-fine-locations.json) | I4 | .194 / .564 | .165 / .414 | .156 / .391 | .236 / .686 |
| 321492 | I5 | .191 / .466 | .335 / .756 | .102 / .222 | .152 / .327 |

**[281115](281115-fine.json)** fails at 2 m and passes at 10 m in both original I5 groups. The increase at ordinary locations looks large when comparing .321 to .725. At fixed I4 sites the gain is only .024, at fixed I5 sites .134. Most of the diagonal difference is explained by the locations sampled. **[321492](321492-fine.json)** passes only the ranked 10 m test. At each fixed set of ordinary sites both ratios increase, even though both original scores fell. The ranked comparison changes direction depending on the chosen frame. The [wider directional test](../BEARINGS.md) follows 40 squares in both directions. No fine process is inferred from reprojecting triangles at 1 m.

## Remaining failures

The [pressure and coastal ledger](processes.json) records 5,910 and 3,758 million m³ of accepted gross ice excavation. Of the 5,319 and 3,382 million m³ of mobile fresh solids, 910 and 725 million m³ still fail the pure-water cooling sensitivity. The zero under the chosen pressure constraint is imposed. The large rises at marine spreading persist. The cumulative clipped corrections are 1.456 and 1.795 million m³ over 739 and 729 steps respectively. A global material balance does not validate the local work law. The [multilayer treatment](../SHEETS.md) separately checks whether the committed cut agrees with the material used by the solver.

The extended annual groundwater solve took 1,933 and 6,602 iterations with mobile return flow. The tenfold transmissivity sensitivities took 27,300 and 10,332. The deliberately wrong time unit is rejected by the separate stage audit. These tests use different quantities. Both sets of histories retain all six surveys, including closing receiver checks. Same-platform repeated production has been established only on [I4](../REPEAT.md).

## Rebuild the evidence

Start with the [I4](../i4/README.md) and [I5](../CONTACT.md) instructions. Use a new output directory. Set the single-thread environment in [replay](../REPLAY.md). Run all stage checks before opening the viewer. Each observer is a separate process.

```bash
set -eu
d=g14/integrated
w="$W/contact"
p="$W/review-i5"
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
    cmp "$a/fine-native.json" "$d/i5/$s-fine.json"
    python -B "$d/fine_locations.py" "$s" "$W/head" "$w" "$p/$s-fine-locations.json"
    python -B "$d/water.py" "$w" "$s" --extended
    python -B "$d/cover.py" "$w/primary" "$w/supply" "$s" "$a"
    python -B "$d/valleys.py" "$w" "$s" "$p/$s-summits.json" "$p/$s-valleys.json"
    python -B "$d/bearings_native.py" "$w" "$s" "$p/$s-bearings.json"
    python -B "$d/fixed_sites.py" "$W/head" "$w" "$s" "$d/i4/$s-bearings.json" "$p/$s-bearings.json" "$p/$s-fixed.json"
    python -B "$d/atlas.py" "$w" "$s"
done
python -B "$d/processes.py" "$p/processes.json" "$w/primary/281115" "$w/primary/321492"
python -B "$d/evidence.py" "$w" "$p"
python -B - "$p" "$d/i5" <<'PY'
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

Copernicus and LINZ comparison data and attribution remain as in the [original specification](../../../SPEC.md#conditions-and-sources). The [new evaluation sample](../PILOT.md) uses this model unchanged and excludes these two development islands.
