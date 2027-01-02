# Where can glacial sediment go?

1 January 2027 • B1 and B2 • research only

The original flow paths can carry newly quarried material through a rise too high for the available water pressure. A **fixed** flotation pressure everywhere exaggerates the extent of this conflict. Even granting a different feasible head at every vertex leaves a measurable deficit on every control. No replacement has been adopted.

## Original trajectories

Each fraction is of fresh melt-carried wear volume on the assigned route after cutting, holding ice thickness fixed. Count each source once over its full path, sum the volumes over 51 advances and divide by total fresh volume. This is neither the fraction of all glacial wear nor the fraction of a map that looks wrong.

|Rock and seed|B1 adverse link, fixed head|B2 no feasible head, empty flow|B2 hydraulic with load|B2 with load and saturated cooling|
|---|---:|---:|---:|---:|
|G13 281115|68.14%|9.13%|9.13%|39.08%|
|G13 321492|56.04%|3.22%|3.22%|22.50%|
|F1 281115|77.13%|30.27%|30.28%|59.36%|
|F1 321492|62.93%|6.35%|6.35%|34.37%|

The empty-flow diagnostic weights sources by their original loads but removes the work of lifting that load. The small change in the hydraulic column points to route geometry as the main constraint at this resolution. Thermal sensitivity is much larger. An omitted lake, new conduit, alternative exit or extra heat supply could change this inference.

## Allow the extraction limit to feed back

|Rock and seed|Original excavation, million m³|B1 hydraulic|B2 hydraulic|B2 pure water|B2 saturated water|
|---|---:|---:|---:|---:|---:|
|G13 281115|142.32|61.05|138.55|131.78|127.77|
|G13 321492|104.07|53.14|106.57|99.99|93.95|
|F1 281115|357.43|149.55|329.04|296.03|273.77|
|F1 321492|226.83|132.16|223.79|210.48|214.05|

These are sums of ice excavation from rock and cover. Each restricted run satisfies its own active path screen. The G13 321492 hydraulic case excavates **more** over time under B2 despite applying a local upper bound. Do not compare a restricted total to the counterfactual allowed volume along that altered history as if it were an independent reference.

In F1 281115, the lowest rock at an actively excavated site changed from −150.30 to −113.49 m under B2 saturated cooling. The minimum within the fixed 500 m search radius at the last step changed from 371.16 to 374.02 m. These are different questions. This interval ends at −22,000 years. It cannot explain or clear the reported present-day depression. Retain both screens as diagnostics until the routing, storage and till coupling have been tested through the rest of the history.

## Audit

All 32 combinations reached the recorded −22,000 year endpoint from −60,000 years, giving 1,632 native advances. All eight control replays matched their 41 stored arrays and ledger. Largest absolute per-step solid residual was 7.39 × 10⁻⁶ m³ or less for B1 and 6.61 × 10⁻⁶ m³ or less for B2. The two sets of original traces agree after removing timing and the added B2 diagnostics. The 675 independent linear programs in the pressure tests check implementation of the model inequalities, not field validity.

Follow the [B1](../evacuation/README.md) and [B2](PLAN.md) instructions in order. Then run from Icefall-G13:

    python g14/pressure/summary.py runs/B1 runs/B2 runs/B1-tables runs/B2-tables

Compare [B1](../evacuation/evidence/table.csv) and [B2](evidence/table.csv), including pre-cut and fixed-surface alternatives. Every row has its own gzip-compressed per-step JSON beside it. Timings vary with host and contention.
