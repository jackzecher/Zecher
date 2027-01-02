# What closed and what failed

[Experiment](README.md) · [Equation and audit definitions](METHOD.md) · [Controls](CONTROLS.md) · [Reproduction and interval tables](REPLAY.md)

## Two numerical builds

The original field calculation completed 101 cases. Thirteen lacked a source and **34 failed** the initial bracket for exchange direction. We froze a separate [conditioning protocol](CONDITION.md), kept every original outcome and repeated the entire matrix, including the synthetic controls. The second calculation completed all 135 eligible cases. It has its own build identifier, control floors and observations.

The [trace of the first failure](evidence/diagnostic.json) gives a sending trial inventory of $2.35\times10^{-453}$ m³ on day 54. Its double-precision edge area is zero. The trial momentum equation divided by an extended-precision mass that was positive but tiny, producing a nonfinite intermediate velocity. On a two-triangle control the same operation failed with $10^{-340}$ and $10^{-430}$ m³, and succeeded with zero and $10^{-300}$ m³. The independent formulation determines the sign from the scaled numerator before division and uses the limiting orientation when one side has no transmitting area. The [eight small-volume checks](evidence/small.json) agree on the final water in both orientations, including the exactly empty case.

In the [101 paired completions](evidence/replay.csv), the reported differences in final admitted and exported water are zero. The largest difference in either grain export is $1.78\times10^{-15}$ m³. The maximum changes in total cut or fill and in the 120 s head jump are below $4.5\times10^{-16}$ m³ and $2.3\times10^{-16}$ m, respectively. These are comparisons at the precision retained in the interval records. The largest absolute difference in **maximum speed** exceeds $10^{88}$ m/s. The dry front is still numerically ill-conditioned.

[Original 281115](evidence/reference-281115.csv) · [Original 321492](evidence/reference-321492.csv) · [Conditioned 281115](evidence/conditioned-281115.csv) · [Conditioned 321492](evidence/conditioned-321492.csv)

## Volume, horizontal impulse and work

There are 505 completed intervals in the first calculation and 675 in the second. No completed interval has a cell, patch, lateral control volume, momentum or work **identity** residual above the [registered tolerance](CLOCK.md). The replay also passes when the original floors are applied. These checks include pickup and settling separately, both combined solid inventories and the two momentum components with pressure reaction and drag. The table gives the largest absolute errors across the conditioned intervals.

| Quantity | Cell | Patch | Lateral regions |
|---|---:|---:|---:|
| Water (m³) | $1.72\times10^{-15}$ | $1.02\times10^{-15}$ | $4.89\times10^{-15}$ |
| Moving grain, either class (m³) | $8.39\times10^{-18}$ | $1.05\times10^{-17}$ | — |
| Ground grain, either class (m³) | $8.75\times10^{-17}$ | $3.76\times10^{-16}$ | — |
| Combined grain, either class (m³) | — | $3.78\times10^{-16}$ | $3.79\times10^{-16}$ |
| Horizontal impulse per water density (m⁴/s) | $7.33\times10^{-13}$ | $7.07\times10^{-13}$ | — |

The largest hydraulic energy discrepancy is $1.23\times10^{-10}$ m⁴ and the largest material potential discrepancy $4.39\times10^{-14}$ m⁴. The [independent replay checks](evidence/verification.csv) also pass with a scale based only on changes, inputs and losses. Energy units throughout are joules divided by water density and gravity. No pickup charge exceeds the specified fraction of drag work. The smallest computed single hydraulic loss is $-6.27\times10^{-33}$ m⁴ and the smallest slack after inlet impulse is $-7.57\times10^{-18}$ m⁴.

The maximum interval error in offer minus unspent change minus actual entry is $9.93\times10^{-14}$ m³. Independently accumulating every binary64 supply step gives a maximum positive discrepancy against scheduled funding of $1.09\times10^{-13}$ m³. All recorded external volumes are nonnegative and no inflow follows shutoff. The largest difference between the cumulative stored and transferred water using compact records is $2.10\times10^{-13}$ m³.

### Rounding in the compact records

The running solver rejects negative water, load or either local ground stock. All completed runs meet that check before converting the snapshots to binary64. Reconstructing the smallest remaining corner stock from the compact changes gives $-8.21\times10^{-21}$ m³. This is the difference between independently rounded nonzero terms near exhaustion. It is preserved as a reconstruction error. An independent wet-polygon integration reproduces area within $1.08\times10^{-12}$ m², water within $8.73\times10^{-14}$ m³ per cell, and level within $2.69\times10^{-14}$ m. Independent midpoint quadrature reproduces bed energy within $1.55\times10^{-14}$ m⁴.

[Both floors](evidence/floors.csv.gz) · [Independent quadrature](verify.py) · [Reported magnitudes](evidence/verification.csv)

## A small residual can accompany a large modeling error

**Local work.** The hydraulic loss identity leaves separate signed effects of sediment weight and projecting bed exchange over a triangle. All 106 mobile trials have at least one material update increasing total mechanical energy. The largest local increase is $2.07\times10^{-5}$ m⁴. The largest ratio of summed positive updates to recorded hydraulic losses over one trajectory is $2.27\times10^{-5}$. Comparing the full mechanical decrease after boundary work with the sum of hydraulic losses gives a discrepancy up to 2.52% of those losses. The integral of the signed potential terms accounts for it. This is a limitation of the dilute-pressure and bed representation.

Ten intervals show a net mechanical increase after boundary work, all from 120 to 360 s on nearly empty fixed beds. The largest is $9.71\times10^{-199}$ m⁴. They remain in the reports. All full trajectories have a positive net decrease after boundary work. On the day-268 primaries drag accounts for just 0.28% to 22.93% of measured losses, with median 2.29%. Other terms include pressure relaxation, implicit time integration and mixing. The small fraction available to drive transport makes the solution sensitive to how energy is dissipated.

**Implicit transfers.** In the conditioned calculation there were 119,003,839 individual internal and open-face solves and 26,408,618 simultaneous internal face updates. No simultaneous block requested a retry. The test for constitutive residual above $10^{-10}$ of the relevant stock triggers 19,767,231 times including 2,059 inlet cases. These counts describe the discrepancy between the requested flux law and the transfer used by both cells. They are separate from the mass identity.

The sum of the absolute recorded constitutive defects over every conditioned run is $1.77\times10^{-8}$ m³ or less. The largest single defect is $5.44\times10^{-13}$ m³ or less. Two runs have inlet flags. On day 268, the low-grade primary on 321492 has 22, and that island's highest Q outer case has 2,037. The largest affected entry is $1.91\times10^{-7}$ m³. Away from those two trajectories the largest affected donor is $2.11\times10^{-19}$ m³ or less. No residual is redistributed to correct a flux.

**Extreme speeds.** There are 7,098,768 state refreshes with positive extended-precision water but zero representable wet area. The largest such inventory is below $5.70\times10^{-319}$ m³. There are 54 trajectories with a computed maximum speed above 1,000 m/s. The largest is $3.16\times10^{91}$ m/s in the refined 281115 steepest-bank trial. Neither the momentum balance nor the second orientation method makes these speeds credible. The [event-level observer](FALL.md) distinguishes velocity, water quantity, kinetic energy and physical displacement for the same transfers. No velocity or water floor has been imposed.

The short closed tests and the full patch ledgers therefore support using the instrumentation to study failures. They provide no validation of a physical velocity, erosion rate, river course, seasonal duration or reach-scale contact.
