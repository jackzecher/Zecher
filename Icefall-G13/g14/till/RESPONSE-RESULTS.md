# Reject the local mechanical response

Could a glacier shed its mantle before the next landscape advance? The [response experiment](RESPONSE.md) does not establish this. It often reduces peak thickness rapidly. Moving volume downhill over neighbouring ice cells can do that without much actual evacuation. A reversed traversal changes the answer by tens of metres. The experiment begins from the saved endpoint with the recorded rock inventory, so no new impact or input can hide a transfer.

## One year after the saved state

The first value in each pair is the forward traversal, the second is its reversal. Each run takes 64 substeps. “Coupled” includes the full load in the driving force. “Passive” omits that feedback. The labels in the second column identify the *start states*, each obtained from the first 500-year advance.

| Seed | Start | Force | Start peak, m | End peak, m | Grounded volume, m³ | Largest difference at one node, m |
|---|---|---|---:|---:|---:|---:|
| 321492 | G13 | Coupled | 1,255.24 | 22.65 / 22.10 | 3.8 / 4.1 | 14.03 |
| 321492 | G13 | Passive | 1,255.24 | 31.03 / 30.83 | 1.4 / 1.4 | 4.65 |
| 321492 | Moving | Coupled | 79.50 | 79.16 / 70.82 | 88,806 / 97,325 | 58.97 |
| 321492 | Moving | Passive | 79.50 | 64.61 / 64.54 | 91,146 / 93,612 | 4.37 |
| 281115 | G13 | Coupled | 419.01 | 26.71 / 26.62 | 0.3 / 0.3 | 24.36 |
| 281115 | G13 | Passive | 419.01 | 16.77 / 17.05 | 0.2 / 0.2 | 0.84 |
| 281115 | Moving | Coupled | 37.95 | 62.78 / 81.44 | 812 / 864 | 21.80 |
| 281115 | Moving | Passive | 37.95 | 26.48 / 26.48 | 704 / 707 | 1.10 |

For example, 321492 G13 moves nearly all the visible pile away from its initial column. Only about four cubic metres become new grounded deposit across the whole island under the coupled response. The peak relief change would greatly overstate removal. Conversely the coupled case on 281115 moving concentrates an initially shallower mantle and raises its maximum.

The nominal peak surface-to-ice loading ratios for the forward coupled runs remain 4.79, 13.36, 3.90 and 6.68 in the order above, counting only supporting ice above 5 m thick. Thin ice is excluded from that statistic. In the two moving cases approximately 562,062 and 23,423 m³ of surface material remain on thin ice. At zero ice, all four inventories have support checks and no material can remain in the surface field.

## Order and integration

The values are maximum absolute local differences in the surface mantle thickness. A zero-duration adjustment tests gravity alone. For the one-year evolution, the first three columns after zero are forward versus reversed, while the final two compare successive forward refinements. All values are metres.

| Seed and start | Zero | 4 | 16 | 64 | 4 → 16 | 16 → 64 |
|---|---:|---:|---:|---:|---:|---:|
| 321492 G13 coupled | 5.95 | 6.85 | 3.91 | 14.03 | 16.28 | 15.00 |
| 321492 moving coupled | 3.85 | 28.35 | 42.55 | 58.97 | 40.36 | 58.95 |
| 281115 G13 coupled | 8.25 | 9.08 | 23.09 | 24.36 | 15.58 | 14.44 |
| 281115 moving coupled | 0.00 | 8.81 | 25.19 | 21.80 | 21.04 | 13.83 |
| 321492 G13 passive | 5.95 | 5.47 | 4.79 | 4.65 | 7.90 | 3.64 |
| 321492 moving passive | 3.85 | 18.59 | 10.35 | 4.37 | 13.08 | 15.17 |
| 281115 G13 passive | 8.25 | 8.01 | 3.28 | 0.84 | 9.07 | 7.76 |
| 281115 moving passive | 0.00 | 8.43 | 5.48 | 1.10 | 9.46 | 9.09 |

Local displacement of the carrier itself is substantial. At 64 substeps the two coupled moving cases differ in ice thickness by up to 81.77 and 56.85 m between traversals. Their integrated absolute mantle differences amount to 1,305,943 and 146,291 m³. The experiments do not converge within the attempted subdivision. The 281115 G13 coupled peaks differ by under 0.1 m while the worst same-node discrepancy is over 24 m. Comparing only the two peaks would miss this failure.

## What the conservation results certify

Across 64 cases the largest single local budget residual is below \(4.20\times10^{-9}\) m³. The largest domain ice discrepancy is below \(1.13\times10^{-6}\) m³ and the largest rock discrepancy below \(4.57\times10^{-9}\) m³. The gravitational and thermal energy residual is below \(3.05\times10^{-5}\) m⁴ in ice-weight units. All coupled trials have zero uncompensated mechanical gains. Passive transfers incur positive work deficits, reaching \(6.35\times10^8\) m⁴ on the 321492 moving forward run at 64 steps. Accounting for a deficit in the ledger does not provide a physical source for it. Both pressure and local accounting matter.

## Failure at the contact with rock

The manufactured control gives a second reason to reject this response. On the same slope under the same 12 m mantle, reducing clean supporting ice from 3 mm to 3 nm leaves the trial sliding law's speed near 2.45 m/year. At exactly zero ice the law deposits the mantle and motion ceases. A nonzero limiting motion is built into the choice to let the plug carry the whole mantle while its driving stress still includes that mantle. Resolving floating point overflow in this limit did not resolve contact physics.

Further work would require a mixed support law with explicit grounded load, an objective stress solution with longitudinal coupling, and temporally converged movement of the margin. The extreme driving and redistribution here provide no basis for a transport timescale or a claim that the incoming inventory can actually be carried.
