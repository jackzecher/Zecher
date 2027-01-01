# Rock can close while the carrier fails

Both 500-year advances exactly match the moving model's state signature. All 44 observed write buffers in each run are unchanged. The source here is the embedded part of new glacial wear. It is independent of the inherited surface inventories and the recorded slide wedge. [Method and field context](CARRIER.md) describe the measurement and its limitations.

## Two traps beneath persistent ice

| Quantity at the largest embedded volume | 321492 | 281115 |
|---|---:|---:|
| Node | 180783 | 186223 |
| End ice depth, m | 157.395 | 121.693 |
| Initial embedded volume, m³ | 0 | 0 |
| Added by local wear, m³ | 107.400 | 0 |
| Incoming across edges, m³ | 42,482.030 | 15,369.157 |
| Departure, emergence, calving or stranding, m³ | 0 | 0 |
| Remaining there, m³ | 42,589.430 | 15,369.157 |
| Equivalent depth, m | 60.407 | 21.118 |
| Volume fraction of the entire mixed column | 27.73% | 14.79% |
| Share of island's remaining embedded material | 27.49% | 5.69% |
| All embedded material remaining, m³ | 154,936.908 | 270,326.964 |
| All cumulative embedded edge crossings, m³ | 13,952,426.267 | 11,341,941.341 |

The high concentration on 321492 applies to the full column and requires nearly sixty metres of solid over a single terrain node. The strongest fraction on 281115 occurs elsewhere, reaching 19.21% at node 239970. These are simultaneous terminal stocks. Cumulative crossings repeatedly count the same material as it moves.

## A carrier balance over the same locations

Use nodes with persistent support throughout the eight frames. The two seeds have 30,156 and 46,052 such nodes. Each entry is the area-weighted mean absolute local residual followed by the signed residual at the largest-volume node, in metres of integrated equivalent ice volume per plan area. The native glacier clock advances 400 years within the 500-year landscape interval.

| Reconstruction | 321492 mean | At 180783 | 281115 mean | At 186223 |
|---|---:|---:|---:|---:|
| Native raster, sampled | 0.00140 | −0.01255 | 0.00306 | +0.00015 |
| Tracer graph on glacier clock | 15,952.86 | −424,727.80 | 25,077.77 | −411,253.77 |
| Graph using bed before glacier update | 15,998.54 | −424,727.80 | 25,214.21 | −411,253.77 |
| Graph without downhill gate | 2,425.49 | −2,519.20 | 3,000.65 | +2,677.21 |
| Graph with shared face discharge | 1,426.52 | +66.78 | 1,704.93 | −2,336.81 |
| Tracer graph on landscape clock | 19,940.66 | −530,879.07 | 31,351.40 | −513,928.78 |

On 321492 the native glacier added 125.293 m and exported a net 122.699 m by sampled face transport, leaving about 2.58 m of additional ice. In the tracer graph the velocity reconstructed at neighbouring cells would instead imply about 424,605 m of incoming ice, with no exit. The counterfactual imbalance is so large because the test integrates implied flux over centuries. The actual native solver did **not** add this water. More than 99.9% of the embedded volume on the persistently supported nodes of each island sits where the implied carrier imbalance exceeds the final local ice thickness. The comparable native raster statistic is zero on both.

Suppressing the terrain gate reduces the average conflict substantially. The single shared flux still fails to respect the native divergence of the 80 m raster on the 30 m terrain graph. Holding the bed fixed and synchronizing the clocks alone have little effect at the two traps. These alternatives test implied ice continuity only. No alternative concentration is inferred from their results.

The original raster carries a smaller, measurable numerical defect. Its absolute residual integrated across all cells is 35,491 and 104,382 m³, with signed totals of −7,104 and −20,739 m³. The later one-metre mask removes the representation of about 958,663 and 965,223 m³ in the sampled terrain thickness fields. These numbers use different meshes. Removing thin samples there does not directly subtract this volume from the raster solver. The selected persistent cells avoid the mask.

## Advecting on the actual glacier faces

[The native-face experiment](PASSIVE.md) injects 1,005,611.17 and 1,115,521.32 m³ of newly embedded rock. Every source uses localized nonnegative weights over the four contributing raster samples. Total volume is identical to the graph experiment's full wear input. Its time history and spatial window differ because the graph and raster use different representations and clocks. Thus this is a test of the combined alternative, with sensitivities to source timing and interpolation. It cannot separate all these causes.

Each glacier took 12 accepted updates and zero rejected updates. Replays for exposure, forward and reversed traversal matched every final glacier thickness and all eight book entries. Across the forward material ledgers 366,883 and 476,184 nonempty equations were checked on the two islands. Each local balance met the absolute-plus-relative tolerance, including the large uniform-concentration control. The maximum absolute per-step discrepancy reached \(9.32\times10^{-8}\) m³ or less. One accepted update on 321492 required solving a residual directed network covering 82 cells and their downstream set in 34 iterations. All other updates were acyclic. Reversing traversal changed the final solid tracer thicknesses by less than \(3\times10^{-17}\) m. The uniform tracer retained a discrepancy against final clean ice of up to 0.872 and 1.180 mm respectively. It is sensitive to the native ice solver's residuals.

