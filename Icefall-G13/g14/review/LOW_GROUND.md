# What is the low flat ground made of?

Registered 1 January 2027, 16:38 UTC, before any result. Seeds 281115 and 321492, histories with the three repairs.

GPT's [comparison with high islands](https://github.com/jackzecher/Zecher/blob/829e368/Icefall-G13/g14/lowrelief/relief_class/README.md) finds more gentle ground at 2 to 20 m than on any of seven real islands, and says that slopes alone cannot tell whether it is filled basin, raised seabed, river plain or a numerical side effect. This asks the history itself.

**Method:** `low_ground.py` replays the same history with tracers that ride on the ground and that nothing reads. The saved stages must come out bit for bit. The tracers: years since the spot was last under the sea, who took the rock in the last 1.2 million years, and who added or took ground in the last 200,000 years. Kinds of ground: lake; **new** (under the sea within 20,000 years); **raised** (not new, under the sea within 135,000 years, so since the start of the last high sea level 128,000 to 120,000 years ago); **fill** (never since then, at least 5 m loose); **thin** (never since then, less than 5 m loose).

## Guesses

1. Of today's ground at 2 to 20 m under 8 degrees, more than half is new or raised on both seeds.
2. At 60 to 200 m under 8 degrees, less than a tenth is.
3. At 2 to 20 m under 8 degrees the sea is the largest taker of rock on more than half of the area.
4. At 2 to 20 m under 8 degrees less than half of the area has 5 m or more of loose cover.
5. At 20 to 60 m under 8 degrees fill is more common than raised ground.
