# Interventions after the first island survey

The two development seeds, outer clock, native mesh, rainfall and all existing tests remain fixed. Keep the original history on disk. Search no other seeds. A detector never influences the island. The 1.5 km disk around (21500, 17300) m is an observation in the native coordinate system for comparison across resolutions. It is outside the model.

## I2 · Water before spreading

Recompute inland water above the new bed after coastal delivery. Exclude active ice as in the [inland correction](../numerics/pond_stage.py). Leave the marine mask and original time step untouched. Expect fewer adverse links and less stripping of exposed ground. Record all dates including transitions. Inspect rock beneath loose sediment as well as terrain at the surface.

## I3 · A river arriving after the coast has moved

I2 produced extreme rises when a load reached a point just above the productive tide. Independently flood from eligible ocean rim cells on the **post-attack** terrain at the same tide, with the original flotation criterion. Test the disconnected total against the original plume account. Leave the plume and its connected deposits unchanged. Only the new disconnected grains are available to move by gravity, as in the [gravity end member](../turnover/MOUTHS.md). Apply the inherited repose process on native edges until a scan transfers no more at its original tolerances. Crust and pre-existing deposits must be unchanged in that operation. Preserve the rest of I2 including the mask used by marine spreading. This isolates the stock treatment through all dates and meshes. It approximates rapid settling with no onward freshwater transport. It cannot establish the true deposit location.

Compare the maximum arrival rise, remaining rise after spreading, and maximum end bed over the full histories, alongside all inherited tests. Expect fewer extreme positive excursions. Re-evaluate old and new links regardless of outcome. Replay the worst I2 321492 end-of-spreading date at −1,125,000 years from the preceding checkpoint, follow the same receiving vertex through the next date and verify the unaltered replay against its three archives. Use a passive control with the same observer. Never suppress a failing date.

## Variable pressure

Check I1 281115 from −60 to −22 ka with independent active-graph compaction, B1 and [B2](../pressure/PLAN.md). No change to physical arrays in this test. Require the three raw archives to match. Compare pre-cut and post-cut path minima for zero, loaded hydraulic, pure and air-saturated limits in water-equivalent metres. For intervention test the hydraulic case as the most generous loaded end member, with the full unmodified requested load after the existing local limit as an upper bound. Fresh grains on the ice path include cover and rock minus the fraction released separately as till. An arriving upstream fluvial load, pre-existing pending stock, water stored below ice, conduit friction and deforming till remain outside that bound. A feasible pressure window does not prove a real flow.

Compare the proposed excavation before and after limiting, actual loaded pressure checks, the rock floor at fixed geographic locations, and final geometry. Preserve nominal ice thickness during each experiment. If paths pass at their allowed limit, this tests the constraint's implementation. It supplies no independent evidence for ice velocities or rates of wear. Check for a changed outlet or new failure elsewhere.

## Controlled replays

The [unchanged controls](controls.json) reproduce nine compressed or uncompressed state, restart and history files byte for byte. On 281115, B2 loaded hydraulic feasibility fails at one or both endpoints for 368.48 of 581.25 million m³ of fresh melt-carried solids. Unloaded fails for 368.41 million m³ when weighted by the same original sources. Within the observation disk, hydraulic failure affects sources excavating 340.50 of 360.45 million m³ of rock. A change of routing can matter even with very little load.

On 321492 at −1.125 Ma, the mouth at vertex 74170 was 10.2 cm above the productive tide. Of 85.813 million m³ arriving there, 85.802 million came from the river. The point rose to 37,523 m within the unmodified plume calculation and remained at 2,862 m after spreading. That was the highest point of the entire island. It stood at 168 m after the following advance. A summit absent from the final image still exposes a formation failure.

## Replication

Use a fresh work directory and the same build, seeds and single-thread variables as [I1](REPLAY.md). Finish the I1 reference for 281115 first. The two controls on 321492 require completed I2 checkpoints. Gravity and hydraulic histories each begin with fresh geology. They do not inherit the preceding island. The hydraulic history includes the gravity law. A separate process is required per command because the engine loads shared objects at import.

```bash
d=g14/integrated
python -B "$d/test_audit.py"
python -B -m unittest discover -s g14/pressure
python -B "$d/test_interactions.py"
python -B "$d/test_interactions.py" --native "$W"
python -Bu "$d/drain.py" "$W" 281115 pressure-review original
python -B "$d/trial.py" prepare "$W" "$W/pond" I2
for s in 281115 321492
do
    python -Bu "$d/trial.py" run "$W/pond" "$s"
done
python -Bu "$d/coastal.py" run "$W/pond" 321492 --control --start 1 --through 2
python -Bu "$d/coastal.py" run "$W/pond" 321492 --control --start 2 --through 3
python -B "$d/processes.py" "$W/controls.json" "$W/pressure-review/281115" \
    "$W/pond/coast-check/321492" "$W/pond/coast-check-2/321492"
python -B "$d/coastal.py" prepare "$W" "$W/gravity" I3
python -B "$d/coastal.py" prepare "$W" "$W/head" I4
for arm in gravity head
do
    for s in 281115 321492
    do
        python -Bu "$d/coastal.py" run "$W/$arm" "$s"
    done
done
for arm in pond gravity head
do
    python -B "$d/processes.py" "$W/$arm/processes.json" "$W/$arm/primary/281115" "$W/$arm/primary/321492"
done
```

Repeat the six stage audits, screens and independent water check in each arm as for I1. The 500 m rise count in the process summary describes extremes. It is no new acceptance criterion. Separate delivery, net change through spreading and the exact end state of the monitored vertex. A step without a spreading call is absent from that specific count. The end and follow fields refer to the largest net rise when spreading ran. Only use follow when the vertex and mesh match. For I2 the steps have no pressure subrecord. For I3 and I4 unrestricted means the mechanically requested amount after the local limit on that trajectory. The pressure subrecord supplies the actual committed amount. Loop sums use m³ and coordinates are native metres.
