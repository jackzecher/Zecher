# Review coordinator

Only the **blind** directory goes to reviewers. Use a fresh context for each reviewer. Give them no project material or other responses. Have each reviewer follow RATE.md and return one complete CSV (A.csv, B.csv, C.csv) in a sibling reviews directory. Preserve the original files. No script can certify reviewer independence. Record the conditions and any prior exposure separately.

For this exercise the packet directory is `runs/g14-relief`. A new experiment can issue new IDs and a fresh, unpredictable order using a new directory. This never overwrites an existing blind draw.

```sh
python g14/relief/packet.py --out runs/g14-relief/other-draw
```

After all responses are complete, seal the votes and render geographic replays from Icefall-G13.

```sh
python g14/relief/review.py --reviews runs/g14-relief/reviews/{A,B,C}.csv --replay
```

This checks the blind packet against its original SHA-256 lock, requires at least three unique filenames and file hashes, enforces complete identifier coverage and valid scales for all ratings, and writes `reviews.lock.json` before showing any results. The checked samples, exact observations, per-reviewer summaries, paired differences, rating spreads and divergent calls are then in `after-review/scores.json`. `--replay` renders the original orientations and a wider north-up context at each location. The attribution is included on every plate. A defect can be localized from page percentages to the nearest 60 m cell. For example, with the same sealed reviews:

```sh
python g14/relief/review.py --reviews runs/g14-relief/reviews/{A,B,C}.csv --locate R4980-01 50 50
```

Use the output coordinates in the original projected field. Confirm alleged defects under both lights and on raw elevations. Separate DSM artifacts, masks and raster aliasing from generated geometry. Record every reviewer's observations, disagreement and unresolved sites. Validate the same tell at two independent locations by two reviewers and investigate major integrity failures separately. No automatic keyword counts. The score script implements only the quantitative portion of SPEC G07. It cannot establish realism at absent scales or with missing motion evidence. The packet includes no valid matched 20 km pairs or ground views. A positive result at 1 km covers coarse regional relief only.

Reproduce the identical trial without distributing its key prematurely by using `--replay-key runs/g14-relief/key.json --out runs/g14-relief/reproduction` on packet.py. Compare both `lock.json` files byte for byte in the same environment. New draws are new exploratory trials and cannot replace an adverse primary result.
