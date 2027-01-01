"""Corrupt one material, diagnostic or chronology field at a time."""
import unittest
from copy import deepcopy
from pathlib import Path
from record12 import read,check,audit,balance

ROOT = Path(__file__).resolve().parent/'talus'


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ROOT,'talus321492_100_8')
        cls.row = next(r for r in cls.data['steps'] if r['marine']['records'][0]['cover_m3']<0)

    def test_negative_net_loose_allowed(self):
        r = self.row
        self.assertGreater(r['marine']['rock_m3'],r['marine']['wave_m3'])
        balance(r['marine'],r['book'],1.)

    def test_negative_grains_rejected(self):
        r = deepcopy(self.row)
        r['book'][2] = -1.
        with self.assertRaises(AssertionError):
            balance(r['marine'],r['book'],1.)

    def test_double_count_rejected(self):
        r = deepcopy(self.row)
        r['marine']['wave_m3'] += r['marine']['debris']['placed_m3']
        with self.assertRaises(AssertionError):
            balance(r['marine'],r['book'],1.)

    def test_false_closure_rejected(self):
        r = deepcopy(self.row)
        r['marine']['debris']['net_loose_m3'] -= 1.
        with self.assertRaises(AssertionError):
            balance(r['marine'],r['book'],1.)

    def test_missing_or_stale_survey_rejected(self):
        for key in ('missing','stale'):
            a = deepcopy(self.data)
            if key=='missing':
                a['water'].pop()
            else:
                a['water'][-1]['bed'] = a['water'][0]['bed']
            with self.assertRaises(AssertionError):
                audit(a,321492,8,1.)

    def test_missed_event_rejected(self):
        a = deepcopy(self.data)
        a['steps'][5]['ledger'][0] += 1.
        with self.assertRaises(AssertionError):
            audit(a,321492,8,1.)
