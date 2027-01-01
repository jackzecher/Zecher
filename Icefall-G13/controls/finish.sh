set -eu
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p out/controls evidence/controls
for s in 281115 321492; do
 python -u controls/capacity.py $s
 python -u controls/validate_tables.py $s
done
bash controls/verify.sh pack
