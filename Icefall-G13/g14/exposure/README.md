# Where the river actually starts

E1 · January 1, 2027 · [Plan](PLAN.md) · [Paired weather](../seasons/RESULTS.md) · [Two residual cases](evidence/witness.json)

The two strongest apparent sources in the steady control sit immediately below old ice. The fixed mask continued to suppress their tributaries long after the modeled stock melted. We let water choose its route as hydraulic head declined and exposed the solid bed when its inventory ran out. Water was never added, removed or redirected to correct an apparent start.

| Over the last 1,095 days | [281115](evidence/281115-head-5.json) | [321492](evidence/321492-head-5.json) |
|---|---:|---:|
| Original link | 510681 | 457263 |
| Days first visible at that link with the old mask | 845 | 554 |
| Days first visible with changing ice and pressure | **0** | **2** |
| First crossings anywhere in the affected domain, old / new, node-days | 3,067 / 2,186 | 3,364 / 2,710 |
| Days with no modeled ice remaining anywhere | 750 | 1,095 |
| Maximum changed receivers relative to G13 | 31 | 7 |
| Maximum new pond cells / peak combined new stores, m³ | 4 / 2,110 | 2 / 2,351 |
| Link-days switching side of 8 L/s on discharge alone | 9,076 | 2,504 |
| Link-days switching side of 30 L/s on discharge alone | 5,038 | 917 |
| Peak absolute change at the original site, L/s | 104.3 | <0.000001 |
| Peak absolute change at monitored river mouths, L/s | 1.414 | 0.404 |
| Water entering the domain from outside as a share of site volume | 75.90% | 94.11% |
| Direct melt of tracked ice as a share of site volume | 0.122% | 0% |

A first crossing here means an exposed cell discharging at least 8 L/s with no immediately upstream exposed donor that large. A first crossing is **not** an observed spring, an eroded channel, a waterfall or a unit of independent replication. On year 3 day 320 the upstream link at 457265 carried 7.969 L/s, with another 0.207 L/s generated in the receiving cell. On year 4 day 145 it carried 7.886, with 0.209 locally. Neither event drew on a pond. Both reach 8 L/s naturally. A hard display cutoff still makes the upstream water disappear.

## Causality and limits

The main comparison uses end-of-day head at overburden, allowing new water stores. All 12 evolving variants per island gave the same first-day counts at these sites. The recorded flows and exposure are distinct measurements. At 457263, the disappearing upstream path is entirely explained by the mask during the measurement interval. At 510681 the tributaries also reroute. No measured new terminal diversion is needed. The peak changes at the monitored mouths fall to 0.325 and 0.095 L/s if new prisms drain instantly. Small outlet differences can conceal much larger changes along individual streams.

For each distinct head field, reflood the entire native mesh. Verify every exterior receiver and filled elevation, original geometry and terminal class before restricting numerical replay to the affected downstream domain. It covers 534 and 754 cells respectively, plus 309 and 938 entering edges. Carry old pond volumes and new potential depression stores between days. The 5 cm flooded-cell rule comes from the original model. A potential depression under ice is an end-member capacity estimate. Actual transmissivity, conduits, ice movement and pressure remain uncertain. The water source history and groundwater response remain paired with the fixed S1 run, including its [integration error](../seasons/REFINEMENT.md). The ice inventory omits subthreshold ice. The results are conditional experiments on two development islands.

An independent queue traverses each daily network without the original ordering, bisects the spill rating and follows five separate water origins with complete mixing. A boundary tag says only that water entered this domain. The closure error in each tracer account was below 5 × 10⁻⁹ m³ per day. Detailed accounts for [281115 fixed](evidence/281115-frozen-tags.json) and [moving](evidence/281115-overburden-tags.json), [321492 fixed](evidence/321492-frozen-tags.json) and [moving](evidence/321492-overburden-tags.json) include the two spin-up years. Absolute volumes use m³. Discharge series use m³/s except the explicitly labelled L/s witness. No change to released maps or G13 controls.

## Reproduction

From Icefall-G13 with the original release archives, first run [S1](../seasons/METHOD.md) with one numerical thread. Use a fresh output directory.

    python -B -m unittest discover -s g14/exposure
    python -B g14/performance/stage.py runs/g14-speed/stock --stock
    d=runs/g14-exposure
    for s in 281115 321492; do
      python -B g14/exposure/inflow.py release runs/g14-supply runs/g14-seasons/primary runs/g14-speed/stock "$d" "$s"
      python -B g14/exposure/surface.py release runs/g14-speed/stock "$d" "$s"
      python -B g14/exposure/path.py release runs/g14-speed/stock "$d" "$s"
      python -B g14/exposure/tracer.py release "$d" "$s"
    done
    python -B g14/exposure/witness.py release "$d"
