# Replay coupled wave tests

[T5 protocol](T5.md) · [T6 bar rule](T6.md) · [Earlier replay](REPLAY.md)

Work from Icefall-G13 after the earlier replay in the same shell. The directory named by `$d` holds the T1 snapshots and matching restart states. The experiment below uses standalone processes. Allow several minutes per set of single-step trials. The longer histories need additional time.

```bash
set -eu
p=g14/turnover
python -B "$p/bar.py" "$d/bar"
export BAR_BUILD="$d/bar"
python -B -m unittest discover -s "$p"
for seed in 281115 321492
do
  python -B "$p/verify_bar.py" "$d" "$seed" "$d/bar" > "$d/verifybar$seed.log"
  python -B "$p/bench5.py" "$d" "$seed" 32 $dates > "$d/t5a$seed.log"
  python -B "$p/bench5.py" "$d" "$seed" -128 $dates > "$d/t5b$seed.log"
  python -B "$p/bench5.py" "$d" "$seed" -512 $dates > "$d/t5c$seed.log"
  python -B "$p/history5.py" "$d/dated8water_${seed}_0" "$seed" 0 water 8 dated 332
done
```

The negative selectors are separate batches for 64 and 128 turns, then 256 and 512. Each batch begins from the same saved state. The first result in each batch has no spatial difference to its predecessor. The one-turn result is shared by the fixed and varying levels. The inherited control uses the historical ocean and exposure. The variable sea curve uses right endpoints and the original step ends at its prescribed level. Only the coupled subinterval varies. Total river water and sediment inputs are fixed for each starting state.

`bar.hpp` adds a separate function after the stock G13 `shore.hpp`. Its first 15 arguments are exactly those of `coast13`. Additional arguments are the positive swash band in metres and an output buffer of ten doubles. Use 1.1 m for the central experiment. Zero selects the disabled comparison. Every call resets its diagnostics. A point may appear repeatedly across calls. Use only for unfrozen ground. No generated binaries or changes to the original engine are needed in source control.

The first native build differed from the control on the synthetic notch test by 5.55 × 10⁻¹⁷. Explicitly contracting the last notch update on an FMA-capable native build restored the original arithmetic. The generic x86-64 build keeps contraction off. Toolchain behavior can differ. Require the controls on each host. A failure here invalidates bitwise equivalence on that build.
