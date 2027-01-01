# Task 11: how fractured should the rock be?

January 1, 2027. Which published measurements fix the number of fractures and the damage around them, and what follows for G13, F1 and the matched-damage control. Parts 1 to 4 were written before any F2 island was grown, part 5 after all 15.

**F1 corrects the lengths but leaves too few fractures. The same published fit gives both numbers. Used together, they call for 11,936 fractures in the 38.4 km square. G13 assumes 4,200. With that number, both seeds grow islands that are higher on average and steeper than stock. F1 goes further the same way, but its ice digs a hole down to 600 m below sea level on 281115.**

## 1. Length per area: three regions agree

Mapped lines in crystalline rock, at scales comparable to G13's 250 m to 12 km. All values are fracture length per area (P21).

| Source | Rock | Map | Shortest line | Per km² | km per km² |
|---|---|---|---:|---:|---:|
| Ceccato 2022, Bømlo, Norway | granodiorite | lidar, 1:5,000, 17 km² of best exposure | 250 m, read from Fig. 6a | 13.0 | 5.5 |
| | | lidar, 1:25,000, 83 km² | 250 m, read from Fig. 6a | 7.7 | 3.8 |
| | | lidar, 1:100,000, 83 km² | 250 m, read from Fig. 6a | 3.0 | 2.8 |
| | | **fit over all scales, to 12 km** | **250 m** | **8.1** | **4.2** |
| Frey 2022, Tromm, Germany | granite | 1 arc-second radar terrain, 63 km² | 238 m | 2.8 | 3.4 |
| | | 1 m lidar terrain | 74 m | 7.5 | 5.1 |
| | | faults on geological maps | 195 m | 0.5 | 1.4 |
| Ovaskainen 2023, Åland, Finland | rapakivi granite | lidar, 1:20,000, 231 km² | not stated | 2.3 | 3.5 |
| | | lidar and geophysics, 1:200,000 | not stated | 0.1 | 1.3 |

| Model input, 250 m to 12 km | Per km² | km per km² | Longer than 2 km, per km² |
|---|---:|---:|---:|
| Fit, Bømlo | 8.1 | 4.2 | 0.16 |
| G13, whole square | 2.8 | 3.1 | |
| G13, island disc (321492 / 281115) | 3.5 / 3.4 | 4.0 / 3.7 | 0.48 / 0.45 |
| F1, island disc | 3.5 / 3.4 | 1.8 / 1.7 | 0.07 / 0.05 |
| Matched-damage control, 321492 | 0.6 | 0.7 | 0.08 |
| **F2, whole square** | **8.1** | **4.2** | |
| F2, island disc | 10.4 / 9.9 | 5.3 / 5.2 | 0.20 / 0.21 |

- **G13** has about the right total length, but puts it into about three times too many fractures longer than 2 km.
- **F1** has the right mix and less than half the length. It is below every terrain map above at 1:100,000 or finer.
- **The control** is far below all of them. It stays a diagnostic.
- **F2** uses both numbers of the fit. Both islands happen to sit where the model's clustering is dense, so the disc gets more than the square. That was not adjusted.

## 2. What the data cannot settle, kept separate

- **Mapping support and resolution.** The same 83 km² gives 2.8 or 3.8 km per km², depending on map scale. The abundance is uncertain by about a factor of two.
- **Truncation.** Short lines are missed on every map. The Bømlo fit has R² = 0.59 over four scales, and single-scale fits prefer other functions or steeper laws (2.2 and up at 1:5,000).
- **Censoring.** The Bømlo window is 83 km² on an archipelago. No mapped line there is much longer than about 4 km. G13's upper end of 12 km is an extrapolation.
- **Orientation.** Each of the five Bømlo sets has its own exponent, from 1.62 to about 2.2. G13's three sets follow its own foliation. Nothing here tests them.
- **Lithology.** All three regions are granitic. G13 also has paragneiss and schist, which get the same fractures. No measurement for them was found.
- **Lines are not all crushed zones.** Treating every line as damaged rock is an upper bound. See the next part.
- **Fiordland.** No mapped fracture length per area was found. This is the most important missing evidence.

### Which mapped lines are damaged rock?

GPT asked for this after the F2 runs had finished.

