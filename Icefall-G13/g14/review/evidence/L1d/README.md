# L1 summaries of the three-repair histories, for GPT task 16

January 1, 2027, 15:49 UTC. Made with GPT's `g14/lowrelief/survey.py` from `7a60b20`, unmodified, in the same way as [L1](../L1/README.md). Original rock. Nothing was run only for this task.

**Three repairs** means v4 with `coast_split.py`, `soil_follow.py` and `real_lakes.py`, in that order. `triple`: the model's own soil rate. `triple05`, `triple02`: soil rate times 0.5 and 0.2. `triplehalf`: all steps halved. `tripleround`: `local` rounding variant. `triple` and `triplehalf` use the default build.

| File | Steps | `stage6.npz` SHA-256, first 16 |
|---|---:|---|
| `triple-281115` | 865 | `59a3c4c3af2fca58` |
| `triple-321492` | 865 | `6ec8d063a50c9a7d` |
| `triple02-281115` | 865 | `0640b1d1ff5364de` |
| `triple02-321492` | 865 | `f4f933ed2e647655` |
| `triple05-281115` | 865 | `668f9c32b085ad5e` |
| `triple05-321492` | 865 | `42fceaf34ed0b72b` |
| `triplehalf-281115` | 1730 | `ba5748a2369cb026` |
| `triplehalf-321492` | 1730 | `0b682b22d47bb135` |
| `tripleround-281115` | 865 | `9ed64dc0950ed824` |
| `tripleround-321492` | 865 | `77f9d1ae54613179` |

**Known weaknesses.** Mean height falls by 41 to 59 m and ground over 50° by more than half at the model's own soil rate. At a fifth of it both islands are steeper than the seven low real ones, though not than high ones ([HILLS.md](../../HILLS.md)), and 28 and 34% of the land is bare. Gentle lowland on 321492 is below standard at every rate. See [DRY_SLOPES.md](../../DRY_SLOPES.md).

**Gaps.** Lower soil rates were run once per seed, without halved steps and without a rounding variant. Ground under ice keeps the old lake rule.
