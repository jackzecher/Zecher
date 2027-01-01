"""Audit numerical records without running the simulator or writing a file.

This checks consistency and completeness of the experimental evidence only.
It cannot certify a terrain, historical, or population acceptance criterion.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from pond_stage import HERE, ROOT, refreshed_source


CASES = (
    'g13', 'repose', 'cadence', 'shield', 'fresh', 'clock', 'debris', 'trial',
    'steady', 'refreshed', 'stock', 'core', 'transit', 'energy', 'coreclock',
    'energyclock',
)
SEEDS = (281115, 321492)


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def finite(obj):
    if isinstance(obj, dict):
        return all(finite(value) for value in obj.values())
    if isinstance(obj, list):
        return all(finite(value) for value in obj)
    if isinstance(obj, float):
        return math.isfinite(obj)
    return True


def read(folder, name):
    obj = json.loads((folder/name).read_text())
    assert finite(obj), name
    return obj


def review(folder):
    if not __debug__:
        raise RuntimeError("Run checks without Python optimization")
    records = read(folder, 'results.json')
    pond = read(folder, 'pond-review.json')
    accelerated = read(folder, 'pond-v3.json')
    queue = read(folder, 'queue-counterexample.json')
    assert queue['kernel_sha256'] == pond['source']['land.so']
    assert len(queue['cases']) == 12 and queue['maximum_error_m3'] < 1.e-11
    for item in queue['cases']:
        assert abs(item['margin_bed_m'] - item['expected_bed_m']) < 1.e-11
        assert item['queued_m3'] == (60. if item['calls'] == 1 else 0.)
        assert abs(item['deposited_m3'] + item['export_m3'] + item['queued_m3'] - 100.) < 1.e-11
    for key in ('M04', 'G02', 'G03'):
        assert records[key] == 'UNVERIFIED'
    for path, expected in records['scripts_sha256'].items():
        assert digest(HERE/path) == expected, path
    assert digest(folder/'pond-review.patch') == pond['patch_sha256']
    reviewed = refreshed_source((ROOT/'engine/form.py').read_text())
    target = hashlib.sha256(reviewed.encode()).hexdigest()
    assert target == pond['source']['form.py'] == accelerated['install']['g13_sha256']
    assert accelerated['install']['staged']['output_sha256'] == accelerated['staged_inputs']['form.py']
    assert accelerated['install']['staged']['base'] == 'v3'
    assert accelerated['install']['rejected_inputs'] == 7
    assert accelerated['routing']['random_two_outlet_profiles'] == 512
    assert accelerated['faces']['mask_combinations'] == 64
    assert accelerated['faces']['shielded_covered_change_m'] == 0.
    assert accelerated['faces']['unprotected_leak_m'] > 0.
    assert abs(accelerated['exposed']['measured_m3']-accelerated['exposed']['exact_m3']) < 1.e-12
    assert records['energy_control']['old_energy_drop_m4'] < 0. < records['energy_control']['new_energy_drop_m4']
    by_key = {(row['seed'],row['variant']):row for row in records['records']}
    assert len(by_key) == len(records['records']) == len(CASES)*len(SEEDS)
    for seed in SEEDS:
        control = records['unchanged'][str(seed)]
        assert control['repeats'] == 3
        for key in ('all_repeats_equal', 'all_metrics_match_archive', 'coarse_fields_match_archive',
                    'split_fields_match_archive', 'checkpoint_unchanged'):
            assert control[key], (seed,key)
        assert records['avalanche_only'][str(seed)]['metrics_identical']
        expected = read(ROOT/'evidence/recurrence', f'{seed}-500y.json')['checkpoint_sha256']
        for code in CASES:
            row = by_key[seed,code]
            assert row['source_unchanged'] and row['input_sha256'] == expected
            assert row['minimum_inventory_m'] >= 0.
            depth = [1,2,4,8] if code in {'g13','steady'} else [1,2]
            assert [r['n'] for r in row['runs']] == depth
            assert [r['levels'] for r in row['comparisons']] == [[x,2*x] for x in depth[:-1]]
            if code in {'g13','steady'}:
                assert len(row['reruns']) == 2 and all(s['identical'] for s in row['reruns'])
            if code == 'g13':
                assert all(r['archive_diff'] == [] for r in row['runs'][:2])
            if code == 'fresh':
                assert row['all_levels_abs_max']['spread_under_grounded_ice_m'] == 0.
        original = pond['runs'][str(seed)]
        assert original['unchanged'] and [r['calls'] for r in original['levels']] == [1,2,4,8]
        staged = accelerated['window'][str(seed)]
        assert staged['archive_sha256'] == expected
        assert [r['calls'] for r in staged['comparisons']] == [1,2]
        for i, row in enumerate(staged['comparisons']):
            assert row['matches'] and original['levels'][i]['matching_probe']
            signature = original['levels'][i]['final_hash']
            assert row['signature'] == signature == by_key[seed,'fresh']['runs'][i]['final_hash']
        original_pair = original['comparisons'][0]['common_nonmarine']
        assert original_pair == by_key[seed,'fresh']['comparisons'][0]['common_nonmarine']
    return by_key


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path, nargs='?', default=HERE)
    args = parser.parse_args()
    outcomes = review(args.evidence)
    print(f"Verified internal consistency for {len(outcomes)} records. Full criteria unverified. Original G03 diagnostic still failed.")
    for seed in SEEDS:
        print(f'\n### {seed}\n')
        print('| Variant | P95, m | P99, m | Peak, m | Mean, m | Over 10 m, km² | Outlet shift, km² |')
        print('|---|---:|---:|---:|---:|---:|---:|')
        for code in CASES:
            item = outcomes[seed,code]['comparisons'][0]['common_nonmarine']
            _, p95, p99, peak = item['abs_bed_delta_p50_95_99_max_m']
            print(f"| `{code}` | {p95:.3f} | {p99:.3f} | {peak:.2f} | "
                  f"{item['abs_bed_delta_area_mean_m']:.4f} | {item['over_10m_km2']:.3f} | "
                  f"{item['outlet_shift_over_250m_km2']:.3f} |")
