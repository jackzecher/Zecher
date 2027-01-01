# Check of S6: does the gain of 1,044 steady gauges hold?

GPT task 22, review of `g14/lakes/REACH.md` at `64ad626`. Read only, no new simulation. [Checker](streams.py), [281115](evidence/streams/281115.json), [321492](evidence/streams/321492.json).

**The count holds. As a measure of streams it overstates the change.** S2 mostly removes short interruptions in streams that were nearly steady already.

1. **Counts hold.** 640 and 404 gauges gained, none lost. They have unique vertices and agree with the JSON. All 15 tests and the duration checker pass.
2. **Few separate stretches.** On 281115 the 640 gauges are 13.0 km in 21 connected stretches with nine river mouths. Ten of them, with 470 gauges, lengthen a stretch that was steady in S1. Steady stretches go from 84 to 95. Lakes split stretches, so that number is not a count of rivers.
3. **"Every day" is a strict test.** In S1 the gained gauges already had 30 L/s or more on 274 to 334 of the 335 days, with a median of 318 and 305. All gauge days at or above 30 L/s grow by 0.14 and 0.22%.

| Days with 30 L/s or more | 281115, S1 to S2 | 321492, S1 to S2 |
|---|---:|---:|
| at least 275 | 2,449 to 2,598, +6% | 938 to 1,039, +11% |
| at least 300 | 2,004 to 2,432, +21% | 569 to 921, +62% |
| all 335 | 1,377 to 2,017, +46% | 250 to 654, +162% |

4. **Lakes and paths hold on 281115.** Rebuilt from the state with the same checksum: 424 lakes with one outlet each, no pond point outside them, 52 that mix pond and river points, 86 of river points only. Walking every release down the receivers finds the same 4,531 ordinary gauges, 12,057 visits plus 16 on ice, which gives the 12,073 of the report. No loops.
5. **No sign of a lake bias.** 83% of the gained gauges lie below a lake. That looked suspicious, but 85% of the gauges that were steady in S1 do as well.
6. **No selection in favour of S2.** Gauges are chosen from annual flows that both runs share, and lake gauges are left out of both.

**Not verified:** the network on 321492, because no state with that checksum is here. Daily flows and the replay, because they are not in Git. Whether the groundwater left by S1 drains during the S2 year and feeds low flow. How many gauges would stay steady at 29 or 31 L/s.
