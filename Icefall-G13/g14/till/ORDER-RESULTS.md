# The same bed perturbation changes its carrier

**Changing the order matters. Neither order repairs the release mechanism.** In fourteen 500-year, 30 m trials, all four native-order states reproduce the reference hashes. Before versus after the glacier update, identical mineral movements change the final ice thickness by as much as 14.615 m and the later bed by 8.497 m. Moving the operation does little to the stock concentration. The 1,255 m equivalent column remains within 7 mm of its late-order height across the pair. The 419 m column changes by less than 12 mm.

The [controlled procedure](ORDER.md) compares the final states of `first` and `immediate`. Both receive bitwise identical mineral inputs, frozen root masks and mineral outputs. Each has the same total transferred volume and rock potential change as its mate. The glacier sees the adjusted bed only in `first`. The resulting ice change is measured directly, while the final bed, surface, load and discharge include downstream feedbacks.

## Absolute differences at common dry nodes

Elevations and thicknesses are in metres. The means use node area, while P95 and P99 use node counts. Q is the absolute difference in routed discharge in m³/s. The surface here includes carrier thickness and solid inventories. This is a hypothetical elevation for stock. See [the interpretation of the stock inventory](INVENTORY.md).

| Seed | Model | Mean bed | P95 bed | P99 bed | Max bed | Max surface | Max mantle | Max Q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 321492 | Stock | 0.000951 | 0.000178 | 0.004840 | 8.497 | 14.615 | 0.0081 | 0.3370 |
| 321492 | Moving | 0.000975 | 0.000191 | 0.006766 | 7.298 | 14.615 | 7.0896 | 0.3789 |
| 281115 | Stock | 0.000456 | 0.000109 | 0.001944 | 6.791 | 6.791 | 0.0036 | 0.4694 |
| 281115 | Moving | 0.000533 | 0.000113 | 0.002291 | 8.449 | 8.279 | 2.1482 | 0.4694 |

The glacier in both models sees the identical input perturbation on each seed. Its change is identical across the two models. Mean, P95, P99 and maximum changes in ice thickness are 0.003209, 0.006371, 0.089592 and 14.615438 m on 321492, and 0.002161, 0.007773, 0.054592 and 4.133187 m on 281115. The maxima occur at nodes 130081 and 304699.

Comparing `immediate` with `late` holds the ice result fixed while changing the interval of eligibility for sediment, the vegetation state and the support mask. Maximum moving bed disagreements then increase to 69.795 m and 42.833 m. Those larger errors cannot be attributed to the glacier's response to the mineral bed.

## Native-order transfers and work

These are **gross** incoming mineral volumes where the local carrier exceeds 5 m. Transfers between the same nodes in different sweeps can count repeatedly. They differ from the earlier trace field `late[].moved_under_ice_m3`, which records one half the integrated absolute bed change over that subset. That field alone cannot establish gross movement or net import. Each cost below sums local increases of total potential across individual transfers. The unit weight is 26,500 N/m³.

| Seed | Model | Gross incoming m³ | Maximum bed gain under ice, m | Receivers with unpaid work | Unpaid work, GJ |
|---|---|---:|---:|---:|---:|
| 321492 | Stock | 3,963,933 | 27.451 | 0 | 0 |
| 321492 | Moving | 4,814,768 | 30.935 | 44 | 87.375 |
| 281115 | Stock | 2,707,636 | 11.293 | 0 | 0 |
| 281115 | Moving | 2,726,029 | 14.426 | 3 | 2.264 |

The whole mineral adjustment releases potential in every native-order case. On 321492 moving, rock alone releases 54.007 billion rock-equivalent m⁴ while raising supported layers costs 21.475 million m⁴. The local deficits identify where a hidden transfer of work or a missing resistance would be needed. Zero deficits for stock during this operator say nothing about the work in the separate landslide operator.

At node 241412 on 321492 moving, 11,113.453 m³ arrives beneath the ice. Raising that bed by 21.360 m at fixed overlying thickness steepens its surface gradient from 0.681 to 2.964. The local imbalance is 369,027 rock-equivalent m⁴, about 9.78 GJ.

## Swapping only the final two adjustments

On 321492, allowing the mantle to adjust after the mineral movement reduces cover at node 241412 from 67.635 to 37.633 m and leaves a gradient of 0.68045. Peak load among cells thicker than 5 m shifts to node 214217 and remains 15.564 times the local ice weight. The largest bed difference reaches 11.417 m and the largest discharge change reaches 0.335 m³/s. Mineral-transfer deficits increase from 3,297,163 to 3,418,510 rock-equivalent m⁴.

On 281115, the swap changes cover by up to 9.062 m and bed by 0.082 m. The corresponding peak load falls from 9.434 to 7.909 times local ice weight. Mineral work deficits persist. Both swaps preserve the ice hash because that solve already finished.

## Ledger scope

All fourteen shadow evaluations preserve both native output arrays exactly. The largest cell mineral balance error was 5.97 × 10⁻⁸ m³ or smaller within the local absolute-plus-relative bound. Across these tests the largest whole-domain difference between integrated work and independently evaluated potential change was 0.00241 rock-equivalent m⁴ or smaller. Absolute relative discrepancies remained below 1.24 × 10⁻¹³ for solids and 2.11 × 10⁻¹⁵ for water. See `phase` in [the inventory evidence](evidence/inventory.json.gz). These diagnostics cover one landscape interval. They cannot establish sustained glacier stability, new-island recurrence or admissible deposit geometry.
