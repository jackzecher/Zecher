# Local timing can change while total export barely moves

1 January 2027 • [S4 method](S4.md) • [S3 geometry](README.md) • [Follow-up protocol](S5.md)

Replaying the third S1 year reproduced all **15,426,725** float32 station-days. None of the daily checks failed. Summing independently assigned runoff and groundwater returns to the first receiving basin or marine outlet reproduced the two original ocean records to within 7.46 × 10⁻⁸ m³ per day. The 753 physical basins form acyclic graphs. Discharges from a chain count the same water more than once, so use the separate terminal export to check the island budget.

## Interventions

The grouped control adds the S1 areas, capacities and widths within a connected basin. It treats disconnected S1 node groups within that basin as one mixed body. The second arm changes the area and capacity to the directly integrated spill geometry, keeping the assigned evaporation rate, control law and omitted reservoirs. They both start full to the sill, unlike the exact S1 restart. Score days 30 through 364 inclusive. These percentages use the sum of absolute daily differences divided by the sum of reference discharges on the same gauges. The terminal net change is signed.

| Seed | Arm vs original | Gauge difference | Daily marine difference | Net marine change | Basin-days changing either flow class |
|---|---|---:|---:|---:|---:|
|281115|Grouped|0.397%|0.279%|+0.0010%|131 / 142,040|
|281115|Clipped|0.799%|0.526%|+0.0086%|169 / 142,040|
|321492|Grouped|0.722%|0.447%|+0.0019%|68 / 110,215|
|321492|Clipped|1.193%|1.010%|+0.0113%|128 / 110,215|

The combined intervention moved **297 basin-days** across the 8 or 30 L/s reporting thresholds. Isolating geometry by comparing the two altered arms gives **124** (54 and 70), with maximum changes of 0.361 and 0.481 m³/s. Changes are paired outcomes, so the two totals should not be subtracted to assign causes. The largest absolute single-basin starting stock adjustments for the clipped case were 3,976 and 13,102 m³. Accounting for them explicitly is essential. Four equal substeps changed the clipped-arm gauge totals in absolute difference by 0.020% and 0.082% relative to one. No changed flow class represents proof that water touches rock in a rendered reach.

## How much outlet geometry is supported?

For a separate trial include all omitted basins, inferred PET and a triangular saddle control normal to the outgoing edge. For side widths per metre m₁, m₂, flow area is (m₁+m₂)y²/2 at critical depth y. The hydraulic depth is y/2. For specific energy H relative to the sill, y = 0.8H, giving Q = area × √(gy/2). Compare the [critical-flow energy basis](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap08_01.html). The section, approach and applicability to a real saddle are assumptions. A receiver can point along a bank.

Only 223/424 and 152/329 control sections had two rising banks and cleared the static exclusions. We tried both immediate overflow above the sill and retention of all water on the other controls. Retention can imply absurd heads and is a stress case only. We integrated the trial law beyond the first bank vertex to expose its failures. On the free-overflow daily case, 4,334 and 2,118 otherwise rated basin-days exceeded the bank support. Flagging shared or missing controls, potential tail interference, upstream contamination and preceding ambiguous days left just 31,818 and 21,175 scored basin-days inside the screen. Even those have unknown losses and velocity fields.

| Basin | Day 54 S1 → clipped, m³/s | Day 268 S1 → clipped, m³/s | Triangular section |
|---|---:|---:|---|
|281115 / 93173 (S1 root 93178)|0.722 → 0.702|81.289 → 82.052|High event above bank support|
|321492 / 193556|0.155 → 0.134|22.016 → 22.497|High event above bank support|
|321492 / 594006|0.000929 → 0.000932|0.0630 → 0.0631|No rising pair|

These are whole-basin outflows, including any bypass. None of the six source dates clears the full triangular-control screen. Changing geometry alone has not made the large supply credible. This diagnostic holds the S1 aquifer, snow and runoff fixed, assumes instantaneous channel translation between basins, full mixing and constant area for storage above the sill and evaporation. It does not model backwater or lake fragmentation. All 16 trajectories passed the six original water checks, maximum 2.15 × 10⁻⁶ m³ or less. The per-basin maximum balance residual was below 4.15 × 10⁻⁸ m³.

## Reproduction

From Icefall-G13, using the unchanged S1 primary three-year histories, stage 6 and E1 inputs:

    python -Bm unittest discover -s g14/lakes
    for s in 281115 321492
    do
        python -B g14/lakes/inflow.py /path/to/G13/release runs/g14-supply runs/g14-seasons/primary runs/S4 "$s"
    done
    python -B g14/lakes/response.py /path/to/G13/release runs/S4 runs/S4/response

[Per-seed JSON, controls, errors and fixed gauges](response/) preserve both stress cases, stage geometry, signed reset, gauge transitions and ledger checks. Results exclude 30 days except for balance checks and reset data. Time varies by host. Day indices are zero-based.
