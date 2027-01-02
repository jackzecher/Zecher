# Does the initial lake stock still control feature counts after five years?

The [third year](WATER_YEAR.md) gave two different answers on 281115. Lake 240 spilled every day after a full start, and never after an empty start. Treat the original five-year synthetic weather sequence as a fixed record. Continue **both I4 histories** from their own exact day 1095 checkpoints to day 1825, retaining every day. No new initialization, repeated weather, alternate weather draw, equation or station selection. Preserve the third-year results even if storage converges later. These two further years on the same islands give no independent island trials.

Require the original terrain, network, input code, daily ledger, restart and forcing checksums. Carry all soil, snow, finite ice, aquifer and reservoir arrays forward. Save years four and five with both lake starts and a full checkpoint at each year end. Reconcile releases against the impounded stock, downstream arrivals, evaporation and ocean balance. Check the exposed gauges on every day for ordered discharge and the change in cumulative ocean export against the depletion of excess storage, allowing for differential evaporation. In the one-way model all non-lake inputs are identical. Keep discrepancies, including dry-day accounting warnings. Reuse the 2 × 10⁻⁵ m³ daily consistency limit for the whole-system routing identities. No relaxation of acceptance criteria.

Record the first day after which every stored volume and every daily flow agrees exactly through the end of the record, separately for the largest basin and the island. Also record the first nonzero spill from that basin, per-year numbers of reservoirs with flow, dry spells, overlapping wet and dry dates in repeated years, and persistent 8, 30 and 300 L/s river supply in both starts. Check whether the same stations qualify in all three archived years. Retain stations with declining supply as well as increases. Monitor initial stock sensitivity independently from year-to-year changes.

For any dry-date proxy a day has exactly zero routed storage at its end. A mixed year contains both such a day and a date with positive stock. Report the number of pools that switch in all three years. A crossing is not a field-verified seasonal pond. Separate-site groundwater leakage, evaporation by changing wet area, alternate flood outlets, time of travel and two-way exchange remain outside this trial.

## Results through day 1,825

**The initial lake stock still affects observations in year four on 281115.** After zero spills in the archived third year, the empty-start run first releases water from lake 240 in the extension on day 1,147. It spills on 314 days in year four. The full-start lake spills on 365. The two daily volumes and releases at this lake agree exactly from day 1,189 onward. All lake stocks, all releases and the complete routed discharge arrays first stay identical from day 1,202 through the last day. The two starts on 321492 match throughout the extension. This latter test starts on day 1,096 and does not locate an earlier convergence date.

| Daily measurement | [281115](i4/281115-carry.json) | [321492](i4/321492-carry.json) |
|---|---:|---:|
| Gauges at ≥30 L/s every day in year 3, full / empty | 2,413 / 2,344 | 971 / 971 |
| Year 4 | 2,473 / 2,404 | 1,041 / 1,041 |
| Year 5 | 2,172 / 2,172 | 807 / 807 |
| All 1,095 days of years 3–5 | 2,162 / 2,093 | 807 / 807 |
| Gauges at ≥300 L/s all 1,095 days | 213 / 157 | 0 / 0 |
| Basins with wet and dry dates in years 3, 4 and 5 separately | 48, 44, 50 | 41, 34, 42 |
| Same basin mixed in **each** of those years | 44 / 437 | 34 / 332 |
| At least one hectare and mixed in any of those years | 0 | 0 |

Both starts give the same counts of basins with wet and dry days. These fluctuations involve small pools. A calendar pattern in nature remains unverified. On 281115 the third-year count loses 251 full-start locations by year five and gains ten, while 321492 loses 164 and gains none. Counts at 30 L/s depend on the weather interval even after initialization ceases to matter. The original [third-year flight checks](FEATURES.md) are unchanged. A longer supply requirement cannot add a gauge to the earlier all-days set.

The maximum absolute daily reservoir and transfer discrepancy in the continuation was 2.13 × 10⁻⁸ m³ or less. The largest discrepancy in the integrated excess stock against export and losses was 5.41 × 10⁻⁸ m³ or less. There is a 1.46 × 10⁻¹¹ m³ reversal of ordering in individual storage on 281115 within the numerical allowance. No negative flow difference was observed. This accounting leaves the previously documented [dry-day residuals](DRY_BALANCE.md) and the unresolved coupled basin budgets in place. A difference in two identically forced simulations does not audit every component of either simulation.

## Replay

Start after [the original three water years](WATER_YEAR.md) on each I4 map. Reuse the actual day 1,095 checkpoints. The browser calendar continues to show only the third year. The extension records the reservoir series at both initializations, complete yearly station counts, outlet series, stream hashes and the two new year-end checkpoints.

```bash
set -e
w="$W/head"
d=g14/integrated
python -B "$d/test_carry.py"
for s in 281115 321492; do
    out="$w/continuation/${s}a"
    python -Bu "$d/carry.py" "$w" "$s" "$out"
    cmp "$out/carry.json" "$d/i4/$s-carry.json"
done
```
