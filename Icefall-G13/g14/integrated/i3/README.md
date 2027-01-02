# Settling stranded sediment

I3 allows only the new stock disconnected from the sea to relax down local slopes before spreading. The [process record](processes.json) includes the provisional, sometimes kilometre-high, load before it is redistributed. The largest one-step rise surviving the spreading operation fell by about 90% in both histories. A remaining rise of nearly 300 m still needs a physical transport and time-step test.

| Outcome | [281115 I2](../i2/281115.json) | [281115 I3](281115.json) | [321492 I2](../i2/321492.json) | [321492 I3](321492.json) |
|---|---:|---:|---:|---:|
| Maximum rise on delivery after any relaxation, m | 21,495 | 313 | 37,544 | 324 |
| Maximum rise through spreading, m | 2,586 | 275 | 2,883 | 294 |
| Dates through spreading exceeding 500 m | 5 | 0 | 9 | 0 |
| Regional screens passed | 5 | 5 | 5 | 5 |
| Largest gentle patch, km² | 38.73 | 37.06 | 19.02 | 9.89 |
| Largest steep patch, cells at 60 m | 79 | 88 | 495 | 490 |
| Closing channels rising over 8 cm on inherited annual water, ≥30 L/s | 64 | 397 | 45 | 82 |
| Mean opening warning since 2.7 Ma | 2.12% | 2.18% | 2.55% | 2.50% |
| Isolated bare-fraction reversals in the hills | 181 | 193 | 149 | 174 |

Both mixed-relief criteria pass. The change in the smallest-scale results is uneven. The [same tests](../FIELD.md) on [281115](281115-fine.json) give 0.293 and 0.739 at 2 and 10 m for ranked patches, 0.380 and 0.711 for random patches. Only the two 10 m comparisons pass. On [321492](321492-fine.json) all four fail at 0.184 and 0.484 ranked and 0.141 and 0.341 random. The connected gentle patch on that seed roughly halved. The screen pass alone misses that change.

Within the observation disk on 281115 the rock floor returned to −598 m from +52 m. Closing pond assignments on channels rose from 4.86% to 13.30%. Among fresh solids requested on all dates and across the whole island, 1,170 of 5,485 million m³ fail the loaded pressure calculation at either endpoint on 281115. On 321492 the corresponding result is 416 of 3,420 million m³. [Route sensitivity](../RIMS.md) limits the interpretation. The gravitational treatment cannot address this problem alone.

## Replication

Follow [the I3 treatment](../TREATMENTS.md), [all six stage surveys](../REPLAY.md) and [the independent cover and water comparisons](../i2/README.md) with the gravity work directory. Run [fine_native.py](../fine_native.py) for both seeds. Keep [281115 sites](281115-sites.json) and [321492 sites](321492-sites.json) separate from the remeasurements of the original I1 disks on [281115](281115-ground.json) and [321492](321492-ground.json).

The comparisons use the same Copernicus and LINZ benchmarks and terms as the [original protocol](../../../SPEC.md#conditions-and-sources).
