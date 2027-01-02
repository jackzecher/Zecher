# River years

Move through the last three water years of the [S1 experiment](../seasons/RESULTS.md). This is an offline inspection of two fixed G13 terrains with daily supply, evaporation, snow, aquifer transfer and temporary pond storage. Compare the annual steady network, a day in the moving record and the percentage of days each link reaches 8 L/s. Click a channel to see its hydrograph and walk the same flow path. The page distinguishes zero from positive flow below the display threshold.

![An example station on island 281115](evidence/281115.jpg)

| Record | 281115 | 321492 |
|---|---:|---:|
| Stations | 25,425 | 16,840 |
| Daily values | 27,840,375 | 18,439,800 |
| Annual ordinary links at least 8 L/s | 14,736 | 9,945 |
| At or above 8 on all 1,095 days | 3,148 | 1,051 |
| Below 8 at least once | 11,588 | 8,894 |
| Exactly zero at least once | 1,650 | 1,635 |
| Smallest observed network above 8, km | 84.46 | 45.52 |
| Largest observed network above 8, km | 508.50 | 336.57 |

The last two rows use **only** the archived reaches classified as ordinary channels. Selection includes every nonmarine node at least 4 L/s in either annual flow estimate, qualifying outlets, the strongest apparent start and its donors. The largest values are much lower than a count over all terrain edges on storm days. No unrecorded cell is asserted dry. Stations share water. Summing their discharges would count the same water repeatedly. Ocean input uses the daily sea ledger, including direct delivery.

![View on island 321492](evidence/321492.jpg)

## Archive and checks

The packer keeps 46,280,175 individual station-days in chronological order. Daily magnitudes are quantized as half-open ranges with exact breaks at the observed thresholds. Code zero is reserved for zero. All means, counts, dates of peak flows and maxima use the station archive before binning. All daily dates are synthetic, and the generation of weather extremes is an open failure. The UI compares the same initial geometry every day, even after its ice has run out. Unresolved changes to the drainage surface can change routes.

An early preview mislabeled daily ocean volume as m³/s. The corrected viewer divides by 86,400 and checks against all 1,095 independently summed daily flows on both islands. Re-reading the compressed browser arrays at 57 and 56 stations respectively recovers each sample value's range for every day. Tests run in Chromium at 1440, 390 and 320 CSS pixels, offline. The last two emulate touch and screen sizes. Physical iOS memory, Safari behavior and mobile performance are untested. See [281115 browser](evidence/281115-browser.json), [321492 browser](evidence/321492-browser.json), [first input](evidence/281115-measurements.json) and [second input](evidence/321492-measurements.json).

## Reproduce

Run from Icefall-G13. Use the [watershed rasters](../basin/README.md) and the [daily archive](../seasons/METHOD.md) from the same release. Use Python 3.11+ and installed Playwright Chromium, or set ICE_CHROMIUM to its executable. The final HTMLs are standalone. They require browser support for gzip DecompressionStream and WebP.

    d=runs/g14-calendar
    for s in 281115 321492; do
      python -B g14/calendar/pack.py runs/g14-seasons/primary release runs/g14-atlas "$s" "$d"
      python -B g14/calendar/build.py "$d" runs/g14-atlas "$s" "$d"
      python -B g14/calendar/verify.py "$d" "$s" "$d/verified" runs/g14-seasons/primary
    done
