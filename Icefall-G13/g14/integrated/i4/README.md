# Limiting ice wear on the inherited route

I4 retains [I3 settling](../i3/README.md) and limits mechanical wear by [joint loaded pressure feasibility](../TREATMENTS.md) at both endpoints on a single routing graph. This is a **restrictive sensitivity test**. [Alternate exits](../RIMS.md) can admit additional transport. Gaps between dates, pressure loss through conduits, ice velocities and the heat needed to avoid refreezing remain uncertain.

| Development measurement | [281115 I3](../i3/281115.json) | [281115 I4](281115.json) | [321492 I3](../i3/321492.json) | [321492 I4](321492.json) |
|---|---:|---:|---:|---:|
| Nonmarine area, km² | 160.08 | 160.21 | 110.11 | 111.02 |
| Summit, m | 1,512 | 1,519 | 1,534 | 1,519 |
| Regional screens passed | 5 | 5 | 5 | 5 |
| Largest gentle patch, km² | 37.06 | 36.80 | 9.89 | 19.93 |
| Largest steep patch, 60 m cells | 88 | 113 | 490 | 390 |
| Peak rise after spreading, m | 275 | 288 | 294 | 280 |
| Opening uphill warning since 2.7 Ma | 2.18% | 2.17% | 2.50% | 2.50% |
| Closing rises over 8 cm, inherited channels ≥30 L/s | 397 | 195 | 82 | 59 |
| Channel vertices assigned to ponds at that cutoff | 13.30% | 9.13% | 5.83% | 6.35% |
| Isolated hill cover reversals | 193 | 191 | 174 | 141 |

## What the pressure test can establish

The [coupled records](processes.json) preserve each of the 865 advances per island. I4 accepted 5,603 of 6,560 million m³ requested gross excavation on 281115 and 3,684 of 4,010 on 321492. The requests differ from I3 because the earlier cuts change each subsequent bed. Among the accepted fresh melt-carried solids, none fail the imposed hydraulic check at the endpoints. The pure-water cooling sensitivity still fails 862 of 5,042 and 661 of 3,316 million m³ respectively. The air-saturated failures are larger. The zero in the imposed test confirms the limiter, with no independent evidence for its rates.

The rock floor in the 281115 observation disk rose from −598 to −182 m. The deepest rock vertex has 306 m of loose cover. The deepest potential water anywhere in the disk is 139 m. This could still be an artificial excavation and fill. On 321492 the number of closing rises fell while the percentage of pond-assigned channels increased. Neither the smaller count nor the unchanged regional pass implies the water paths are proven.

Both mixed-relief criteria pass. With the [original fine measurements](../FIELD.md), [281115](281115-fine.json) returned 0.353 and 0.929 for ranked sites, 0.138 and 0.321 at random sites. [321492](321492-fine.json) returned 0.194 and 0.564 ranked, 0.156 and 0.391 random. Only the ranked 10 m value passes on either seed. The main weakness is the unresolved geometry at short distances.

## Replication

Use the [I4 history with the head work directory](../TREATMENTS.md), the [independent water and stage surveys](../REPLAY.md), the [cover audit](../i2/README.md) and [native fine procedure](../FIELD.md). For groundwater the factor-one runs converged after 5,227 and 2,977 iterations. The high-transmissivity sensitivities also converged, after 15,148 and 7,609 iterations. Earlier failures remain in the [I1 record](../README.md). No held-out seed was used.

* 281115 [frozen sites](281115-sites.json) and [paired ground](281115-ground.json)
* 321492 [frozen sites](321492-sites.json) and [paired ground](321492-ground.json)

The comparisons use the same Copernicus and LINZ benchmarks and terms as the [original protocol](../../../SPEC.md#conditions-and-sources).
