"""Tests locaux sans Odoo. python -m unittest discover -s tests -v"""
import ast
import csv
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

ADDON = Path(__file__).resolve().parents[1] / 'saam_ram_control'
sys.path.insert(0, str(ADDON))
from engine import assess, demonstration, profile, total, label


class TestComparison(unittest.TestCase):
    def setUp(self):
        self.plan = demonstration('PF2')

    def test_profiles(self):
        self.assertEqual(demonstration('PF1'), {'8': 1})
        self.assertEqual(self.plan, {'8': 2})
        self.assertEqual(total(self.plan), 16)
        self.assertEqual(label(self.plan), '2 × 8 Go')

    def test_tp5_source(self):
        graph = {}
        with Path(__file__).with_name("nomenclatures_tp.csv").open(encoding="utf-8-sig") as data:
            rows = csv.reader(data)
            next(rows)
            for assembly, component, qty, unit in rows:
                key = assembly.split(" - ")[0]
                child = component.split(" - ")[0]
                self.assertEqual(unit, "Unité(s)")
                graph.setdefault(key, []).append((child, int(qty)))
                if child == "A5":
                    self.assertIn("8 Go", component)

        def describe(key):
            if key == "A5":
                return "ram", 8, 1, []
            kind = "pc" if key.startswith("PF") else "assembly" if key in graph else "other"
            return kind, 0, 1, graph.get(key, [])

        for name in ("PF1", "PF2"):
            self.assertEqual(profile(name, describe), demonstration(name))

    def test_two_by_eight(self):
        self.assertEqual(assess(self.plan, [('B', 8), ('A', 8)], True)[:2], ('review', 0))

    def test_one_by_sixteen(self):
        self.assertEqual(assess(self.plan, [('A', 16), ('B', 0)], True)[:2], ('rework', 0))

    def test_missing(self):
        self.assertEqual(assess(self.plan, [('A', 8)], True)[:2], ('rework', -8))

    def test_oversized(self):
        self.assertEqual(assess(self.plan, [('A', 8), ('B', 16)], True)[:2], ('rework', 8))

    def test_unreadable(self):
        self.assertEqual(assess(self.plan, [('A', 8)], False)[:2], ('draft', None))
        self.assertEqual(assess(self.plan, [], True)[:2], ('draft', None))

    def test_multiset(self):
        self.assertEqual(assess({'4': 2, '8': 1}, [('C', 4), ('B', 8), ('A', 4)], True)[0], 'review')

    def test_bad_slots(self):
        for measurements in [[('DIMM1', 8), (' dimm1 ', 8)], [(' ', 8)], [('X', -1)]]:
            with self.assertRaises(ValueError):
                assess(self.plan, measurements, True)

    def test_subassembly_ratio(self):
        plan = {'P':('pc',0,1,[('B',2)]), 'B':('assembly',0,2,[('R',4)]), 'R':('ram',8,1,[])}
        self.assertEqual(profile('P',plan.get), {'8':4})

    def test_reject_invalid_graphs(self):
        for node in [('pc',0,1,[('P', 1)]), ('pc',0,1,[]), ('other',0,1,[]),
                     ('pc',0,0,[('R',1)]), ('pc',0,1,[('R',.5)]), ('pc',0,1,[('R',0)]),
                     ('pc',0,1,[('X',1)])]:
            graph = {'P':node, 'R':('ram',8,1,[]), 'X':('other',0,1,[])}
            with self.assertRaises(ValueError):
                profile('P',graph.__getitem__)


class TestPackage(unittest.TestCase):
    def test_declarations(self):
        manifest = ast.literal_eval((ADDON/'__manifest__.py').read_text(encoding='utf-8'))
        self.assertIn('mrp',manifest['depends'])
        ids = set()
        methods = {n.name for n in ast.walk(ast.parse(
            (ADDON/'models/control.py').read_text(encoding='utf-8'))) if isinstance(n,ast.FunctionDef)}
        for path in manifest['data']:
            p = ADDON/path
            self.assertTrue(p.is_file())
            if p.suffix == '.xml':
                tree=ET.parse(p)
                self.assertEqual(tree.getroot().tag, 'odoo')
                for n in tree.iter():
                    if n.get('id'):
                        self.assertNotIn(n.get('id'),ids)
                        ids.add(n.get('id'))
                    if n.tag == 'button' and n.get('type') == 'object':
                        self.assertIn(n.get('name'),methods)
        self.assertTrue({'controls','bon_ram','report_ram','group_technician','group_manager'} <= ids)

    def test_acl(self):
        with (ADDON/'security/ir.model.access.csv').open(encoding='utf-8') as f:
            a=list(csv.DictReader(f))
        self.assertEqual(len(a),10)
        self.assertTrue(all(row['group_id:id'] for row in a))
        for row in a:
            if row['group_id:id']=='group_viewer':
                self.assertEqual([row['perm_'+k] for k in ('read','write','create','unlink')],list("1000"))

    def test_sources_compile(self):
        for f in ADDON.rglob('*.py'):
            compile(f.read_text(encoding='utf-8'),str(f),'exec')