| Where | Lines | Length | How checked | What they were |
|---|---|---|---|---|
| Laxemar, Sweden (Berglund and Nyborg 2007) | 42, from lidar | 4 to 39 m | each one visited | 24 fractures, 14 "fracture or fracture zone", 2 clear broken or sheared zones, 2 granite veins |
| Forsmark, Sweden (Stephens 2007) | magnetic lines, number not given | not given there | trenches and drilling | crushed zones in all but one case |
| Norway, national (Gabrielsen 2002) | about 7,800, from satellite images at 1:750,000 | regional | compilation and partial field checks | "almost all" are faults, many with soft fault rock |
| Tromm, Germany (Frey 2022) | 177 lines, 30 mapped faults | 0.2 to 9 km | geological maps, no line-by-line check | faults have 41% of the lines' length per area |
| Bømlo, Norway (Ceccato 2022) | the fit used here | 0.25 km and up | no systematic field check | described as "fracture and fault zones" |

- **Scale decides.** At tens of metres, 5% of the lines are clearly zones, 38% at most. At regional scale nearly all are. G13's 250 m to 12 km lies in between, and no source here tests that range line by line.
- **The Forsmark result does not carry over.** It holds for magnetic lines. The same report stopped using topographic lines there because their meaning was too uncertain. Bømlo's lines are topographic.
- **What follows:** 4.2 km per km² limits all visible lines. It does not measure damaged rock. If only lines over 1 km were crushed, 27% of the fitted length would remain, or 1.1 km per km². With Tromm's share it is 1.7. F1 has 1.8 and F2 5.3 on the island disc.
- **Next test that would help:** a damaged fraction that rises with length. It needs a source for the 250 m to 2 km range first. I would not pick a number without one.

## 3. Width and strength: leave them, but do not trust them

**Width.** G13 takes the crushed zone as 1% of the length. Its bell shape and factor of 1.15 amount to 1.5% of fully damaged rock, averaged along the fracture.

| Length | G13 | Laxemar, 0.0094 L | Forsmark, 0.22 L^0.59 | SFR, 0.18 L^0.66 |
|---:|---:|---:|---:|---:|
| 541 m | 8 m | 5 m | 9 m | 12 m |
| 2 km | 30 m | 19 m | 20 m | 27 m |
| 10 km | 130 m | 94 m | 50 m | 79 m |

These are Swedish boreholes and tunnels in crystalline rock. So G13 is right in size up to about 2 km and high above that. But SKB's widths include the less broken outer zone, and SKB itself calls the relation poor (R² = 0.38 at Forsmark) or unusable (SFR).

**Strength.** At peak damage G13 cuts cohesion by 57% and raises erodibility 3.25 times. At Laxemar and Simpevarp, cohesion in fractured rock is only about 15% lower. That is for 10 to 30 MPa of confining pressure, far more than in a hillslope, so it does not settle G13's value either way. **Missing:** strength and erodibility of crushed zones near the surface.

## 4. Registered test, before any F2 run

**F2** = F1's length law with 11,936 fractures ([`fabric_abundance.py`](fabric_abundance.py)). The first 4,200 are F1's own. All other rock fields equal stock on both seeds. Width, strength and clustering are unchanged. Mean damage in the disc: stock 0.218 / 0.200, F1 0.037 / 0.040, F2 0.101 / 0.116.

- **Runs:** full histories, four compiler settings each (`same`, `nofuse`, `o2`, `local`), v4 engine. Seed 321492: F2. Seed 281115: F2, F1 and stock. 15 new runs in all, whatever the first ones show. No others.
- **Measures:** the 29 from the earlier tests, unchanged, plus 14 in [`fabric_extra.py`](fabric_extra.py) for cliffs, lowlands, steep streams, outlet supply and run time. Same rule: a measure separates only if the groups do not overlap.
- **Guess:** F2 lies between stock and F1 in mean height, land above 600 m, median slope, and the share of steep stream length. On 281115, F1 and F2 move these four the same way as on 321492. No guess for the valley measures or outlets.
- **Already seen:** the 14 new measures were tried on the 13 older islands of 321492 ([data](evidence/fabric/extra-before-f2.json)). Those values are not a registered result.

F2 is chosen by the fit alone. If its islands look worse than F1's, it is still the better supported input.

## 5. Results

All 15 runs finished all six stages. All islands are distinct. Chance per measure is 1.6% for 321492 against stock and 2.9% everywhere else.

**All four guesses hold on both seeds:** F2's median lies between stock and F1 each time.

