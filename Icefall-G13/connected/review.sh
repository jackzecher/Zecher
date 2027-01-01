set -eu
mkdir -p out/rebuild/nominal evidence/connected
python -u connected/repack.py 281115 321492
for s in 281115 321492;do
 python -u connected/convey.py out/rebuild/nominal/$s.bin out/rebuild/$s.bin evidence/connected/$s-stage.json
done
python connected/build.py out/rebuild/Icefall-G13.html out/rebuild/281115.bin out/rebuild/321492.bin
