# Continuation stress

Recorded 1 January 2027 after the original 75-tree comparison, before any runs in this supplement. The earlier panel converged in very few iterations. This supplement explicitly tests the originally observed three-cycle under tied changes and coupling to a finite sediment supply. Keep every case separate from the original panel. Apply the same tolerances, independent decimal oracle, reversal of storage indices and datum shift.

* Include the single three-cycle line from [the C7 audit](../column_audit/README.md).
* Duplicate its two upstream reaches into two chains feeding the same junction. Halve each branch area, water discharge and low-flow threshold and divide its lengths by √2. This preserves the normalized branch equations and total input to the junction in exact arithmetic. Move only the first donor elevation by 0, ±2⁻⁴⁰ m, ±10⁻⁸ m and ±10⁻⁴ m. Retain exact and approximate ties.
* Attach a second branch to the original junction using the empty-headwater source example scaled by factors of 0.0001, 0.001, 0.01, 0.1 and 1 in water discharge, threshold, area and incoming sediment volume. Set the upper tributary cover to zero to stress the supply and exposure corner. Prescribe positive initial drops. The downvalley water discharge includes this new tributary, so its weight need not leave the original cycle unchanged.

These are deliberately severe numerical inputs, with no sample-frequency interpretation. A negative return that preserves every supplied array is a controlled rejection. Record it separately from accurate solutions and false success.

