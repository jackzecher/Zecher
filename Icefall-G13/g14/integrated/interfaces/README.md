# An uncut rock layer can change the predicted incision

The [fixed comparison](../INTERFACES.md) separates errors in material choice from later adjustments to account for limited supplies of sediment. The [boundary test](../boundary_case.py) isolates the cause with a single river vertex draining to an ocean vertex. The other comparisons replay individual calls on archived development inputs. **None changes a saved island or the six evaluation runs.**

## A counterexample

Set the water discharge at 10, the channel link length at 5, the initial elevation at 30 m, and receiving stage at zero. Take one unit of time, 10 m² of active area and no incoming sediment. With loose material to a depth of 2 m, the first rock ends at 4 m. Set the erodibilities in order to 1, 0.05 and 0.05 times the ratio below. These are synthetic coefficients to exercise the branch logic. With cut depth c in metres and integrated work W(c), the scalar equation in the units of this control is

```math
W(c)+0.2c = \frac{\sqrt{10}(1-\exp(-5))}{5}(30-c).
```

Each portion of the cut contributes its length divided by its own coefficient. The unique root lies between 2 and 4 m. Consequently changing only the deepest rock should have **no effect** on the solution.

| Relative erodibility below 4 m | Released cut, m | Free switching at pass 96 | Boundary method, m |
|---:|---:|---|---:|
| 0.50 | 2.729273 | Settled | 2.729273 |
| 1.00 | 2.729273 | Settled | 2.729273 |
| 1.50 | 2.729273 | Settled | 2.729273 |
| 1.75 | 1.840625 | Cycle | 2.729273 |
| 2.00 | 1.555737 | Cycle | 2.729273 |
| 2.25 | 1.276245 | Cycle | 2.729273 |
| 3.00 | 0.468653 | Cycle | 2.729273 |
| 4.00 | 0.000000 | Cycle | 2.729273 |

[Unrounded observations](boundary.json). A loose-only extrapolation suggests 10.308 m. At ratio 2 that lands beyond the second contact, whose extrapolation suggests 1.556 m, inside the loose cover. A direct jump keeps skipping the physically relevant layer in both directions. Disabling the reverse jump after six iterations can produce a false stop. At ratio 4 the extrapolation even predicts deposition. With no incoming stock the final clip reduces that result to zero. A work check confined to positive cuts cannot detect that particular failure.

The first independent reference solve used the full 0 to 30 m bracket. Its exact-repeat check failed by 4.44 × 10⁻¹⁶ m as the excursions into the deepest unit changed the root finder's search. The sign change in the 2 to 4 m interval holds in all eight cases. Bracketing there reproduces the same floating-point number for every case. Both reference results are retained. In the [original column controls](controls.json) the inherited no-power test still makes a cut of one unit in the last place. The comparison to exact zero fails. All 800 independent integrations and the equal-strength comparisons passed. The short controls settle before the new boundary step is needed. The last five cases above exercise that step.

## What changed

On a private copy of each input, [the probe](../work_probe.py) uses the I6 ordering and work calculation. The [experimental step](../pivot.py) allows switches both ways. After ten unconstrained full updates, it starts inside the active interval, projecting the current cut to the interval with an initial inset of at most 1 mm and at most a quarter of the interval width. This inset is only used for initialization. It does not change the work diagnostic or the acceptance test.

For each terrestrial routing tree, move its vector of cuts toward the affine solution until the first material boundary. Change to the adjacent material only at that vertex. Maintain the other cuts at the same fraction of the proposed displacement and solve again. Ties use the first vertex in routing order. A basin with no violated interval needs no switch. Preserve the original transport, pond settling, finite supply and overbank rules. This is a candidate numerical procedure with a 256-pass cap. There is no general proof of convergence. At a failed cap the last values are for diagnostics only. A repeating label fingerprint flags a possible period when the last three blocks match. The single-column extrapolations explain the mechanism independently of the fingerprints.

At recovery, calculate the actual overlaps of the cut with the loose cover and each bedrock unit. Compare the directly integrated work with the selected affine law in equivalent metres. Report incorrect material labels, volume-weighted absolute discrepancies, solid export, global balance, minimum loose stock and the volume of proposed deposition clipped for lack of available sediment. A positive volume of clipped deposition remains a numerical concern even when the global balance closes. Crossings from sedimentary rock into crystalline rock during one advance remain outside the integrated law.

## Reproducing the original calculation

For I5, the first attempt with a one-unit version of the I6 probe failed exact comparison. At step 333 of 321492, 61 bed entries differed, by up to 5.684 × 10⁻¹⁴ m. Merely restoring the single-unit expression also failed. Compiling both local sources with the original flags plus GCC's optimized tree dump reproduced their respective binary hashes. The original subtracts the loose offset from the opening elevation with a fused multiply-add. Recording the product as an intermediate prevented that contraction. The [I5 probe](../single_probe.py) asks explicitly for the fused operation and rejects any stacked input. The check still requires exact array equality. An earlier test harness also rejected an unsigned diagnostic pointer before reaching the numerical check. It now passes that buffer directly with its native type.

