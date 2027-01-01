"""Falsify the public compact record without opening any large source archive."""
import csv
from pathlib import Path
import shutil
import tempfile
import unittest

from audit import validate
from early import HERE


class Rejections(unittest.TestCase):
    def altered(self,name,mutate):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)
            for src in (HERE/'evidence').glob('*.csv'):
                shutil.copyfile(src,out/src.name)
            table=out/(name+'.csv')
            with table.open() as f:
                rows=list(csv.DictReader(f))
            mutate(rows)
            with table.open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                validate(out)

    def test_duplicate(self):
        self.altered('dates',lambda r:r.append(r[0].copy()))

    def test_switched_clock(self):
        self.altered('windows',lambda r:r[0].update(y1=25000))

    def test_missing_site(self):
        self.altered('connection',lambda r:r.pop())

    def test_wrong_trajectory(self):
        self.altered('withheld',lambda r:r[2].update(chord='7.2'))

    def test_bad_bound(self):
        self.altered('pieces',lambda r:r[0].update(lower='9999'))

    def test_corrupt_accounting(self):
        self.altered('frozen',lambda r:r[0].update(lost_km2=1000))

    def test_nonfinite(self):
        self.altered('summary',lambda r:r[0].update(unsplit_head='nan'))


if __name__=='__main__':
    unittest.main()