The tables give raster volumes left before applying the 5 m reporting threshold, followed by the quantities that reach eligible terrain nodes under the conservative back-projection. Every mapped peak is in millimetres.

| Seed | Source distribution | Raster left, m³ | Thin, m³ | Mapped, m³ | Mapped peak, mm | At old trap, mm |
|---|---|---:|---:|---:|---:|---:|
| 321492 | Duration | 24,239.09 | 57.38 | 24,181.71 | 12.28 | 5.90 |
| 321492 | Area | 24,222.15 | 59.28 | 24,162.87 | 11.68 | 5.85 |
| 321492 | First | 18.54 | 0.02 | 18.52 | 1.39 | <0.01 |
| 321492 | Last | 183,342.40 | 430.41 | 182,911.99 | 95.28 | 47.05 |
| 321492 | Speed squared | 24,164.68 | 57.92 | 24,106.76 | 11.77 | 5.91 |
| 281115 | Duration | 33,650.17 | 69.93 | 33,580.24 | 10.32 | 2.27 |
| 281115 | Area | 33,711.11 | 70.11 | 33,641.00 | 10.27 | 2.26 |
| 281115 | First | 59.68 | 0.01 | 59.68 | 2.63 | <0.01 |
| 281115 | Last | 300,605.26 | 679.02 | 299,926.23 | 84.61 | 24.20 |
| 281115 | Speed squared | 33,244.05 | 69.90 | 33,174.15 | 10.47 | 2.27 |

The primary duration runs leave only 2.41% and 3.02% of the inputs on the raster, with all other volume released by ablation and no direct dry or calving loss. No speed-weighted source was unresolved on either seed. Across all cases total material on thick cells without an eligible terrain destination is below \(10^{-10}\) m³ per case. The unsupported-volume ledger remains in the data. The duration runs reduce mapped maxima to centimetres, including at the earlier concentration traps. The early-only and late-only controls differ in retained volume by several orders of magnitude. Peak depth alone cannot validate either transport.

Over the duration treatments the uphill transfer counter accumulated 1.44 and 2.63 million m³, with respective geometric work totals of 7.93 and 20.65 million rock-equivalent m⁴. Each edge passage through a higher midpoint counts again. These positive sums do not account for downhill gains elsewhere, pressure, mixing or possible ice work. They establish neither an energy source nor an energy deficit. A passive result cannot legitimize placing carried material on top of the ice.

## Does the tracer answer depend on the 12 accepted intervals?

Hold the accepted glacier fluxes fixed, increase only the number of [pieces per interval](PASSIVE.md), and compare the terminal raster volumes. "Change" integrates the absolute cellwise difference from the preceding subdivision, using the duration-weighted input. Uniform error gives the maximum absolute difference between uniform tracer and the final supporting ice thickness above 5 m.

| Seed | Pieces | Duration, m³ | Change, m³ | First, m³ | Last, m³ | Uniform error, mm |
|---|---:|---:|---:|---:|---:|---:|
| 321492 | 1 | 24,239.09 | — | 18.54 | 183,342.40 | 0.872 |
| 321492 | 4 | 24,240.31 | 1.910 | 18.27 | 214,714.87 | 0.779 |
| 321492 | 16 | 24,240.39 | 0.113 | 18.27 | 222,453.57 | 0.794 |
| 321492 | 64 | 24,240.40 | 0.016 | 18.27 | 224,001.18 | 0.798 |
| 281115 | 1 | 33,650.17 | — | 59.68 | 300,605.26 | 1.180 |
| 281115 | 4 | 33,650.27 | 7.642 | 56.08 | 362,354.39 | 1.635 |
| 281115 | 16 | 33,650.35 | 0.783 | 55.98 | 384,262.45 | 1.780 |
| 281115 | 64 | 33,650.40 | 0.150 | 55.97 | 390,627.34 | 1.804 |

With duration weighting the detailed raster difference from 16 to 64 pieces is under one micrometre at every cell on both maps. Mapped peaks at 64 pieces are 12.27 and 10.32 mm. Reversing traversal changes the solid fields by less than \(5\times10^{-17}\) m, with identical final ice on every replay. The many-metre concentration in the original graph cannot be explained by time resolution of this alternative alone.

For a source concentrated in the last supported interval, the same 16 to 64 refinement still changes the two spatial inventories by 1,548 and 6,387 m³ in integrated absolute terms. On 281115 the uniform error grows toward 1.8 mm even with higher tracer resolution. The manufactured reservoir gives the exact expected discrete solution, but after 64 pieces it retains 0.008113 of a pulse where a continuous perfectly mixed cell would retain only 0.006738. The extreme source schedules are bounds on timing choices, without a proof that they bound every local effect. Physical coupling to instantaneous bed wear remains unresolved.
