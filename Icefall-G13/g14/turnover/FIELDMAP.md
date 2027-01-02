# Island Skeleton field atlas

[River atlas baseline](RIVER_ATLAS.md) · [Debris assumptions](DEBRIS.md) · [Process changes](REACH_CHANGES.md) · [Incoming water](T14.md)

The private file compares two actual development islands. Each comparison keeps the same mesh, the same starting ground at 3.025 Ma and the same nominal 3,125-year update. Each experiment has its own evolving channels, ice, sediment and coast. Four surveys are shared across the ten histories, at 3.000, 2.850, 2.725 and 2.700 Ma. These dates are unevenly spaced. The last includes the prescribed jump in sea level.

**Pick a station and use Compare.** The station stays on the same vertex when the river changes or the site drowns. The largest river can change rank. Use Main river when you want to follow the largest outlet in the new calculation. Pin station adds a fragment to the local address that records island, model, date and vertex. Bookmark that address for use on the same device with the file in the same place.

Use the bar treatment with zero retention as the reference when examining fallen debris. The half and full choices are bounds with an uncalibrated clearing time. Treat them as sensitivity tests. Revised river plume changes how water supplies the jet at entry to the sea. Its reference is the original atlas. There are no bank-law changes in these maps.

- **Difference** displays elevation relative to the atlas. In the original atlas view, it shows the finer step minus the displayed bed. Orange is higher, blue lower. The color scale saturates at 25 m. Brightness includes shading and underwater attenuation. The point values show the full difference.
- **Largest shift** uses the maximum absolute elevation change when halving the atlas time step. Select the whole island, the largest outlet basin or its main river. The same points are available on each variant.
- **What moved this point** shows the original atlas calculation and the difference with its finer run. Values are signed contributions to the bed. Changing model leaves this reference visible. The separate material history below it follows the selected experiment.

The model measures a potential annual supply. The one-year fill test checks whether that supply can establish head in the model's hollows. It does not establish a continuous current or certify a waterfall. Relief is a triangle interpolation on a nominal 120 m mesh. Reading a centimetre-quantized number at a point gives no additional horizontal resolution. Between-model differences use independently rounded heights and can have up to 1 cm of display error. The process terms are individually rounded. Do not use the display to score the model.

## Rebuild the private file

Use the [atlas environment](RIVER_ATLAS.md#rebuild), [bank-free debris histories](DEBRIS.md#checks-and-reproduction), [signed process records](REACH_CHANGES.md#checks-and-reproduction) and the eight-step jet histories. The packer expects five complete runs per seed, the first and last next to the three debris treatments in the order below. Use the checked-out template and scripts with a new destination. No server is needed.

```bash
p=g14/turnover
for seed in 281115 321492
do
  python -B "$p/fieldmap.py" data "$d/field$seed.json" "$seed" \
    "$d/a13_${seed}_8" "$d/a13_${seed}_16" \
    "$d/island${seed}_8" "$d/watermap${seed}_8.log" \
    "$d/talus${seed}_0_8" "$d/surveytalus${seed}_0_8.log" \
    "$d/talus${seed}_50_8" "$d/surveytalus${seed}_50_8.log" \
    "$d/talus${seed}_100_8" "$d/surveytalus${seed}_100_8.log" \
    "$d/flow14_${seed}_8_1" "$d/surveyflow14_${seed}_8_1.log"
done
html="$d/Island-Skeleton-Field-Atlas.html"
python -B "$p/fieldmap.py" page "$html" "$d/field281115.json" "$d/field321492.json"
python -B "$p/check_fieldmap.py" "$html"
```

## Offline verification

The delivered HTML has 38,629,539 bytes and SHA-256 `cf8f223a94241c52cb8ebc0ab38e481d36316f661d4e0c8e6db42e56088a9c1e`. Run the test with Playwright and Chromium. Set ICE_CHROMIUM for a local executable. All three offline layouts passed at 1340 × 890, 390 × 844 and 320 × 680 CSS pixels. Each exercised 32 alternative states across the eight atlas surveys, same-point comparisons, return to the main river, regional jumps, relief controls and pinned reloads. Chromium reported 148, 109 and 103 MB of sampled JavaScript heap respectively. These coarse samples omit graphics and browser overhead. They are neither peak memory measurements nor tests on physical phones.

An intermediate build lost its desktop tab during a concurrent simulation. The final build uses native typed-array base64 decoding when available and reuses decoded data. Resource pressure is still possible. The file is a static inspector and cannot recompute terrain.
