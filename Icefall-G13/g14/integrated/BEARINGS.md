# Which way is the missing relief?

Extend the [original tests](../../SPEC.md) with a directional diagnostic. Keep all sites from the original ranking. A mean dominated by rough outliers can conceal a smooth median. Measure both. Freeze this plan after seeing the earlier reviewer's real and development measurements and [the paired R2 outcomes](FAILURE.md), before examining the new directional results for either I4 world.

For each island sample 40 native vertices with PCG64 seed 7 without replacement, weighted by projected area among nonmarine vertices with bed above 5 m. Sample 600 × 600 m squares at 1 m cell centres from actual triangles, using an exterior margin of 120 m per side. Use identical positions for all comparisons, allowing overlap. Check the margin against one of 161 m on the opening mesh, since a four-sigma Gaussian at 40 m reaches 160 m and a gradient one metre more. Keep both. Clip centres inward only at the outer model boundary. A square with no contributing pixels remains in the record.

Use a Gaussian at 5 m to define the angle with the horizontal. Use gradients of a Gaussian at 40 m as the coarse slope direction. Project the gradient of the 10 m blur minus the 40 m blur onto this direction and its perpendicular. Record RMS and median absolute grade for both components on the opening, the [wind surface](THROW.md) and, independently, the [one-metre release](FAILURE.md). Keep the orientation and eligibility of the opening terrain for matched pixels. Include a second measure on the closing orientation for comparison. Only complete bed grids are usable. Exclude pixels at or below a 100 m distance from ground below 2 m. Report below 800 m and higher terrain separately. Check the three bands 8–20°, 20–35° and 35–50° and retain gentler and steeper bands too. Identify effectively flat coarse gradients separately where direction is undefined. Record the total number of pixels affected by at least a millimetre within the sample.

Use linearly interpolated initial potential cover and material depth beneath each pixel. Split dry ground by ≥50% forest, less than 5 cm loose soil outside that forest, and remaining ground. Retain a separate water or ice class for any triangle touching a modeled pond, ice or sea. Also keep a pooled below-800 m comparison including all covers. Summaries weight each eligible pixel equally including overlaps. Squares within an island provide no independent island replication. Verify projection and rotational covariance on planes and waves. Check rises as well as decreases. A change is of little use if it raises only the general roughness or only the upper tail, while ordinary longitudinal detail stays absent. No new acceptance cutoff.

The external reviewer supplied the following rounded LINZ CB08_10000_0104 comparison, with 19 eligible squares and artificial degradation to a 20 m jittered triangular lattice. Real samples and the downsampling code were not available locally. Treat these as independent reported context without reproducing the original measurements or attributing any terrain change to their cause.

| Angle | Native RMS across / along | Resampled RMS across / along | Resampled median across / along |
|---|---|---|---|
| 8–20° | .084 / .119 | .071 / .096 | .043 / .049 |
| 20–35° | .125 / .165 | .103 / .122 | .054 / .052 |
| 35–50° | .177 / .221 | .147 / .190 | .068 / .103 |