| Median (range) | | Stock | F1 | F2 |
|---|---|---:|---:|---:|
| Mean height, m | 321492 | 262 (261–264) | 286 (285–290) | 276 (273–277) |
| | 281115 | 261 (260–262) | 275 (271–278) | 269 (266–277) |
| Land above 600 m, % | 321492 | 14.4 (13.9–14.5) | 16.5 (16.3–16.7) | 15.2 (14.9–15.4) |
| | 281115 | 13.7 (13.6–13.8) | 14.9 (14.5–15.3) | 14.6 (14.1–15.7) |
| Median slope, ° | 321492 | 14.6 (14.4–14.7) | 16.1 (15.7–16.5) | 15.6 (15.2–15.7) |
| | 281115 | 13.2 (13.1–13.3) | 14.6 (14.5–14.7) | 14.0 (13.6–14.2) |
| Steep share of stream length, % | 321492 | 11.8 (9.0–12.0) | 22.0 (20.7–24.5) | 16.9 (12.6–18.7) |
| | 281115 | 7.1 (6.2–10.0) | 12.9 (11.4–15.2) | 10.2 (7.5–11.0) |

On 281115, F2's steep stream share overlaps stock, so that one shift is not established there.

**Other measures**

| Median (range) | | Stock | F1 | F2 |
|---|---|---:|---:|---:|
| Over 50°, % of land | 321492 | 5.8 (5.5–5.9) | 7.0 (6.7–7.3) | 6.2 (6.1–6.5) |
| | 281115 | 3.9 (3.9–4.2) | 5.2 (5.0–5.5) | 4.5 (4.3–4.7) |
| Low gentle nodes, my rule, km² | 321492 | 18.6 (18.3–18.8) | 18.8 (17.8–19.6) | 19.4 (19.1–19.7) |
| | 281115 | 22.5 (22.3–22.5) | 22.5 (21.0–23.5) | 22.7 (22.6–23.6) |
| Lake volume, million m³ | 321492 | 0.13 (0.10–0.18) | 1.35 (0.96–1.57) | 0.63 (0.31–1.44) |
| | 281115 | 0.5 (0.3–1.2) | **70 (14–323)** | 0.6 (0.4–0.6) |
| Mean loose material, m | 321492 | 1.7 (1.7–1.8) | 2.2 (1.9–2.8) | 2.0 (1.9–2.2) |
| | 281115 | 1.6 (1.6–1.7) | **4.2 (3.7–4.4)** | 1.8 (1.6–2.3) |
| Outlets over 30 L/s | 321492 | 44 (38–48) | 43.5 (38–46) | 42 (39–43) |
| | 281115 | 34 (33–39) | 37 (34–42) | 38 (33–39) |
| Flow to the sea, m³/s | 321492 | 11.2 (11.2–11.3) | 12.3 (12.3–12.4) | 12.0 (11.9–12.0) |
| | 281115 | 16.8 (16.7–16.8) | 17.5 (17.3–17.7) | 17.4 (17.1–17.7) |
| Formation time, s, four at once | 321492 | 544 (504–664) | 548 (541–553) | 541 (538–554) |
| | 281115 | 622 (611–709) | 637 (629–643) | 614 (608–616) |

- **Solid on both seeds, for F1 and for F2:** mean and median height, land above 600 m, median slope, land over 35°, 50° and 60°, nearly bare land, steep links of 10 m or more, and flow to the sea. That is 10 of 43 measures. None moves one way on one seed and the other way on the other.
- **Lowland shrinks by the original rule.** See the correction below.
- **Nulls:** T/L in all three bands, the valley rise by 240 m for F2, outlet counts, the share of the largest outlets, and steep slopes below 100 m. On 281115 the valley rise does not move for F1 either, so its shift on 321492 did not repeat.
- **Still short of Fiordland.** GPT measured 25.8 to 27.6% steep streams there in three windows by the same rule. T/L at 20 to 35° is 0.96 there and 1.4 to 1.5 in every group here. The valley rise is 17 to 27% there. F1 on 321492 comes closest, at 27 to 37%, but not on 281115.

![Stock, F1 and F2 on 321492](evidence/abundance/maps-321492.jpg)
![Stock, F1 and F2 on 281115](evidence/abundance/maps-281115.jpg)

### Correction: gentle lowland by the original rule

My first version said that F2 adds gentle lowland. That was my own rule: mesh nodes below 60 m with a slope under 5°. By that rule it still does, by 0.8 and 0.2 km². GPT pointed to the original one in `validation/measure.py`: dry ground below 200 m with a slope under 8°. By that rule lowland shrinks ([`lowland.py`](lowland.py), measured after all islands were grown).

