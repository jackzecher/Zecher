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

## Fixed-site results

Neither process gives appreciable ordinary longitudinal relief. Among 13,729,493 and 13,418,538 included pixel samples, uprooting changes 442 and 283 by ≥1 mm. Movement under gravity changes 252,695 and 300,259. The small directional shifts are consistent with disturbing a small part of the area, including stretches where a deposit smooths local relief. No centre is clipped and no eligible direction is undefined. Samples can repeat due to overlap.

| Terrain below 800 m | Across, median before → after | Along, median before → after | Along RMS before → after |
|---|---|---|---|
| 281115 · 8–20° | .02910 → .02908 | .02135 → .02134 | .04849 → .04841 |
| 281115 · 20–35° | .04356 → .04345 | .03369 → .03375 | .07110 → .07113 |
| 281115 · 35–50° | .06217 → .06246 | .04881 → .04908 | .10827 → .10828 |
| 321492 · 8–20° | .02855 → .02853 | .02206 → .02202 | .05702 → .05686 |
| 321492 · 20–35° | .04120 → .04111 | .03426 → .03432 | .08053 → .08043 |
| 321492 · 35–50° | .05783 → .05788 | .05227 → .05235 | .10865 → .10869 |

After refers to the pressure-triggered response using the initial axis. Wind changes no pooled median by more than 1.1 × 10⁻⁷. Extending the margin changes pooled medians by at most 0.00017 on these draws. The small differences can be comparable to the edge effect.

On the 35–50° terrain the reference median along the slope is .103 on the resampled mesh. Our two opening values are 47% and 51% of it, compared with 91% and 85% across. Potential forest gives .03981 and .04047 down the slope, thin nonforest .06428 and .07505. Neither is a comparison with matching *observed* cover. Elevation, geology and local angle also vary by class. There is no demonstrated causal effect of trees in that contrast. The next question is what makes steps in the underlying slope, including outside of these disturbed sites.

[Full 281115](i4/281115-bearings.json) and [full 321492](i4/321492-bearings.json) include both projection axes, post-event orientation, covers and every square. Empty classes have a count and no derived grade. Plane, wave, rotation, distance and flat controls run before sampling.

```bash
for s in 321492 281115; do
    python -Bu g14/integrated/bearings.py "$W/head" "$s" "$W/$s-bearings.json" mesh2 slope1
    cmp "$W/$s-bearings.json" "g14/integrated/i4/$s-bearings.json"
done
```

## I4 to I5 at the same locations

Restrict the following comparison to terrain below 800 m with slope 35–50°. Report median longitudinal residual grades on the 120 m interior. "Common" uses only pixels still in the band on both terrains, each measured along its own downhill direction. The fixed-direction comparison in the raw numbers projects both onto I4's axis. These are ratios of distances, not angles.

| Island | Centers | I4 | I5 | I4 common | I5 common | Shared pixels |
|---|---|---:|---:|---:|---:|---:|
| [281115](i5/281115-fixed.json) | I4 | .04881 | .04469 | .04146 | .04190 | 1,289,472 |
| 281115 | I5 | .05089 | .04556 | .04622 | .04164 | 1,218,124 |
| [321492](i5/321492-fixed.json) | I4 | .05227 | .04593 | .03972 | .03865 | 1,409,948 |
| 321492 | I5 | .03755 | .03374 | .02957 | .02874 | 1,691,278 |

On 321492 the decrease of 35% between the two original draws shrinks to 10–12% at identical window centers, and to about 3% on common ground. Projecting the common pixels onto the I4 axis instead raises their I5 medians to .04146 and .03171. The rotation of the downhill direction matters. On 281115 the sign on common ground even depends on the set of centers. Changes in the distribution of ground elevations and slope directions remain substantial. The different test on the [original three-site groups](i5/README.md#ordinary-sites-and-site-selection) can improve even while this statistic falls. The geometry of the two histories differs too much for an unmatched contrast to isolate a change in texture.

Opening values for [281115](i5/281115-bearings.json) and [321492](i5/321492-bearings.json) use the same native observer. See the [full commands](i5/README.md#rebuild-the-evidence).

## Same-coordinate audit planned after seeing the first I5 result

On 321492 the median longitudinal grade below 800 m at 35–50° is 0.03374 in I5 compared with 0.05227 in I4. The two 40-square draws repeat a random sequence over different meshes. This is not a fixed-location effect. Repeat all archived I4 centres on the raw I5 terrain and all I5 centres on I4. Use both seeds. When I6 is ready, repeat I5 to I6 and I6 to I5. Do not move the squares to stay on a particular hillside. Keep overlaps, fails and empty squares.

Within each set compute three contrasts at the original 120 m margin, using the same 600 m windows. First compare medians over each map's own eligible pixels in a given band at the common sites. Then use only pixels in that same band on both maps and project on each map's own downhill axis. Also project both onto the earlier map's axis on the common support. Record overlap, area, spread of changes by square, and separate marginal ground-height changes. Validate each original draw against its own archived counts and median. The intersection can favor places that have changed less. A site can differ in elevation, slope, aspect, hydrology and substrate between histories, even with identical horizontal coordinates. No pixel-level significance test.

## Recheck without soil or calendar inputs

[The native observer](bearings_native.py) uses the same measurements and independent assembly from the formation state and the potential forest estimate. The day 1,095 pressure is unrelated to original terrain gradients. It is unnecessary in this variant. Both I4 repeats recovered all 40 positions per island, exact counts for the opening slope and cover classes, and the pooled and within-cover statistics on both margins (relative tolerance 10⁻¹¹, absolute 10⁻¹⁴). The paired observer also requires post-movement directions to exist, a condition that removed no samples here.

```bash
d=g14/integrated
for s in 281115 321492; do
    python -Bu "$d/bearings_native.py" "$W/head" "$s" "$W/$s-opening.json" --reference "$d/i4/$s-bearings.json"
done
```
