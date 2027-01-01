set -eu
app=out/rebuild/Icefall-G13.html
d=evidence/connected
mkdir -p "$d/scales"
FLOW_DIR="$d" python -u validation/continuity.py "$app" 281115 321492
for seed in 281115 321492;do
 python -u validation/channel_audit.py "$app" $seed "$d/$seed-channels.json"
 python -u validation/scale_survey.py "$app" $seed "$d/scales"
done