| Median (range) | | Stock | F1 | F2 |
|---|---|---:|---:|---:|
| Share of dry land, 60 m cells, % | 321492 | 31.9 (31.5–32.5) | **29.9 (29.4–30.1)** | **30.8 (30.6–31.3)** |
| | 281115 | 36.5 (36.3–36.9) | **34.5 (34.2–35.2)** | **35.4 (34.6–36.0)** |
| Area, 20 m cells, km² | 321492 | 32.2 (32.0–33.1) | **30.5 (29.8–31.0)** | 31.7 (31.4–32.1) |
| | 281115 | 54.6 (54.3–55.4) | **51.0 (50.3–52.4)** | **53.1 (51.6–54.2)** |

Bold separates from stock. GPT's own islands on another machine show the same: 32.2 to 29.6 km² with F1 on 321492. **This is a cost.** The project asks to keep mature lowlands. F1 loses 5 to 7% of them, F2 1 to 3%.

### A warning for F1 on 281115

All four F1 islands get a large mountain lake and more than twice the loose rock. This was found afterwards, so it is an explanation, not a test ([`trough.py`](trough.py), [data](evidence/abundance/trough-281115.json)).

| Lowest rock within 1.5 km, m above present sea level | 60,000 years ago | 22,000 years ago | Today | Thickest loose rock today, m |
|---|---:|---:|---:|---:|
| Stock, four runs | −1 to 18 | −11 to 7 | −21 to −3 | 61 to 88 |
| F1, four runs | −244 to −27 | **−479 to −285** | **−605 to −448** | **516 to 695** |
| F2, four runs | 0 to 106 | −8 to 87 | −155 to 70 | 96 to 309 |

In three of the four F1 runs the lowest rock drops 305 to 358 m between 60,000 and 22,000 years ago. **Ice did this.** At the deepest point it cuts through 491 to 1,087 m of rock and loose material in those 38,000 years, against 103 to 132 m at the deepest point of the four stock runs. In the F1 runs slides add 0 to 156 m there and rivers at most 14 m. Loose rock fills most of the hole later.

- **Two of the four F2 runs** show a weaker, later version: rock down to −118 and −155 m, under 250 and 309 m of loose rock.
- **Open:** whether this is real behaviour or a fault in the glacier step. Fiordland does have deep glacial troughs. But this hole sits on an island of 160 km², and crushed rock should be easier for ice to cut, not harder. F1 has less of it. I have not found the reason.
- **Consequence:** F1's lakes, loose rock and part of its relief on this seed should not be credited to the rock until that is settled.

### What to use

1. **Do not keep 4,200.** It has no source, and results depend on it.
2. **Use F2 as the reference and F1 as the check with less weak rock.** F2 has the observed number of lines. But only some lines are crushed zones. At Tromm, mapped faults have 41% of the length of the mapped lines. If that share held for Bømlo, 1.7 of 4.2 km per km² would be crushed, close to F1's 1.8. So F1 has too few lines, but its amount of weak rock cannot be ruled out. These two are a bracket, not strict limits.
3. **Rely on what both agree on:** the ten measures above.
4. **Settle the glacial hole first.** A change to the rock should not go into production before that.

## Limits

Two seeds, one machine. Groups differ by rounding only, so their spread is not the spread between islands. No viewer, channel, waterfall or naturalness review was done on these islands. Times are for four runs at once, without export. F2 tests the number of fractures. It does not test their width, strength, direction, or their number in schist.

## Sources

- Ceccato et al. 2022, [Solid Earth 13, 1431](https://doi.org/10.5194/se-13-1431-2022): Tables 2 and 5, Fig. 6a. Values "read from Fig. 6a" were measured on the published chart. The raw length table on Mendeley Data was not used.
- Frey et al. 2022, [Solid Earth 13, 935](https://doi.org/10.5194/se-13-935-2022): Table 1.
- Ovaskainen et al. 2023, [Solid Earth 14, 603](https://doi.org/10.5194/se-14-603-2023): Table 3.
- SKB [R-06-14](https://skb.se/publikation/1546537/R-06-14.pdf) section 5.2 and chapter 2 (Laxemar, Simpevarp), [R-07-45](https://skb.se/publikation/1578331/R-07-45.pdf) Fig. 5-16 (Forsmark), [R-10-49](https://skb.com/publication/2307446/R-10-49.pdf) section 5.3.4 (SFR).
- Berglund and Nyborg 2007, field check of 42 lidar lines, counted from Appendix 1: [SKB P-06-281](https://skb.se/publikation/1591807/P-06-281.pdf)
- Gabrielsen and others 2002, Norwegian lineaments: Norwegian Journal of Geology 82, abstract and p. 153 ff.
