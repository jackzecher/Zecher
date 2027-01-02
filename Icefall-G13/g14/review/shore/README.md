# Shore rules on finer points

Review-only code. The engine's waves were set on points 20 m apart. Closer points see narrower shelter and thinner rocks, so two rules were repaired and a third was missing. `shoreopen.py` switches them on by letter, `--shore vap` in `../rivers/arm.py`. Ground outside the squares of finer points keeps the engine's own result.

| Letter | Rule | Check at 5 and 2 m |
|---|---|---|
| v | A wave direction counts only where the point sees 60 m of open water that way | Waves inside an inlet 10 m wide: 28 and 31% after 20 m, under 13% from 50 m on |
| a | A point is cut from every side that gets waves, not only from its best one | A straight cliff goes back as fast as at 20 m, within 3%. A lone rock 20 m wide stands 900 to 1,000 years, 700 before |
| p | Waves cut rock down to high tide. The ledge that is left wears by the engine's own rule for rock under water | A ledge 26 and 27 m wide with a slope of 0.061 and 0.062. All the rock cut is handed on as sediment |

The one number that was set here is the share of the waves that cuts from each side (0.766, `sides.py`). It is the value at which a straight cliff goes back as fast as in the engine.

```
g++ -O3 -std=c++17 -fno-math-errno -fopenmp -shared -fPIC -march=native shore2.cpp -o shore2.so
$PY test_shore.py $COAST_WORK/XR          # about 20 seconds
```
