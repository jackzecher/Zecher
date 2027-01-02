# The river mouth moved before the grains arrived

[Protocol](T4.md) · [Data](evidence/delivery.json.gz) · [Code](delivery.py) · [Replay](REPLAY.md)

At 31 of the load-bearing vertices across the 12 native restarts, a point that could no longer reach the sea received the full parcel as a vertical column. All 31 were at or above the productive tide. An independent component search from wet rim points identified 44.426 million m³ of stranded river sediment and 17.677 million m³ of stranded wave debris. All stranded river parcels had an opening water supply.

## A shoreline overtakes its outlet

On 321492 at step 320, vertex 21372 was at 5.558 m, below sea level at 6.740 m. Creep raised it to 7.506 m, just above the productive tide at 7.240 m. The river still delivered 9,546,063 m³. With 296,551 m³ of wave debris and only 9,929.47 m² to receive both, the column rose 991.253 m. The [original spreading scheme](TRACE.md) brought the point back to 6.366 m. The [refreshed wet map](SHORE.md) left it at 998.759 m.

| Final height at 21372 | One transfer | 16 transfers |
|---|---:|---:|
| Local gravity | 113.93 m | 171.47 m |
| Water with settling | 38.16 m | 37.42 m |
| Carry while water flows | 37.37 m | 37.37 m |

This is a diagnostic point. Agreement there does not imply agreement elsewhere.

## Controls and the missing feedback

Reconstruct the original channel, wave and deposition calls exactly at each selected state. Keep the river volume, excavated wave debris, incident exposure and level fixed. Subdivide their delivery. Recalculate connected water at mean sea level plus 0.5 m each transfer. Then run the full T2 spreading call once. The gravity case reuses the dry and underwater repose slopes (0.68 and 0.12), without roots, and only the newly stranded stock is available for that relaxation.

The water treatment takes the opening runoff once at the former marine boundary, pays for new storage, accounts for displacement, then transports grains down fresh receiver edges under the deposition branch of the channel law. A limiting control carries every grain if there is surplus water after filling, and retains them locally otherwise. All cases keep stranded wave material subject to local gravity. The marine plume keeps the old donor geometry. The local storage approximation omits lateral lake equilibration. A zero transfer on a final inherited repose scan is a numerical stopping condition, with its original tolerances.

| Transfers | Water export of solids, km³ | River solids dropped along way, million m³ | Largest bed change from prior subdivision, m | Pooled warning |
|---:|---:|---:|---:|---:|
| 1 | 10.004 | 0.797 | — | 5.56% |
| 2 | 6.668 | 39.678 | 284.39 | 15.55% |
| 4 | 5.253 | 28.586 | 161.62 | 18.98% |
| 8 | 4.774 | 24.186 | 128.16 | 19.63% |
| 16 | 4.424 | 24.635 | 123.03 | 19.78% |

Export sums river and wave solids over the 12 selected **single calls**. At 16 transfers the gravity control exports 3.475 km³, with 21.76% warnings. The carry control exports 4.449 km³, with 19.61% warnings. Among all 180 calls, the largest absolute solid error is under 0.000002 m³. Water imbalance is under 0.003 m³ per transfer. The numerical accounts close. **The spatial result fails refinement.** The waves here cut once at the beginning. Redistributing the debris later onto a changed shore leaves out how that debris protects the next cliff. The next test must allow wave attack and delivery to interact.
