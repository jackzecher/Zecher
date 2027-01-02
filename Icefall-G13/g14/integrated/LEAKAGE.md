# Can the basins support a full lake?

The [daily experiment](WATER_YEAR.md) uses the same one-way groundwater boundary as the annual mobile survey. Changing initial storage alone does not release that constraint. A separate reviewer found drawdown risk on different island histories. Register this check before measuring the corresponding risk on all four I2 and I4 development beds.

Start at the archived annual mobile solution. Reproduce point sources, ocean arrivals and head closure. Use the same conductances, evaporation already deducted, modern recharge, yield, sea level and flow graph. Keep all original mode 2 lake vertices at their spill head. Permit groundwater to leave these vertices whenever an adjacent head is lower. Continue to prohibit supply from the ocean. Omit the fixed lake vertices from the nonlinear solve for mobile heads in both treatments. Use the strict annual tolerances and count every face once in an independent mass check. Test a cell between high lake and sea, a closed lake and an isolated marine outlet. Require the original one-way answer at zero leakage.

For each connected inundated pool in the daily survey collect net groundwater returns and all water arriving from upstream. Route the upstream surplus at the original spill vertex. Do not propagate deficits through downstream rivers as negative discharges. Report the amount missing to hold the full boundary where a pool has a negative annual balance. This amount is hypothetical and cannot be added to the simulated water. Record both affected lake counts and capacity, main outlet, and changes above 10% on the original dry channels at or above 30 L/s. Show the largest and deepest pools on each seed independently, including wet and empty initial storage at each year end. Report the number of shallow inundated vertices without a fixed lake boundary.

A negative balance rejects simultaneous full stages under these assumptions. A positive balance is insufficient to establish perennial water. Sustained leakage depends on evolving stage, shore, permeability and precipitation. This experiment gives a diagnostic, not daily water levels to substitute for the existing test or a confidence interval. Do not move the sill, change terrain or reduce leakiness to rescue a result.

## Results

All three small groundwater and connected-pool controls passed. For three of four island histories, strict replays recovered the one-way solution before opening the lake boundary. At the fourth, [I2 281115](i2/281115-leak.json), four points with 1.46 to 4.04 m of thin ice are lakes in the annual boundary but outside the daily inundation. The common membership test rejected this case before solving. The loss of that comparison is included in the evidence.

| Annual comparison | [I2 321492](i2/321492-leak.json) | [I4 281115](i4/281115-leak.json) | [I4 321492](i4/321492-leak.json) |
| --- | ---: | ---: | ---: |
| Full pools with shortfall | 46 / 208 | 75 / 437 | 60 / 332 |
| Share of spill capacity | 8.37% | 0.014% | 20.52% |
| Shallow wet vertices outside fixed boundary | 241 | 531 | 460 |
| One-way groundwater return at fixed lakes, million m³/yr | +3.910 | +8.219 | +3.215 |
| Two-way return, same units | −8.829 | −8.872 | −10.092 |
| Missing to maintain all full heads, same units | 8.816 | 9.851 | 7.447 |
| Primary marine outlet, one-way m³/s | 2.143 | 3.688 | 1.874 |
| Primary marine outlet, full with leakage m³/s | 2.272 | 3.779 | 1.877 |
| Dry channels changing more than 10% | 0 / 5934 | 239 / 8091 | 18 / 5844 |

The fixed-node return includes locally assigned recharge and net groundwater exchange. A negative figure means water flows back into the aquifer. The channel count uses all nonmarine, nonpool vertices outside the ice class at or above 30 L/s. The main outlet itself can be larger in the fixed-head test because water from a leaky basin can reach a different basin. The sum over the coast includes hypothetical full-head support and must have the reported deficit subtracted before comparison with supplied water.

On I4 281115 the 139 m basin has a positive annual balance of 39.43 million m³ in this test. Its original water supply and initial storage still warrant separate inspection. On I4 321492 the deepest basin has a 4086 m³/yr shortfall. The annual screen identifies locations for a time-varying groundwater test. These results alone give neither the lowering of the lake nor actual downstream flow.

## Reproduction

After completing the extended annual solution and creating the [weather network](WATER_YEAR.md), run each treatment and development seed separately. The unmodified code stops with `unmapped lake` for I2 281115. Annual, stage and daily input hashes must agree. The network file is read only.

```sh
d=g14/integrated
python -B "$d/test_leak.py"
python -Bu "$d/leak.py" "$w" "$s" "$w/audits/$s/leak.json"
```

Every signed budget uses the survey's zero-based identities. `net_m3yr` is the balance for each connected pool including all positive upstream spills. The recorded output contains both terms of that sum. The interactive map numbers the same pools starting at one.