## Reproduction

Use the histories from [I5](../CONTACT.md) and [I6](../SHEETS.md), retaining the closing states and the restart arrays. The probe can also read losslessly compressed arrays with suffix .npz.zst. Run with [one thread](../REPLAY.md) and use empty destinations. The input reader checks the archived digests before advancing to the first fluvial call. All mutable arrays are copied. The observer stops at that call. The subsequent history never consumes the trial solution.

```bash
set -eu
d=g14/integrated
a="$W/sheetsa"
b="$W/contact"
p="$W/probec"
q="$W/probee"
o="$W/interfaces"
mkdir "$o"
python -Bu "$d/work_probe.py" prepare "$a" "$p"
python -Bu "$d/test_pivot.py" "$a" "$p" "$o/controls.json"
python -Bu "$d/boundary_case.py" "$a" "$p" "$o/boundary.json"
python -Bu "$d/single_probe.py" "$a" "$p" "$q"
for s in 321492 281115; do
  for n in 1 2 3 4 5; do
    python -Bu "$d/work_probe.py" run "$a" "$s" "$n" "$p" "$p/sheetsa$s-$n.json"
    python -Bu "$d/work_probe.py" run "$b" "$s" "$n" "$q" "$q/contact$s-$n.json"
  done
  python -Bu "$d/work_report.py" "$a" "$p" "$s" "$o/i6-$s.json"
  python -Bu "$d/work_report.py" "$b" "$q" "$s" "$o/i5-$s.json"
done
```

## 321492

All five [I5 inputs](i5-321492.json) settled in four passes with the released law, both free comparisons and the candidate. Each recovery matched the original arrays. There was no change in height or export. This comparison uses a single effective rock and cannot detect basal crossings. The [five I6 inputs](i6-321492.json) are different physical states at the same five dates. In each case both free comparisons failed to settle, with alternating assignments still present at 96 passes. Every released I6 result had an inconsistent positive cut. The candidate passed the material, stock and global mass checks on all five.

| Step | Original wrong rock count | Largest original defect, m | Candidate passes | Largest absolute height change, m | Export change, m³ | Remaining clipped deposition, m³ |
|---:|---:|---:|---:|---:|---:|---:|
| 333 | 1 | .004771 | 14 | 6.969 | +390,449 | 5,532.4 |
| 483 | 24 | 3.399740 | 22 | 16.267 | +556,502 | 5.7 |
| 683 | 17 | 1.206856 | 29 | 1.369 | −3,927 | 8.9 |
| 763 | 17 | .523908 | 19 | 2.503 | +17,927 | 5.8 |
| 814 | 15 | .361126 | 17 | 1.271 | +2,085 | 127.9 |

The largest independently calculated candidate work discrepancy was 4.22 × 10⁻¹³ m or less. At step 814 another 15.63 m³ of the cut went below the basal contact without integrating the change into basement. All five calls still clipped proposed deposition. Even a precise solution of this material subproblem can redistribute sediment, affecting tributaries and downstream cells. The unchanged I6 history still contains 18,573 positive cuts above the work diagnostic in 712 of its 865 advances. Its largest discrepancy was 36.94 m. A new history would be necessary to show that this procedure works throughout formation.

## 281115

The [I5 comparison](i5-281115.json) reproduced every mutable array from the uninstrumented single-call control. Every policy met the material check in four passes except at step 763, where all took five. No heights or exports changed between the policies. On all five [I6 inputs](i6-281115.json) only the boundary procedure met the material check. Both free trials failed, and label fingerprints still alternated in the 96-pass trial.

| Step | Original wrong rock count | Largest original defect, m | Candidate passes | Largest absolute height change, m | Export change, m³ | Remaining clipped deposition, m³ |
|---:|---:|---:|---:|---:|---:|---:|
| 333 | 12 | 6.894060 | 21 | 5.588 | +923,017 | 3,294.8 |
| 483 | 30 | 4.735035 | 22 | 12.271 | +475,547 | 4.1 |
| 683 | 41 | 1.689849 | 26 | 11.287 | +76,748 | 14.3 |
| 763 | 14 | .609046 | 19 | 5.262 | +31,946 | 7.2 |
| 814 | 19 | .217789 | 14 | 1.519 | +1,985 | 19.4 |

The largest independent work discrepancy with the candidate was below 4.51 × 10⁻¹³ m. None of those five calls recorded unresolved basal volume. The complete, unaltered I6 formation still had 29,675 positive cuts over the diagnostic on 734 dates, up to 38.94 m. In both histories the explicit count of actual hard cuts ending in a different hard unit was zero. Checking only that counter misses cuts that wrongly used a rock equation while still in sediment.

The captures cover ten I6 inputs and ten I5 inputs from two repeatedly studied islands. They show a failure of the original I6 material law and a candidate that solves the sampled cases. They do not measure the prevalence of that failure in new worlds or establish a remedy for every step. The evidence for finite supplies, the solid and water budgets of a new history and the final topography have to come from their own checks.
