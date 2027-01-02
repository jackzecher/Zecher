# River delivery and coastal growth

Registered 1 January 2027 before the new histories. Entries 168, A08 and A16 need evidence of the fate of fluvial load. A former seabed near a river is insufficient. G13 passes river sediment and eroded coast into a single mixed boundary flux. This experiment separates them without letting any outcome detector feed back into production.

## Predictions and controls

1. Feed an inert conservative tracer into the original transport network at each receiving node. Tag material by the last process to deliver it, fluvial including glacial and recycled inputs, or shore retreat. After mixing, coarse and fine fractions settle independently. Each local withdrawal must remove tracer in proportion to the current concentration for that class. Trace actual fluxes through every wet link including coastal barriers, ice, isolated loads and exports. Do not infer source from distance to the nearest river.
2. Replay with zero, complete, partial and complementary labelling, single-class and mixed loads, barriers and an empty supply. Require combined deposition at each node and total export by class to reproduce the original operator. Allow floating error below max(1e-7 m³, 1e-10 of class input) in integrated mass. Running the observer must leave the original model state unchanged. If any test fails, preserve the discrepancy.
3. Replay both development seeds from the last archived 30 m state, using the original 20 m plan. At equal sea level, from 6,800 years ago to present, record connected water, bed change, bedrock displacement, cover, erosion and class-resolved delivery. Quantify the local increments that would not have crossed mean sea level in that step without their fluvial component. Keep disconnected loads and pre-existing dry land separate. Require agreement with the archived ending state, report any restart drift.
4. From the same state 6,800 years ago, divert all subsequent fluvial deliveries across the marine boundary directly into the offshore export ledger. Keep runoff, river cutting, hillslopes, tides, uplift and other operations active. Allow subsequent morphology to evolve independently. Compare maps and budgets, including locations that gain land when supply is removed. Report redistribution and nonlinear response. This extreme intervention is a causal diagnostic, never a production island.
5. A direct deposit is measured before the next wave and hillslope operations. Cumulative tagged deliveries are gross throughput. They cannot identify grains retained after later erosion. The paired trial measures sensitivity to delivery, including feedbacks. Distinguish these results from verified delta inventory and from unconditional prevalence. Shoreline position, source and deposit shape need independent checks.

The comparison uses [Caldwell et al. 2019](https://doi.org/10.5194/esurf-7-773-2019) on controls on delta occurrence and [Liang et al. 2015](https://doi.org/10.5194/esurf-3-67-2015) for the process distinction between plume deposition and self-organized channel dynamics. Neither paper provides a target delta count for these islands.

## Reproduction

From Icefall-G13, using a local development history at release/SEED from the standard G13 generation command.

```sh
python g14/coast/test_ledger.py
for seed in 321492 281115; do
  python g14/coast/replay.py release/$seed runs/g14-coast/$seed
done
```

The 15 fixtures use marine, isolated, sill, ice barrier and empty cases, three grain splits and four allocations of origin. All 60 runs reproduced the original operator's bed, sediment and mass ledger exactly with a maximum origin-by-class residual of 6.451 × 10⁻¹² m³. This only checks the observer on synthetic data. Each real call has a paired audit and the uninstrumented state remains authoritative. The full paired histories are a separate test.
