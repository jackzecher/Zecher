set -eu
app=out/controls/Icefall-G13.html
d=evidence/controls
mkdir -p "$d/scales" out/controls
case "$1" in
pack) python controls/build.py "$app" out/controls/281115.bin out/controls/321492.bin ;;
rivers)
FLOW_DIR="$d" python -u validation/continuity.py "$app" 281115 321492
for seed in 281115 321492;do
 python -u validation/channel_audit.py "$app" $seed "$d/$seed-channels.json"
 python -u controls/falls.py "$app" $seed release/$seed/stage6.npz "$d/$seed-drops.json" out/controls/$seed.bin
done ;;
screens)
python -u validation/connected_view.py "$app" "$d" ;;
geometry)
for seed in 281115 321492;do
 python -u validation/scale_survey.py "$app" $seed "$d/scales"
 python -u validation/fine.py "$app" release/$seed/stage6.npz --samples "$d" --out "$d"
done ;;
*) exit 1 ;;
esac
