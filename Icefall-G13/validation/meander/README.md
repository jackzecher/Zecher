# Why the large angular bends survive

**Keep this experiment outside the release.** An exact fit through all the current receiver locations still leaves implausible right-angle turns. The trial often softens a drawing at high subdivision. It worsens the sharp-turn counts when both curves use the same number of samples. The two near-mouth figures use a diagnostic location, the largest native turn within 250 m of the highest-discharge outlet among links carrying at least 0.5 m³/s. They make no claim about prevalence. All exported river chains enter the numerical comparison.

Run `python -B validation/meander/reconstruct.py` from the release root with the stage 6 NPZ files, packed binaries and basin atlas JSONs present. It emits per-seed evidence and diagrams only in this folder. The saved browser viewer and simulation remain unchanged.

## Direct coverage

| Measure | 281115 | 321492 |
|---|---:|---:|
| All active native links | 15,472 | 10,454 |
| Links eligible to move | 10,714 | 6,662 |
| Maximum measured lateral shift in m | 2.43 | 2.36 |
| Released turns above 45°, high-discharge knots | 285 | 92 |
| Candidate at two segments per link | 331 | 115 |
| Candidate at eight segments per link | 187 | 59 |
| Released total absolute turn, high-flow °/km | 1,543 | 1,560 |
| Candidate at eight segments, high-flow °/km | 1,684 | 1,739 |

The table above requires at least 0.5 m³/s on both incident links for knot statistics. The release uses one midpoint and two segments per native mesh link. A smaller angle at the exact knot may simply move turning into neighboring segments. The JSON also compares directions with equal physical arms on each side of a shared knot. The physical-arm comparison uses the discharge at the knot itself, at least 0.5 m³/s. It omits knots too close to a reach endpoint for either curve.

| Island | Length of each arm | Shared knots | Turns above 45° in release | Turns above 45° in candidate |
|---|---:|---:|---:|---:|
| 281115 | 10 m | 1,515 | 304 | 334 |
| 281115 | 20 m | 1,411 | 347 | 354 |
| 281115 | 40 m | 1,212 | 156 | 160 |
| 321492 | 10 m | 489 | 96 | 116 |
| 321492 | 20 m | 457 | 123 | 125 |
| 321492 | 40 m | 383 | 55 | 55 |

At every physical support above, the candidate's count is equal or worse. These findings are comparisons within two development maps. No observed river has been graded against this diagnostic.

## Continuous geometry contract

The program identifies each release link against the original triangular mesh. It verifies the receiver, discharge at the donor and original packed confluence wiring. It checks all endpoints in floating-point simulation coordinates. The packed viewer stores float32 locations, giving a maximum recovered difference below 1.4 mm. Discharge stays constant within the open link and changes at the downstream knot as in the stored arrays.

At a shared knot the tangent proposal is the sum of incident directional momentum fluxes. Each proxy is proportional to the square of the channel-forming discharge divided by the parabolic section area. This is an interpolation hypothesis. It does not solve transverse momentum, bank migration, erosion or flow around an obstruction. A cubic transverse graph minimizes integrated squared second derivative for the selected endpoint slopes. The axial coordinate increases linearly. Its four Bézier controls remain inside a limited corridor.

Each triangle is split into three sectors by joining its centroid to its vertices. For each edge the corridor is a narrower diamond contained in its two sectors. Each upper or lower midpoint height corresponds to the lesser of the slopes from the two end vertices toward that side's centroid. Different edges have disjoint open sectors. The strictly advancing axial coordinate prevents loops on a link. The cubic stays in the convex hull of its controls. A separate pairwise test found zero proper intersections of the eight-segment approximations.

Where either native endpoint lacks loose cover sufficient for the inferred bankfull depth, the trial keeps the native straight chord. Pond, ice and coastal transitions are locked. Elsewhere the displacement cannot exceed the interpolated half width. On each side, the reconstructed bedrock and the required floor are affine on the triangle. Limiting the controls by the positive transverse rock gradient on that side keeps the centerline floor above the resolved rock. The bound still holds if a curve crosses its own chord because opposite-sign contributions reduce its displacement on the tested side. An independent barycentric calculation sampled 65 positions per link. No sector exits or new centerline rock violations were detected.

These guarantees apply to the native piecewise-affine model and centerlines only. They do not verify bank envelopes, true sediment continuity, undetected rock, the viewer's finer terrain, hydraulic conveyance or 3D water contact. A defensible replacement would evolve the channel position across mesh faces using the coupled water and sediment solution, then retain those actual positions and flow identities across levels of detail. Arbitrarily moving a current knot would invalidate its geological and hydrological evidence.
