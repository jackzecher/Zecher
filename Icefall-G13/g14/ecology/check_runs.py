"""Compare offline development results to a fixed summary. No generation or fitting."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
from difflib import unified_diff


def measurements(folder):
    table = StringIO()
    csvout = csv.writer(table, lineterminator='\n')
    habitat = ('forest', 'shrub', 'grass', 'wet', 'bare')
    csvout.writerow(['seed', 'case', 'eligible_km2', 'grass_equiv_km2',
                     'n20', 'total20_km2', 'largest20_km2', 'n60', 'total60_km2',
                     'largest60_km2', 'largest60_cardinal_km2', 'peak60', *habitat])
    for seed in (281115, 321492):
        def load(source):
            d = json.loads((folder / f'{seed}-{source}.json').read_text())
            if d['seed'] != seed:
                raise ValueError('Seed mismatch')
            return d
        e1 = load('E1')
        e2 = load('E2')
        src = load('sources')
        variants = e1['experiments']
        if not (e1['verified_g13_observer'] and e1['identical_when_disabled']):
            raise ValueError('Missing control')
        base = e2['g13']['grass']
        if any(variants['g13'][k] != v for k, v in base.items()):
            raise ValueError('Baseline changed between trials')
        central = e2['changes']['central']
        if abs(src['footprint_km2']-central['no_wind']['grass60']['largest_km2']) > 1.e-10:
            raise ValueError('Hydraulic attribution covers a different patch')
        if src['annual_source_max_error_m3yr'] > 1.e-5:
            raise ValueError('Weather disagrees with the recovered source')
        for group, result in e2['changes'].items():
            ledger = result['water_budget']
            if (ledger['closure'] > 1.e-8 or ledger['absolute_residual'] > 1.e-8
                    or ledger['worst_node'] > 1.e-5):
                raise ValueError('Rejected groundwater balance')
            for case in ('no_wind', 'with_wind'):
                variants['E2_'+group+'_'+case] = result[case]
        for case, data in variants.items():
            a, b = data['grass20'], data['grass60']
            label = case if case == 'g13' or case.startswith('E2_') else 'E1_'+case
            row = [seed, label, e1['gentle60']['km2'], data['equivalent60_km2'],
                   a['patches'], a['km2'], a['largest_km2'],
                   b['patches'], b['km2'], b['largest_km2'], b['largest_four_neighbor_km2'],
                   data['peak60'], *(data['fractions'][k] for k in habitat)]
            csvout.writerow(f'{x:.6f}' if isinstance(x, float) else x for x in row)
    return table.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    folder = parser.parse_args().out
    path = folder / 'development.csv'
    values = measurements(folder)
    baseline = Path(__file__).with_name('development.csv')
    if path.resolve() == baseline.resolve():
        raise ValueError('Choose a separate output folder')
    path.write_text(values)
    reference = baseline.read_text()
    if reference != values:
        print(''.join(unified_diff(reference.splitlines(True), values.splitlines(True),
                                   fromfile=str(baseline), tofile=str(path))))
        raise SystemExit('The development measurements changed')
    print('Development summary reproduced', len(values.splitlines())-1, 'rows')
