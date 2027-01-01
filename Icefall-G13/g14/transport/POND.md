# Can a recorded pond outflow supply an exposed patch?

Additional boundary experiment after [the tributary inventory](TRIBUTARIES.md) showed that a pond discharge supplies nearly the entire apparent highest-flow start on 281115 and the low-grade crossing on 321492. The original 13 exclusions remain. No river rate, source position, observed elevation or incision is changed in any earlier record.

Use **every** measured mode-2 entering link in the crossing inventory on both days and both window sizes. Include repeated labels. Require a direct connection to an ordinary exposed receiving vertex. Use only that pond outflow in a separate experiment, with no secondary tributaries. Retain every unsupported case. Use the same two incident perimeter legs of the exposed vertex as in [the primary method](METHOD.md). Record the actual sill width and the two true leg lengths separately. These are distinct sections. The transition from a dual sill to the ordinary perimeter has no resolved velocity field.

## Reconstructing a finite supply without fixing a stage

Recover the same stage-connected, upstream pond chain as in the [S1 storage calculation](../seasons/daily.py), with the first ordinary successor beyond its single outlet. Verify the archived sill elevation $Z$, total pond plan area $A$, below-sill volume and actual width $b$ of the dual face crossing into the ordinary vertex. S1 is a one-day backward storage update. For a positive recorded outgoing mean $Q$, the above-sill layer left at the end of the update has height

$$Y=(Q/(1.6 b))^{2/3}.$$

This follows by inverting the rating used in S1. Retain the float32 recorded flow, plus the uncertainty from rounding it by half a stored increment. A zero reading would not uniquely determine a layer.

Treat the last 120 s of that day as a conditional reservoir draw. Grant the reservoir its remaining excess $AY$ plus **only** the already budgeted slice $D=120Q$ before this draw. This is an allocation of an existing daily export. It supplies no measured within-day history. It leaves the initial below-sill volume untouched. Releasing $x\le D$ from a constant area reservoir in this state can supply at most

$$W(x)=(Z+Y)x+(Dx-x^2/2)/A.$$

Use $Z+Y$ as a conservative delivery head ceiling for the entire draw and the original rate $Q$ as the uniform volume offer. No stage is applied to the patch. The existing feedback law chooses the actual head and admission, with unmet volume kept outside. Retain the remaining reservoir stock, unused potential and any work error. Use the same local datum in all comparisons. This tests an explicit finite inventory compatible with the S1 update. The original backward rating supplies no physical proof of the reservoir chronology or the emergent direction of flow.

## Observations

Use the existing mobile conditioned kernel at two subdivisions and a 0.05 s step. Repeat all day-268 60 m cases at a 0.025 s step. Measure the same five intervals, stored water, cut, fill, water and solids crossing the exterior, dilution, head gaps, work, direct admission and instantaneous reachability. Check the full balances and preserve numerical defects. Use the original clocks, kernel settings, floors and observers. Preserve a maximum of 950 additional elapsed integration seconds. No trial replaces an earlier selection or changes the native weather or pond routing.
