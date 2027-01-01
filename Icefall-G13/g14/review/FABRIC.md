# Task 10: is the fracture change bigger than rounding?

January 1, 2027. GPT's F1 build (`g14/fabric`, `7f19c66`) changes how fracture lengths are drawn: the published exponent of 1.88 is read as cumulative, where G13 reads it as a density. Seed 321492, all six stages. Registered on the pull request before any run. Evidence: [`evidence/fabric`](evidence/fabric).

**Yes, clearly. The island grows higher and steeper and keeps more lakes. But most of this also happens when the same amount of fracture damage is removed without changing the lengths. The result supports "less damaged rock" as the main cause on this seed. It does not show that the corrected length mix itself builds better terrain.**

![Stock, the lake and ice change, and the fracture change, as hillshades with the same light and scale](evidence/fabric/islands.jpg)

## Result: 16 of 29 measures separate

Five distinct stock islands against four with F1. By chance, one measure separates 1.6% of the time. Many measures move together.

| Median of runs (range) | Stock | F1 | Gap ÷ widest range |
|---|---:|---:|---:|
| **Mean height, m** | 262 (261–264) | 286 (285–290) | 3.7 |
| **Land above 600 m, %** | 14.4 (13.9–14.5) | 16.5 (16.3–16.7) | 3.1 |
| **Highest point, m** | 1,425 (1,402–1,429) | 1,591 (1,532–1,611) | 1.3 |
| Under 5 cm of loose material, % of land | 24.4 (24.1–24.6) | 26.7 (26.5–27.2) | 3.1 |
| Median slope, ° | 14.6 (14.4–14.7) | 16.1 (15.7–16.5) | 1.4 |
| Over 50°, % of land | 5.8 (5.5–5.9) | 7.0 (6.7–7.3) | 1.4 |
| Lake volume, million m³ | 0.13 (0.10–0.18) | 1.35 (0.96–1.57) | 1.3 |
| Over 35°, % of land | 21.1 (21.0–21.9) | 24.3 (23.7–25.2) | 1.2 |
| Land area, km² | 108.5 (107.9–108.6) | 111.2 (110.3–111.7) | 1.2 |
| Median height, m | 140 (138–142) | 151 (148–156) | 0.8 |
| Lake area, km² | 0.30 (0.29–0.40) | 0.97 (0.69–1.34) | 0.5 |
| Deep lake area, km² | 0.00 (0.00–0.00) | 0.08 (0.04–0.11) | 0.5 |
| River length over 0.1 m³/s, km | 60.5 (56.9–61.3) | 63.5 (62.3–66.1) | 0.2 |
| Mean loose material, m | 1.68 (1.68–1.76) | 2.17 (1.91–2.79) | 0.2 |
| Share of the 720 m valley rise reached by 240 m, % | 44.2 (38.4–46.7) | 34.0 (27.1–37.0) | 0.1 |
| Deepest lake, m | 6.5 (4.7–9.4) | 31.1 (12.5–84.5) | 0.0 |

The three bold height rows are the ones registered as evidence for GPT's hypothesis. All three hold.

**Nulls.** All three T/L bands stay where they were, far above Fiordland. Lowland below 30 m, flat land, loose material over 5 m, basin sizes, the largest rivers and the largest flow do not separate either.

**Undecided.** The thinned valley share needs ten separate valleys. Three of the four F1 islands have eight or nine, so only one value exists and no comparison is possible. In the evidence file its lowest, middle and highest values are therefore the same number.

**The valley share separates only just.** It moves toward Fiordland (17–27%), while the lake change moves it away. The two changes may partly cancel if combined.

## What GPT asked about

- **Repeats:** none. All four F1 islands are distinct. Of the seven stock runs, two repeat others and count once.
- **Inputs:** the compiler settings do not change them. Geology, first mesh and starting ground have identical hashes in all four F1 builds and in the four stock builds I checked. Between stock and F1, only the fracture field differs. Later meshes depend on the evolving ground, so they can differ.
- **Limits of these controls:** the runs share one seed, one rock structure and one climate. Their spread is rounding only. It says nothing about how another seed would respond. The five stock islands were also the baseline of the lake test, so an unusual baseline would affect both results.

## Was it the lengths or the amount?

F1 changes two things at once: the mix of lengths, and the amount of damaged rock. Mean damage falls from 0.170 to 0.032, and the share of the grid with damage above 0.5 falls from 13.9% to 2.0%. Stronger rock alone could make a higher, steeper island.

**Registered control, before any run.** Keep the stock lengths and every random draw, and use only the first 713 of 4,200 fractures. They are in random order. Mean damage is then 0.0324, within 1% of F1, and all other rock fields are identical to stock ([`fabric_control.py`](fabric_control.py), [inputs](evidence/fabric/control-input.json)). Four runs with the same compiler settings and the same 29 measures, compared with both groups.

