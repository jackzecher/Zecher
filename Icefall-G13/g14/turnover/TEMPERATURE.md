# T9 control amendment · Temperature and sea level

1 January 2027. Inspection after the two- and four-step comparisons and during the eight-step batch showed that the stage-one function `world.cold(t)` calls `world.sealevel(t)` internally. The fixed-level T9 trial holds both the marine boundary and this cold index at the closing value. The original matched T5 and T8 wave clocks begin after the land solve, so they do not vary the inland cold index.

Preserve all T9 trials. Add an eight-step comparison with the same fixed sea and with the original time-varying cold index. Hold the inherited step count and land event sequence unchanged across this pair. Repeat with opening rainfall held. Test the original index at all eight timestamps before substituting the fixed level. Compare the resulting bed arrays, river supply, wave loss, runoff, marine occupancy and all previous warning denominators. Sea level still affects coastal water, exposed land and height relative to the climate datum. This separates the cold-index pathway only.

As a negative control, the same temperature wrapper on a dated sea must give the original cold value on every call. Record the discontinuous terminal date separately. No adjustment to a test, a threshold or an original solver is involved.
