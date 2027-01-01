# Daily step error test

The accuracy of the transient river model is open. We selected three intervals by weather alone after drawing the common five-year sequence, before running alternative hydrology. For days since the end of year 2, the longest dry spell starts at day 54 (16 days), the largest one-day total is at 268, and the largest 7-day total begins at 656. Use the **earliest** instance of each maximum. Include 4 days before and 6 days after. Keep the same initial state for each replay at the beginning of each window. Use the original 1-day trajectory up to that point, explicitly measuring restart fidelity. Apply the same daily forcing at 1, 2 and 4 substeps, flip the initial sweep direction at daily resolution, and test bypass of pond delays separately. A bypass changes the previous pond inventory handling. Check the code and preserve rather than release any previous pond stock in that experiment. From the very beginning also compare dry versus 70% soil and empty versus S1 pond inventory over 30 days. Keep the initial aquifer head unchanged. Do not treat the empty state as climate history.

Measure all stored stations with finite solutions. Report the number of 8 and 30 L/s visibility changes, spatial extent weighted by reach length, maximum and median of station-level differences, the sum of absolute differences divided by the sum of reference discharges, and total sea export separately. Keep the freshwater sub-budget error even on dry days. The 2 to 4 step difference should shrink compared with the 1 to 2 step difference. A shrinking difference is not a convergence pass. Report any reversal and test whether numerical error competes with the effect of pond storage itself. The independent experiment bypasses only surface retention and evaporation. It does not remove the fixed subsurface drainage boundary condition. This test does not resolve subdaily river peaks or validate the reference flow.

## Result • 1 January 2027

**Do not rely on S1 to decide where a stream starts.** Across all six intervals the choice of which way to sweep faces first changed the station flows more than removing surface pond delays. In the dry stretch the traversal mattered about 19 and 31 times as much on this measure. Conserving water did not prevent this. In S1 an early transfer can fill a cell before its outlet has transmitted water. That cell passes excess to the stream immediately. A later transfer can instead refill the storage the same outlet has freed. Alternating the order each day does not remove the difference.

The first five columns after the interval show station error in percent, the total absolute change divided by summed comparison flow. In the first three columns the second integration is the reference. In the next two it is the daily S1. The last column compares total absolute daily changes in export to total export at four substeps. Station differences count the same water repeatedly downstream. Export counts it only once.

| Seed | Interval | 1 to 2 | 2 to 4 | 1 to 4 | Reverse | No pond delay | 1 to 4 sea |
|---:|---|---:|---:|---:|---:|---:|---:|
|281115|dry|7.023|1.853|7.988|11.803|0.615|5.66|
|281115|storm|3.383|1.325|4.179|4.782|0.573|3.78|
|281115|week|4.119|1.374|5.003|7.233|0.400|3.78|
|321492|dry|11.806|2.439|12.532|21.029|0.674|6.13|
|321492|storm|5.162|1.610|5.766|8.763|0.504|4.19|
|321492|week|6.375|1.685|7.310|12.783|0.370|4.57|

The 2 to 4 discrepancy shrank in every case. None is a certified reference solution. Starting dry instead of using original soil and pond stores changes the first 30 days by 23.4% and 20.0% respectively. Initialization is distinct from discretization.

### What you would see on the map

One step against four. Changes count station-days on opposite sides of a flow threshold. Length counts each ordinary reach once if it ever changes during that interval. The final column is the longest one-day difference at 8 L/s. For example, a location that changes on two days contributes two changes but contributes its length once.

| Seed | Interval | Changes at 8 L/s | km | Changes at 30 L/s | km | Max day km |
|---:|---|---:|---:|---:|---:|---:|
|281115|dry|30,546|134.9|16,530|95.8|43.90|
|281115|storm|12,421|152.4|7,684|107.9|49.44|
|281115|week|25,503|263.9|13,777|173.3|85.03|
|321492|dry|27,415|113.1|12,858|72.3|39.27|
|321492|storm|9,749|114.4|6,508|81.8|41.74|
|321492|week|19,216|196.5|11,423|132.9|66.11|

All 3,550,260 baseline station-days match their archived float32 values including startup. The largest recorded error across the six daily budget checks was under 0.00000214 m³. Both [281115](evidence/281115-refine.json) and [321492](evidence/321492-refine.json) include station percentiles from minimum through median, 90th, 95th, 99th and maximum. Reproduce after [the primary experiments](METHOD.md) with the original 5-year archive.

```sh
for s in 281115 321492
do
  python g14/seasons/refine.py runs/stock runs/g14-supply runs/g14-seasons/primary runs/refine "$s"
done
```

The [simultaneous solve](../transient/PLAN.md) is a separate registered experiment. Keep the S1 calendar available as evidence even if the solution changes.
