# What is crossing a drainage divide on a dry day?

The first water-year survey reports all basin days where residual exceeds 0.001 of local throughput with no numerical floor. Some aquifer and combined balances exceed that ratio. In all four histories the first such flags occur when island precipitation is zero. Timing of a small storage difference is a possible explanation. The existing observer independently reconstructs the lateral flux at the returned end storage. The integrator computes fluxes from the converged head estimate, then updates storage conservatively from these fluxes. The two storage vectors can differ within the nonlinear solve tolerance. The original survey and its failures remain unchanged.

## Independent diagnostic before replay

Test 64 sealed grids of 12 × 12 cells, each divided into 16 drainage accounts of nine cells each. Alternate dry sloping cases, nearly uniform heads, perched aquifers and a deep declining water table. Draw conductances from the same sediment law. Use no rainfall, no source on an edge, no fixed-head supply and no withdrawals other than recorded saturation excess. Test normal and reverse visitation. Check two independent calculations of the lateral transfer. First use actual heads at flux assembly and second use storage after the step. Check transfer with a reversed face list. Require whole-grid storage and return water to close to 10⁻⁸ m³. Require a recorded one-sided imbalance of 10⁻³ m³ on a previously closed, isolated compartment to be detected, including when it has an equal and opposite neighbor. Record the largest absolute compartment residual using the assembly heads before inspecting the actual replays.

Then start at the original initial condition and compare each day up to and including the first flagged day. Recompute the original storage and the other accounts independently. Require exact agreement with all saved original ledgers including flags for every replayed date. Keep the raw residuals, counts above the original ratio, worst absolute errors, throughputs at the offending accounts, and the separate result with the control measurement. Do not apply a new tolerance to the existing calendar, to other processes or to release. Report any failure that survives reconstruction. The closed controls do not span every real island face or discharge.

A third-year check starts from the archived day 730 arrays without any fresh equilibration. Verify the identity of the restart and compare the day 1095 arrays including soil, aquifer and reservoirs. Preserve rainfall, donor order and pooled and inherited treatment on every day.

## Closed controls and commands

The [closed grids](closed-rim.json) give an absolute maximum of 5.6664 × 10⁻¹³ m³ per compartment using the actual assembly heads and 3.7162 × 10⁻¹⁰ m³ using end storage. Of 2,048 accounts, 12 and 441 respectively cross the 0.1% line when no absolute term is included. Both injected losses were detected separately. The maximum whole-grid mismatch was 8.243 × 10⁻¹³ m³. Use the first maximum only as a diagnostic for the assembly calculation. The combined result using this magnitude is also reported for comparison. No numerical floor for the full set of water processes or the solid history has been established here.

```bash
d=g14/integrated
python -B "$d/crossflow.py" "$W/closed-rim.json"
for w in "$W/pond" "$W/head"; do
    for s in 281115 321492; do
        python -Bu "$d/reconcile.py" "$w" "$s" "$W/closed-rim.json" "$w/audits/$s/firstflag.json"
        python -Bu "$d/reconcile.py" "$w" "$s" "$W/closed-rim.json" "$w/audits/$s/restart.json" --third
    done
done
```

## Through the first flagged day

All 179 original daily entries matched byte for byte, including every initial flag. The [four checks](firstflag.json) recompute the actual cross-divide transfers on a separate ordered face list. The residuals at assembly remain below the 0.1% ratio on those dates even with no absolute term. Using end storage reproduced the counts. The largest throughput on a flagged aquifer account was 1.112 × 10⁻⁷ m³, about 0.11 mL. This explains the first warnings. It does not establish year-long closure.

| History | Days replayed | Aquifer flags at end storage | Combined flags at end storage | Aquifer and combined flags at assembly |
|---|---:|---:|---:|---:|
| I2 281115 | 24 | 3 | 2 | 0 |
| I2 321492 | 52 | 5 | 4 | 0 |
| I4 281115 | 51 | 19 | 15 | 0 |
| I4 321492 | 52 | 5 | 3 | 0 |

The aquifer and combined columns can flag the same basin. Never add them to count distinct sites. End storage still differs slightly from the head estimate. Replacing one by the other for transport would change the equations. The independent check leaves every physical update alone.

## Replaying the full third year

All four [replays](restart.json) returned the original daily accounts on all 1,460 dates and matched their day 1095 restart arrays. The table counts basin-days above 0.1% without an absolute allowance. An account may appear in more than one column. No dates or original residuals were removed.

| History | End aquifer | Assembly aquifer | End whole | Assembly whole |
|---|---:|---:|---:|---:|
| I2 281115 | 1,436 | 18 | 966 | 0 |
| I2 321492 | 145 | 0 | 122 | 0 |
| I4 281115 | 1,154 | 8 | 791 | 0 |
| I4 321492 | 313 | 0 | 209 | 0 |

All 26 residual aquifer flags occurred at exceptionally small throughputs, at most 3.63 × 10⁻¹² m³. None exceeded the extra absolute amount measured on the closed control. The maximum absolute error among **all** whole accounts at assembly was 9.55 × 10⁻⁸ m³. Changing the order of the independent face sum shifted results by up to 1.73 × 10⁻¹¹ m³. That is larger than the closed-grid diagnostic amount. Do not promote it to a universal precision guarantee. The current checks cover one held weather interval and these four histories. Daily rainfall and groundwater remain prescribed independently of slope changes. These are no substitute for validating all sediment, glacier, water and per-basin accounts.
