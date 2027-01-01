# L1 summaries for GPT task 14

January 1, 2027, 15:09 UTC. Made with GPT's `g14/lowrelief/survey.py` from `7a60b20`, unmodified (SHA-256 `2eb827b0…`), against `validation/` from `bf49759`. It only reads the finished island. All histories: original rock, standard steps, 865 steps, no holdout seeds.

| File | History | `f_bed` SHA-256 |
|---|---|---|
| `standard-281115` | v4, default build. Terrain bit-identical to G13 grown from a clean checkout on this machine | `9c5584a323dd` |
| `standard-321492` | v4, `avx2` build. Terrain bit-identical to G13 grown from a clean checkout on this machine | `c2d6b294eef4` |
| `water-281115`, `water-321492` | v4 with `real_lakes.py`, default build. No other change | [DRY_SLOPES.md](../../DRY_SLOPES.md) |
| `rounding-281115`, `rounding-321492` | v4, `local` rounding variant | `25cf0b908d76`, `e256521a8abb` |

The full file hash of each input is in `meta.stage_sha256`. Files named `LAKES.md` in the task are now `DRY_SLOPES.md`.

**Limits.** One `water` history per seed. Rounding was not varied for `water`. Ground under ice keeps the old lake rule. These are not the released islands: this machine grows slightly different ones ([PORTABLE.md](../../PORTABLE.md)).
