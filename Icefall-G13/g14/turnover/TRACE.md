# Where the original river route loses grade

1 January 2027 · [T1 protocol](PLAN.md) · [Original histories](../upwind/HISTORIES.md) · [Experiment T2](T2.md) · [Reproduction](REPLAY.md)

**The largest single contribution comes from spreading sediment, after the waves and the river-mouth deposits.** Of the flow-weighted links ending with an uphill rise over 8 cm, 56.9–60.8% crossed the threshold for the last time during that final process. Together, the last three coastal processes account for 93.4–93.9%. Spreading also acts in lakes. A process that triggers a crossing may be responding to an earlier change, such as a cut cliff. These are timings of the last crossing, not causal fractions of a landscape.

![Last crossings on the original routes and extreme heights with a refreshed water map](trace.png)

## Repeated trajectories

Each run spans 332 updates of 25,000 years at 120 m, from 11 to 2.7 million years before present. For each observation, keep the two original inland channel endpoints and their original opening discharge through every process. No minimum flow is substituted. Pooled shares use the summed discharge of all eligible edges at all dates. Water counts more than once along a river. Date means give each of the 332 steps equal weight and use zero for empty dates, as in the original check. Only 262 dates on 281115 and 246 on 321492 carry any eligible flow.

| Seed and host | Inland observations | Warning count at end | Pooled after channels | Pooled at end | Date mean at end |
|---|---:|---:|---:|---:|---:|
| [281115 native](evidence/t281115_0.json.gz) | 2,475,466 | 162,950 | 0.272% | 5.056% | 6.244% |
| [281115 portable](evidence/t281115_1.json.gz) | 2,477,055 | 163,761 | 0.258% | 5.064% | 6.246% |
| [321492 native](evidence/t321492_0.json.gz) | 2,016,501 | 148,378 | 0.163% | 6.214% | 7.022% |
| [321492 portable](evidence/t321492_1.json.gz) | 2,015,607 | 148,820 | 0.155% | 6.343% | 7.051% |

The stricter test counts zero drop as a failure. On the native histories, 2,272 and 1,696 such links already exist at entry. By the end there are 314,266 and 301,289. The original 8 cm rule remains unchanged. Neither count establishes that water climbed a hill.

## Warnings present at the end, by last entry

An edge that recovers and later fails again belongs to its last failing transition. For comparison, the first transition on only 86,154 and 75,824 final failures came during spreading. The traces record every recovery and new crossing, for both tests.

| Process | 281115 native | 321492 native |
|---|---:|---:|
| Channels | 4,120 | 4,277 |
| Lateral erosion | 2,849 | 1,619 |
| Creep | 1,372 | 1,222 |
| Landslides | 3,470 | 3,092 |
| Loose slopes relaxing | 103 | 55 |
| Waves cutting | 20,302 | 19,705 |
| Mouth deposition | 32,996 | 33,933 |
| Sediment spreading | 97,738 | 84,475 |

The other steps had zero last entries. A pass over the last 30 dates still finds 14,506 of 24,791 and 10,705 of 20,078 last entering during spreading.

## Check the water map independently

Apply a fresh flood to the final bed without editing it. Check both endpoints, in order, for connected sea, ice, geometric ponding above 5 cm and smaller positive spill depth. Then check the dry donor's new receiver. On the native runs the categories exhaust the original warnings.

| Current geometry | 281115 | 321492 |
|---|---:|---:|
| Sea at either end | 40,299 | 33,161 |
| Pond above 5 cm | 34,014 | 40,004 |
| Shallower hollow | 2,682 | 2,594 |
| Drains to a different neighbor | 85,955 | 72,619 |
| Ice or same dry receiver | 0 | 0 |

A flood is the lowest spill elevation permitted by geometry. Water availability has to be tested separately. At six dates on each island, [a separate minimum spanning tree calculation](minimax.py) reproduced all 5,078,265 vertex spill heights and sea classifications across 134 process surfaces. Maximum absolute original runoff delivery mismatch was 3.58 × 10⁻⁷ m³/yr. [The backwater tests](PULSES.md) examine what it costs to fill newly formed storage.

## Verification and failure log

[The tracer](trace.py) reproduced the original end-of-step warning and every archived bed byte in each final run. Different compilers still produce different histories. The initial portable pass on 321492 was killed with status 137 after 326 complete dates, without a numerical exception. A clean restart reproduced that entire trace prefix byte for byte and all 332 original bed arrays. Its prefix digest is recorded in the finished packet. Full tracing took 15–25.4 minutes per history on this shared machine. This includes diagnostic rerouting and verification. It covers only stage one and gives no release timing.
