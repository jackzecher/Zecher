# A finer survey of obstructed channels

Registered before inspecting candidate continuity counts, 1 January 2027. The two development islands are fixed. These screens diagnose mechanisms. No held-out runs or claims of acceptance are involved.

## Hypothesis

Obstacles much shorter than one metre can protrude above the water between G13 hydraulic controls. The renderer includes them at its 5 cm footprint. A longitudinally undersampled calculation cannot respond to all of them. Even an exact normal-depth calculation on each transect can route water into disconnected pockets, misidentify a side channel or violate energy balance. A numerical refinement experiment should expose both effects.

## Design

1. Replay the published observer on the unmodified demo HTML. Require identical output files. On 281115 and 321492 respectively, the original reports have 49/94,980 and 31/64,380 dry sections. The original four local screens find no connection on 28 and 15 maps.
2. Use the published viewer to measure the incident surface and positive grain protrusions at the same 5 cm footprint, on centered transects spanning each modeled bank. Start with 24 equal intervals in the original parabolic coordinate. Store 20 longitudinal subdivisions of each existing interval, including knot positions. The measured sections share one datum on the reach axis. The solver must never read a list of defects.
3. Compare factors 1, 5, 10 and 20 at 24 panels, and repeat at 12 panels for a transverse sensitivity check. Quantify numerical error, stage, velocity, bank exceedance and adjacent upstream rises. Compute the area at the backed-up stage including at original knots. Hold geometry, discharge, the normal-depth law, existing downstream storage constraint, display threshold, cameras and shader constant. Shared junctions use the downstream observation. Preserve the complete old controls as a separate comparison.
4. Evaluate the original quarter sections on both seeds in the browser, including all newly dry locations. Recheck the original 80 windows even if a transect becomes wet. Use edge and diagonal connectivity at 5 and 2.5 cm, to three nominal half-widths, plus shifted samples independent of solver stations. Compare width and head at matched locations, including unremarkable sections. Include every regression. Keep cases with inconsistent connectivity unresolved.
5. Record falsifying cases on synthetic sections. A zero protrusion on the analytic bed must recover the reference stage. A uniform upward translation must translate the solved stage. Positive obstruction must not reduce required stage for the same discharge. Duplicated junctions must agree; adding a downstream control must never reduce upstream elevation. Reject nonpositive through-flow for this observer, which only receives mapped flowing reaches. Test the zero-supply boundary in the separate hydrological model.
6. Report the strongest remaining counterexamples. A path or a wet pixel cannot establish passage of the actual discharge. Flag spill, rapid transitions, unmet conveyance and disconnected pockets separately. The next experiment should test physically distinct alternatives with measured water, momentum and contact checks.

## Scope

This first numerical experiment keeps G13's friction approximation and level-pool backwater. The exported flow volume is a rate. No extra source, cosmetic coating, local excavation, relocated clast or forced feature is allowed. Without resolved overbank storage and routing, the approximation cannot certify M03–M05. A control in this experiment is a sampled hydraulic section, independent of any acceptance threshold. A detailed survey of an already generated bed has no effect on its history.

For hydraulic interpretation see Nitsche et al., [Macroroughness and variations in reach-averaged flow resistance in steep mountain streams](https://doi.org/10.1029/2012WR012091), and USACE, [HEC-RAS Hydraulic Reference Manual](https://www.hec.usace.army.mil/software/hec-ras/documentation/HEC-RAS%20Hydraulic%20Reference%20Manual-v6.4.1.pdf). These sources motivate examining step and boulder resistance and checking for critical controls. They do not calibrate this model.

## First replay

The GitHub checkout has a split demo for web hosting. From the repository root, run `python standalone.py` first, then `cd Icefall-G13`. The scripts below use the resulting hash-verified standalone page. The archived offline package already has that exact page in ../demo and can use it there instead. Set ICE_CHROMIUM to a browser with WebGL 2 support. Run the following in an environment with the project's pinned dependencies.

```sh
html=../standalone/Icefall-G13.html
mkdir -p runs/g14-water/ref
FLOW_DIR=runs/g14-water/ref python validation/continuity.py "$html" 281115 321492
for s in 281115 321492; do
  cmp runs/g14-water/ref/$s-between.json evidence/controls/$s-between.json
  python g14/flow/survey.py --html "$html" $s
done
```

The bundled demo has SHA-256 ce5dc05f331cb191971d7ff89624b453d827e5f0299006f1cf6fe678bb3ad03c. Both cmp checks passed with Chromium 158.0.8127.0 using SwiftShader. The two reference outputs have SHA-256 values 1777c6548c0c690908daefeac7056a4350e580a0d70a633806e35b676f1de04e and e9fd1e86a850842213f7d1f6e0efab2ce6d7b4b21aed69dad275a656c51f7815. A broken system Chromium path failed to start on the first attempt. The explicit path to the compatible headless build resolved it.

## Solver and controls

```sh
python g14/flow/test_hydraulics.py
for n in 1 5 10 20; do
  for m in 24 12; do
    python g14/flow/grid.py --html "$html" --factor "$n" --panels "$m" 281115 321492
    dest="runs/g14-water/solve-$n-$m-receiver"
    FLOW_DIR="$dest" python validation/continuity.py "$dest/candidate.html" 281115 321492
  done
done
```

On 1 January all 10 synthetic and implementation controls passed. The comparison with the independent bisection routine uses 480 generated profiles. This initial result makes no claim about a real river. The full surveys and browser observations are separate.

The Newton solve uses the same normalized strip rule as the baseline and a reference-level lower bound. It does not remove sediment or add discharge. Geometric volume is estimated by integrating over the same sampled nominal sections before and after changing head. This measure double-counts any overlapping interior footprints at bends and omits all water beyond the nominal edges. The overtopping counters compare both stages at the same grid positions. A positive change in stored volume requires a filling transient and source account before this approximation can be promoted. Flow along the axis inherits the original piecewise constant segment discharge. Repeated junction knots use the receiving section. Comparisons of stage, area and discharge are independent of any wet-pixel classification.
