# Conservative travel is insufficient

**Reject this candidate for island generation.** The largest split-step error shrinks substantially in one island and remains practically unchanged in the other. The first island's 95th and 99th percentile errors worsen at every doubling. Initial G13 inventories already encode failures that cannot be interpreted as surface debris. Even an exactly balanced carrier cannot reconstruct a missing failure pathway.

## Same archived 500 years, same 30 m terrain nodes

These are comparisons of one history with a history that traverses the same interval using twice as many calls. They retain G13's accelerated glacier clock. The [clock and transport sensitivity results](SENSITIVITY.md) retain the other treatments. Percentiles use absolute bed differences across nodes classified as nonmarine in both histories. The mean is area-weighted. A10 measures the affected area exceeding 10 m. The outlet statistic counts land whose routed outlet moved more than 250 m. All three length and elevation differences are in metres. All area values are in km².

| Seed | Calls | Model | Mean | P95 | P99 | Peak | A10 | Outlet area |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 321492 | 1 → 2 | G13 | 0.0872 | 0.549 | 1.471 | 197.780 | 0.1987 | 22.818 |
| 321492 | 1 → 2 | Moving | 0.0856 | 0.552 | 1.507 | 36.015 | 0.1985 | 22.792 |
| 321492 | 2 → 4 | G13 | 0.0674 | 0.460 | 1.443 | 171.930 | 0.1183 | 20.419 |
| 321492 | 2 → 4 | Moving | 0.0679 | 0.466 | 1.508 | 27.983 | 0.1472 | 12.761 |
| 321492 | 4 → 8 | G13 | 0.0396 | 0.178 | 1.061 | 39.842 | 0.0534 | 2.377 |
| 321492 | 4 → 8 | Moving | 0.0417 | 0.179 | 1.127 | 29.753 | 0.0666 | 2.040 |
| 281115 | 1 → 2 | G13 | 0.0802 | 0.557 | 1.378 | 25.435 | 0.1479 | 12.247 |
| 281115 | 1 → 2 | Moving | 0.0804 | 0.560 | 1.382 | 25.435 | 0.1489 | 12.604 |
| 281115 | 2 → 4 | G13 | 0.0595 | 0.455 | 1.341 | 41.152 | 0.1343 | 2.214 |
| 281115 | 2 → 4 | Moving | 0.0595 | 0.456 | 1.339 | 41.152 | 0.1350 | 2.722 |
| 281115 | 4 → 8 | G13 | 0.0329 | 0.165 | 0.968 | 17.619 | 0.0670 | 12.863 |
| 281115 | 4 → 8 | Moving | 0.0328 | 0.164 | 0.965 | 19.091 | 0.0696 | 12.857 |

![Same-site bed differences with the two exposure treatments](evidence/windows.jpg)

On 321492 the 197.78 m error at node 237598 falls to 10.14 m at the same point. The next maximum shifts 387 m to node 237717. The two heavily disturbed bands visible in the enlarged panel are opposing changes on adjacent sites. The large local improvement changes island-wide A10 by only about 0.0003 km² in the first comparison. On 281115 the first-step failure at node 280493, which the [earlier diagnostic](../numerics/README.md) associated with intermittent slope failure, survives the transport change almost exactly.

All eight G13 native terminal states match the archived signatures, including the two higher refinements. The moving model passes 6,684,561 advective and 7,409,229 gravitational local volume checks across these histories. Maximum local discrepancies are \(9.90\times10^{-10}\) and \(2.57\times10^{-9}\) m³, respectively. The largest independently recomputed landscape solid and water errors in the moving histories are below \(2.57\times10^{-12}\) and \(2.44\times10^{-15}\) in relative units. End inventories on sites outside the final ice mask are zero. No internal rock volume exceeds local ice volume in these samples. The surface load can still exceed its supporting ice weight by a large factor.

| Native clock, 30 m | G13 CPU seconds | Moving CPU seconds | Tracer CPU seconds |
|---|---:|---:|---:|
| 321492 | 125.7 | 235.8 | 112.0 |
| 281115 | 165.7 | 305.0 | 143.6 |

Each time sums the advance calls in the four histories at 1, 2, 4 and 8 calls. Initialization, loading, final mapping and training or investigation time are excluded. The moving solver adds substantial cost. No measurement here establishes the requested approximate 15-minute full-island target.

## What a balanced inventory hides

The [single-event analysis](INVENTORY.md) identifies two problems upstream of the tracer. A stock failure can move an entire buried wedge straight to one ice-cell inventory. The moving experiment inherits the preceding stock history at its checkpoint. The second problem is sequential. The mineral operator can change the supporting bed after the mantle has equilibrated. An additional [one-step order comparison](ORDER-RESULTS.md) tests that coupling.

The [independent controls](CONTROL-RESULTS.md) retain the failures in original glacier flux closure and conditional remapping. The [coupled-response test](RESPONSE-RESULTS.md) follows a shorter, closed-domain disturbance to diagnose pressure, work and order effects. These are separate questions from the acceptance tests. The original recurrence diagnostic remains failed. G02, G03 and M04 remain unverified.

The [carrier audit and tracer controls](CARRIER-RESULTS.md) demonstrate a different failure. A rock ledger can close locally on a graph whose inferred ice traffic is incompatible with the glacier underneath. This affects mixed material even away from the margins. The audit compares the exact same tracer input volume with transport on the actual accepted raster faces. [Failed experiments](FAILURES.md) are retained with the limitations that prevent promoting either approach.
