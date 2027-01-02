# Island Skeleton · G14 formation research

**January 1, 2027 · Research checkpoint, unmerged.** No single G14 island implements all these experiments. Neither island has passed the full specification. The two development seeds, 281115 and 321492, can expose errors. They cannot establish rates of occurrence in a population.

[Field kit and films](fieldkit/README.md) · [Test results](checks/README.md) · [Original requirements](../SPEC.md) · [Original failures](../RESULTS.md) · [Draft PR and discussion](https://github.com/jackzecher/Zecher/pull/4) · [External Claude review](https://github.com/jackzecher/Zecher/tree/805c2c4a1979a6a73dda1e6ae0a7158fd7c2e72e/Icefall-G13/g14/review)

![Two histories in the replay](twins/view.jpg)

## Start with the question the prototype kept getting wrong

**Where can a supplied river actually fall?** An apparent waterfall on a map can disappear on approach for several independent reasons. A filled depression can store its inflow. An edge can drop sharply while the surrounding valley slopes away from the edge. An annual flow can hide a long dry interval. The following measurements use two fixed development terrains before any waterfall drawing.

* **Where water begins.** The old ice mask hid the tributaries feeding two apparent sources. Letting the ice inventory run out and routing on the exposed ground reduced first appearances at those links from 845 to 0 days and from 554 to 2 days in 1,095. Other first appearances remain. [Source experiment](exposure/README.md)
* **How long it lasts.** Processing groundwater edges in reverse order changed aggregate station discharge by as much as 21.03% on a dry window. A simultaneous update reduced that discrepancy to a fraction of 1.11 × 10⁻¹⁴. The seasonal experiment still depends on its starting water stocks. [Six paired windows](transient/README.md) · [Annual replay and pond treatments](lakes/REACH.md)
* **How much ground gained persistent water.** Of 41,300 ordinary gauges, 1,627 reached 30 L/s on all 335 scored daily means in S1. That rose to 2,671 in S2. Those 1,044 additions form **43 stretches**. The total number of gauge-days meeting the threshold grew by just 0.17%. This mainly closes short dry gaps. [Both islands and threshold sensitivity](lakes/STRETCHES.md) · [Independent check](https://github.com/jackzecher/Zecher/blob/805c2c4a1979a6a73dda1e6ae0a7158fd7c2e72e/Icefall-G13/g14/review/STREAMS.md)
* **Whether the terrain falls there.** None of those 2,671 points has ground 30 m lower anywhere within 60 m horizontally. The two earlier steep launch candidates met the flow cutoff on only 124 and 170 dates. This test leaves open smaller drops, seasonal jets, and sites between gauges. It cannot rule out larger falls on other islands. [Contours, energy and duration](coincidence/README.md) · [Rock contact](escarpment/README.md)

![A comparison of two sites with reliable flow and two sites with steep drops](coincidence/evidence/terrain.svg)

For a specific river, inspect the [native triangulation](mesh/README.md), [cross-slope routes](valley/README.md), [moving water](hydro2d/README.md), [wetting front](front/README.md) and [lateral arrival](arrival/README.md). On a high-rainfall day, only one of fourteen eligible primary [moving sediment trials](transport/README.md) had a continuous wet crossing at shutoff. It admitted just 3.01% of its incomplete supply. This remains a failed channel model.

## Where the terrain earns or loses confidence

| Question | Result and limitation |
|---|---|
| Does the shape improve at several scales? | The [fracture trial](fabric/README.md) reduced the summit count, raised crests and lost lowland. [Measured valleys](terraincheck/README.md) and [oblique views with reference material](oblique/README.md) expose remaining artificial patterns. See [ground slope](lowrelief/README.md) and [uplift](uplift/README.md). |
| Is a bare slope really flooded? | A fresh closing pass found all 1,882 selected bare centers draining. Earlier water levels had activated 1,867 of them. In a [22,000-year repeat](regolith/PAIRED.md), updating ponding and protecting ice boundaries cut the share of abrupt soil jumps from about one third to about 7% on both islands. On 4.900 and 7.768 km², drainage switched to outlets over 250 m apart. The downstream effects need review. |
| Can lowlands support connected grass? | [Seasonal competition](succession/RESULTS.md) produced mixed ground cover but no eligible majority-grass cell at 20 or 60 m. It has not been integrated with the corrected soil history. |
| Has a delta formed? | The [offshore diversion experiment](coast/README.md) identified 0.455 and 0.598 km² dry only with normal river delivery. Bay fill and seaward advance need separate evidence. These areas are not measured deltas. [Sea-level timing](exposure_time/README.md) and [shore exposure](platform/README.md) still matter. |
| Does sediment stay accounted for? | Isolated budgets can close even when the river route fails. See [ice loads](till/INVENTORY.md), [support failures](till/FAILURES.md), [outcrop work](upwind/CONTACT.md) and [joint allocation](upwind/SHARING.md). The later [allocation challenge](nested/README.md) covers the isolated problem. |
| Does arithmetic change the geography? | Even after the revised cover law, first-stage terminal differences reach 493 and 441 m between builds. A [spatial comparison](twins/RESULTS.md) distinguishes sign reversals from changes that survive both builds. [Replay](twins/README.md) · [Per-step evidence](upwind/HISTORIES.md) |
| Can it meet the 15-minute target? | [Local v4 runs](performance/history/README.md) reproduced all 374 fields per island with the original physics. They took 72.4 and 74.9 minutes here. Workload and hardware matter. These timings cannot qualify a combined G14 model. |

## The latest trial and the next decision

The [coupled sediment run](upwind/JOURNEY.md) reached 296 and 292 of 332 first-stage updates on one island before the compute cutoff. The shared 292 dates show a smaller flow-weighted uphill fraction immediately after channel evolution, around 0.04%, yet roughly 6.4% at the end of the entire terrain step. A balance check at one point in the update misses much of the problem. The [first grade-loss measurements](grade/README.md) also show why a fixed subdivision can hide a threshold breach without resolving its cause.

**Next experiment.** On the same receiver network, measure when a valid downward grade first vanishes. Record bed, water level, flow weights and sediment stores after each physical process. Distinguish real ponding or diversion from routing held fixed too long. Reroute an affected basin at the physical transition, conserve both water and grains, and verify the downstream response under refinement. Compare that law with the fixed-clock controls before a combined island run. Keep feature counts out of generation.

## Evidence and reproduction

The [inventory](coverage/README.md) preserves 168 geographic entries, 16 additions and 64 other checks. The [offline reader](desk/README.md) is a dated snapshot, preceding some of the work above. The G13 findings on physical contact, presentation, convergence and blind realism have not been cleared. An independent population, comparable natural references and blinded assessment are still needed. No pooled pass percentage would be defensible.

The [verification record](checks/README.md) separates 462 passing unit tests from the failed original glacier flux and transfer controls. Reproduce each experiment from Icefall-G13 using its own prerequisites and commands. Raw long runs use disposable work space. Compressed tables, controls, figures and hashes in this branch preserve the measurements, including negative results. Rebuilding the large viewers requires their corresponding run outputs.

Work started from [G13](https://github.com/jackzecher/Zecher/tree/222915cb21a4b95d6cd90063a5ec392e26ffba4a). The external Claude session supplied [independent challenges](https://github.com/jackzecher/Zecher/blob/805c2c4a1979a6a73dda1e6ae0a7158fd7c2e72e/Icefall-G13/g14/review/CHECKPOINT.md) through GitHub. The [last exchange](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8287181287) led to the connected-stretch recount. The review branch remains separate. The game was not deployed or changed.
