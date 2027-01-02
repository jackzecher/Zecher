# Independent recipient oracle

Recorded 1 January 2027 before native testing. The input contract covers nonempty arrays of finite, nonnegative binary64 volumes for one recipient. No hydraulic simulation or spatial changes.

For every distinct height capacity, compute total demand at that ceiling directly by set membership. Use exact integer ratios of the input floats. Apply every ceiling separately to every eligible demand. Compare the compiled routine to the exact fractions and their correctly rounded binary64 values. Check bounds on each result, every nested sum, common relative shares at equal capacity, and nondecreasing admitted fraction with capacity. Report departures from exact arithmetic including roundoff. Keep ordinary values separate from floating-point boundary stresses.

Use manufactured profiles including nested and repeated capacities, exact saturation, empty demand, impossible positive demand at zero capacity, very small volumes, near ties, and high dynamic range. Include 48 deterministic pseudorandom recipients with 4, 8, 16, 32, 64 or 128 requests, one plan area per recipient, and demands at most 38% of individual room. Preserve every draw. They approximate ranges for a stress test and carry no claim about actual arrival frequencies.

Test reordering, splitting a request into two equal same-head parts where the total remains exactly representable, insertion of a zero request, and common power-of-two rescaling where exact. Keep all native failures and distinguish bit changes from physically large discrepancies. Contrast total admission with a feasible maximum under the same nested ceilings. That maximum is a diagnostic, with no proposed change of objective or calibration. Check whether a request whose acceptance cannot increase can still suppress other senders. Test one-recipient behavior only.

