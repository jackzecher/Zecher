# What changed when standing water was recalculated?

In this experiment the land has already shifted by the time the marine module moves sediment. Earlier terrain heights were still controlling some of the movement on dry land. [I2](../TREATMENTS.md) recalculates the inland spill surface when it is used and protects spreading faces that touch grounded ice. That change is active throughout both 11-million-year histories. It can change where rock becomes exposed and where a glacier forms later. We cannot attribute the changes to either part in isolation.

## Measurements on the complete islands

| Quantity | [281115 I1](../i1/281115.json) | [281115 I2](281115.json) | [321492 I1](../i1/321492.json) | [321492 I2](321492.json) |
|---|---:|---:|---:|---:|
| Five original regional screens passed | 3 | 5 | 5 | 5 |
| Median slope, degrees | 26.04 | 32.47 | 29.41 | 33.39 |
| Median local range, m | 730 | 782 | 832 | 873 |
| Largest connected gentle patch, km² | 46.48 | 38.73 | 24.09 | 19.02 |
| Largest steep patch, 60 m cells | 109 | 79 | 480 | 495 |
| Mean original uphill warning since 2.7 Ma | 4.28% | 2.12% | 4.01% | 2.55% |
| Closing bed rises >8 cm including ponds and ice, ≥30 L/s | 327 | 64 | 94 | 45 |
| Isolated cover reversals at 200–600 m | 1,195 | 181 | 1,001 | 149 |
| Eligible interior nodes for that comparison | 117,068 | 125,562 | 87,763 | 90,297 |

Both mixed-terrain criteria hold. The two fine comparisons are still unverified. The closing rises in I2 lie in the pond classification. The pond surface gives an elevation at which a depression can drain. It does not show how much water is present. Preserve the opening warnings and [original acceptance rules](../../../SPEC.md).

[Ground survey method](../ground.py) applies the existing [bare fraction comparison](../../succession/pattern.py) to the new wind and mobile groundwater cover. On a dry interior node with at least four neighbors all in the same elevation band, every neighbor must be at least 50 percentage points barer, or all at least 50 points less bare, to count a reversal. A lower count can coexist with large or repetitive bands. In a 300 m disk around the first I1 area draw, adjacent pairs differing by at least 50 points fell from 1,297/2,390 to 141/2,374 on 281115 and from 298/2,389 to 125/2,391 on 321492. The site was examined before designing this supplementary comparison. See all 24 disks for each paired island, including unchanged coordinates and measured offsets.

* 281115 [initial](281115-initial-ground.json) · [revised](281115-ground.json) · [new independent draws and defects](281115-sites.json)
* 321492 [initial](321492-initial-ground.json) · [revised](321492-ground.json) · [new independent draws and defects](321492-sites.json)

## Failure retained

The lowest present rock within 1.5 km of (21500, 17300) m on 281115 changed from −607 m to +52 m. That difference is a warning about sensitivity. This experiment does not restrict ice wear using the pressure test. The [process history](processes.json) also shows 5 and 9 dates with a marine rise above 500 m remaining through the spreading call. The controlled replay on 321492 makes one such point the temporary summit. The better regional and ground measurements cannot certify these histories.

## Replication

After the [I1 observer sequence](../REPLAY.md) and [I2 runs](../TREATMENTS.md), perform the same independent audits, extended water tests and cover run for both I2 islands. Use fresh directories. From Icefall-G13 run the following before any optional map export.

```bash
for w in "$W" "$W/pond"
do
    for s in 281115 321492
    do
        python -B g14/integrated/ground.py "$w" "$s" "$w/audits/$s/ground.json"
    done
done
python -B g14/integrated/evidence.py "$W/pond" "$W/pond/evidence"
```

The process summaries, site lists, screen packets and ground observations were copied without editing numerical values. Elapsed time varies.