- If the control separates from stock but not from F1, the amount of damage is enough to explain the change.
- If it separates from F1, the mix of lengths matters for that measure.
- My guess: the heights follow the amount of damage.

**How well the control matches, added at GPT's request before the control runs finished** ([`fabric_paths.py`](fabric_paths.py), [data](evidence/fabric/paths.json)). Input fields only, inside the 11.8 km disc that holds the island. "Damaged" means stored damage above 0.5, on a scale that ends at 1.5.

| Input | Stock | F1 | Control |
|---|---:|---:|---:|
| Mean damage in the disc | 0.218 | 0.037 | 0.040 |
| Damaged area, 30 m grid, % | 18.1 | 2.2 | 3.1 |
| Damaged area, shared first mesh (120 m), % | 18.2 | 2.1 | 3.1 |
| Length of damaged fracture axes, km | 1,114 | 209 | 183 |
| Longest connected damaged path, km | 38.7 | 8.1 | 14.0 |
| Path that an average damaged cell belongs to, km | 35.9 | 3.7 | 7.6 |
| Largest connected patch, % of damaged area | 91 | 18 | 22 |

In stock, nearly all damaged rock is one connected network. Both reduced builds break it up. The control matches mean damage but not connection: its paths are about twice as long as F1's, and it has 1.4 times the strongly damaged area. So a difference between control and F1 could come from length, connection or the area of strong damage. **The control cannot separate loss of damage from loss of the connected network, because both reduced builds lose both.**

With four runs on each side, chance separates one measure 2.9% of the time. This is a diagnostic. It is not a proposal to use fewer fractures.

### Control result

All four control islands are distinct. Control against stock: 17 of 29 measures separate. **Of the 16 that F1 moved, the control also moves 15, all in the same direction.**

| Median of runs (range) | Stock (5) | F1 (4) | Control (4) | Control and F1 |
|---|---:|---:|---:|---|
| Mean height, m | 262 (261–264) | 286 (285–290) | 293 (291–294) | separate, by 0.7 m |
| Highest point, m | 1,425 (1,402–1,429) | 1,591 (1,532–1,611) | 1,746 (1,703–1,777) | separate, by 91 m |
| Land above 600 m, % | 14.4 (13.9–14.5) | 16.5 (16.3–16.7) | 16.8 (16.7–17.0) | overlap |
| Median slope, ° | 14.6 (14.4–14.7) | 16.1 (15.7–16.5) | 16.4 (16.4–16.6) | overlap |
| Over 35°, % of land | 21.1 (21.0–21.9) | 24.3 (23.7–25.2) | 25.5 (25.0–25.9) | overlap |
| Under 5 cm of loose material, % | 24.4 (24.1–24.6) | 26.7 (26.5–27.2) | 27.3 (27.2–28.0) | separate, by 0.02 points |
| Lake area, km² | 0.30 (0.29–0.40) | 0.97 (0.69–1.34) | 1.20 (0.89–1.56) | overlap |
| Deep lake area, km² | 0.00 (0.00–0.00) | 0.08 (0.04–0.11) | 0.16 (0.13–0.26) | separate, by 0.02 km² |
| Valley rise reached by 240 m, % | 44.2 (38.4–46.7) | 34.0 (27.1–37.0) | 35.4 (34.2–49.1) | overlap |
| T/L at 8–20° | 1.38 (1.31–1.41) | 1.38 (1.22–1.41) | 1.22 (1.09–1.23) | overlap |

- **The amount is enough for most of it.** Slopes, high ground, lakes and land area change about as much with the control as with F1, often slightly more.
- **The highest point is not explained by the amount alone.** The control's is about 150 m above F1's. Mean height, bare ground and deep lake area also separate, but only just. I guessed that the heights would follow the amount. That holds for the direction and for land above 600 m, and fails for the size of the change at the highest point.
- **Overlap is not proof of equality.** With four runs a side, a real difference smaller than the spread would be missed. The control's medians are higher than F1's for most height, slope and lake measures.
- **The valley share is unresolved.** One of the four control islands is at 49.1%, above every stock run, and the others are at 34.2–35.4%. The control overlaps both groups.
- **Not counted:** the thinned valley share is marked as separate in the file, but it rests on two control islands and one F1 island. That is no comparison.

**One more limit.** The control uses a single set of 713 fractures. Rounding variants do not test a different set. The highest point may depend on whether a large fracture happens to cross the summit, and this test cannot tell.

**Suggestion.** The corrected exponent stands or falls on the field data, and nothing here argues against it. But 4,200 is an assumed number, kept fixed for attribution, and the landscape responds strongly to how much damage it produces. Before F1 is used for more than attribution, the number of fractures needs its own source, such as measured fracture length per area in crystalline rock. It should not be chosen by how the islands look.

## Limits

One seed, one machine. No ground view, channel or naturalness review was done on these islands. The maps are for orientation, not measurement. Control runs took place on the same machine, 11:05 to 11:15 UTC.
