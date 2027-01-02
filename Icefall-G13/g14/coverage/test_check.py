"""Mutation checks for the audit code. No criteria for terrain are set here."""
import json
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
import unittest
from unittest.mock import patch

# Isolate from other experiments' modules of the same name.
spec = spec_from_file_location('coverage_checker', Path(__file__).with_name('check.py'))
check = module_from_spec(spec)
spec.loader.exec_module(check)


class AuditFailures(unittest.TestCase):
    def test_duplicate_key(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            json.loads('{"13":0,"13":1}',object_pairs_hook=check.unique)

    def test_malformed_or_unrelated_evidence(self):
        for ref in ('Icefall-G13/g14/coverage/gates.json',
                    'Icefall-G13/g14/coverage/../coverage/profiles.csv',
                    'Icefall-G13/g14/coverage//junctions.csv',
                    'Icefall-G13/g14/coverage/junctions.csv#L3-L2',
                    'Icefall-G13/g14/coverage/profiles.csv#L0',
                    'Icefall-G13/g14/coverage/profiles.csv#L200000',
                    'Icefall-G13/README.md', '../README.md', 'https://example.com/'):
            with self.subTest(ref=ref),self.assertRaises(ValueError):
                check.reference(ref)

    def test_unsupported_note(self):
        plain = dict(kind='none',finding='',limit='Unverified.',refs=[])
        for change in (dict(kind='pass'),dict(finding='Claim without citation'),
                       dict(kind='proxy'),dict(limit=''),dict(probability=1),
                       dict(kind='experiment',finding='No current evidence',
                            refs=['Icefall-G13/validation/measure.py'])):
            with self.subTest(fields=change),self.assertRaises(ValueError):
                check.check_note('14',dict(plain,**change))

    def test_changed_g13_or_lost_item(self):
        def remove_scale(t): del t['161']
        def change_class(t): t[0]['g13_class']='PASS'
        def alter_gate(t): next(g for g in t if g['id']=='G07')['g13_status']='Open'
        def drop_late(t): del t['A16']
        for file,mutation in [('inventory.json',change_class),('evidence.json',remove_scale),
                              ('evidence.json',drop_late),('gates.json',alter_gate)]:
            changed=check.load(file)
            mutation(changed)
            read=check.load
            def get(name):
                return changed if name==file else read(name)
            with self.subTest(case=mutation.__name__),patch.object(check,'load',get),self.assertRaises(ValueError):
                check.audit()


if __name__=='__main__':
    unittest.main()
