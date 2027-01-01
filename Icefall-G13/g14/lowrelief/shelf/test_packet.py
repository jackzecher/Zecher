"""Ensure known falsifications of the compact evidence fail. No native archive access."""
import csv
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

import check_peaks
import verify as v

base = v.HERE/'evidence'


class Packet(unittest.TestCase):
    def altered(self,table,modify):
        with TemporaryDirectory() as d:
            root=Path(d)
            for p in base.iterdir():
                if p.suffix in ('.csv','.json'):
                    shutil.copyfile(p,root/p.name)
            path=root/(table+'.csv')
            rows=v.records(path)
            modify(rows)
            with path.open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                (check_peaks.check if table=='peaks' else v.validate)(root)

    def test_repeated_date(self):
        self.altered('timeline',lambda rows:rows.append(rows[0]))

    def test_wrong_pond(self):
        self.altered('ponds',lambda rows:rows[0].update(archived='0.42'))

    def test_missing_matched(self):
        self.altered('matched',lambda rows:rows.pop())

    def test_wrong_peak(self):
        self.altered('peaks',lambda rows:rows[1].update(row='-1'))

    def test_changed_inventory(self):
        self.altered('inventory',lambda rows:rows[0].update(dS='1.25'))

    def test_nonfinite(self):
        self.altered('footprints',lambda rows:rows[0].update(final_S='nan'))

    def test_wrong_subset(self):
        self.altered('tails',lambda rows:rows[0].update(cells='7'))


if __name__=='__main__':
    base=Path(sys.argv.pop(1)) if len(sys.argv)>1 else v.HERE/'evidence'
    unittest.main()
