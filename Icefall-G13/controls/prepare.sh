set -eu
mkdir -p out/shore/nominal evidence/shore evidence/controls out/controls
python -u controls/prepare.py 281115 321492
for s in 281115 321492;do
 python -u connected/convey.py out/shore/nominal/$s.bin out/shore/$s.bin evidence/shore/$s-stage.json
done
python connected/build.py out/shore/Icefall-G13.html out/shore/281115.bin out/shore/321492.bin
