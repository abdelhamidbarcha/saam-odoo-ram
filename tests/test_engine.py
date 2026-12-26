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

    def access_rows(self):
        with (ADDON/'security/ir.access.csv').open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, ["id", "name", "model_id", "group_id/id", "operation", "domain"])
            return list(reader)

    def test_odoo20_access(self):
        manifest = ast.literal_eval((ADDON/'__manifest__.py').read_text(encoding='utf-8'))
        self.assertIn('security/ir.access.csv', manifest['data'])
        self.assertFalse((ADDON/'security/ir.model.access.csv').exists())
        tree = ET.parse(ADDON/'security/groups.xml')
        self.assertFalse(tree.findall(".//record[@model='ir.rule']"))
        groups = {"saam_ram_control."+g.get("id") for g in tree.findall(".//record[@model='res.groups']")}
        all_rows = self.access_rows()
        self.assertEqual(len(set(row['id'] for row in all_rows)),13)
        permissions = [r for r in all_rows if r['group_id/id']]
        self.assertEqual(len(permissions),10)
        for r in permissions:
            self.assertIn(r['group_id/id'], groups | {'base.group_system'})
            self.assertEqual(r['domain'], '')
        rights = {(r['model_id'].split('.')[-1],r['group_id/id'].split('.')[-1]):r['operation'] for r in permissions}
        self.assertEqual(rights, {
            ('control','group_viewer'):'r',('control','group_technician'):'cru',
            ('control','group_manager'):'ru',('control','group_system'):'cru',
            ('reading','group_viewer'):'r',('reading','group_technician'):'crud',
            ('reading','group_system'):'crud',('part','group_viewer'):'r',
            ('part','group_manager'):'cru',('part','group_system'):'cru',
        })

    def test_global_restrictions(self):
        rows = [r for r in self.access_rows() if not r['group_id/id']]
        self.assertEqual(len(rows),3)
        self.assertTrue(all(r['operation'] == 'crud' for r in rows))
        self.assertEqual({r['model_id']:r['domain'] for r in rows}, {
            'saam.ram.control': "[('company_id', 'in', company_ids)]",
            'saam.ram.reading': "[('control_id.company_id', 'in', company_ids)]",
            'saam.ram.part': "['|', ('template_id.company_id', '=', False), ('template_id.company_id', 'in', company_ids)]",
        })

    def test_certificate(self):
        xml = ET.parse(ADDON/'report/certificate.xml')
        action = xml.find("./record[@id='report_ram']")
        self.assertEqual(action.get('model'), "ir.actions.report")
        fields = {field.get('name'):field.text for field in action.findall('field')}
        self.assertEqual(fields['model'], 'saam.ram.control')
        self.assertEqual(fields['report_type'], 'qweb-pdf')
        self.assertEqual(fields['report_name'], 'saam_ram_control.bon_ram')
        template = xml.find("./template[@id='bon_ram']")
        self.assertIn("SIMULATION", "".join(template.itertext()))
        self.assertIsNotNone(template.find(".//tr[@t-if='line.attempt == o.attempt']"))

    def test_sources_compile(self):
        for f in ADDON.rglob('*.py'):
            compile(f.read_text(encoding='utf-8'),str(f),'exec')

    def test_style_and_filters(self):
        manifest = ast.literal_eval((ADDON/'__manifest__.py').read_text(encoding='utf-8'))
        for ref in manifest["assets"]["web.assets_backend"]:
            content = (ADDON.parent/ref).read_text(encoding='utf-8')
            self.assertIn('.saam_ram_form .saam_stats', content)
            self.assertEqual(content.count('{'),content.count('}'))
        views = ET.parse(ADDON/'views/control.xml')
        filters = {f.get("name") for f in views.findall(".//filter")}
        self.assertTrue({'workorders', 'exercises', 'rework', 'draft', 'approved', 'review'} <= filters)
        self.assertIsNotNone(views.find(".//form[@class='saam_ram_form']"))
        self.assertIn("saam_readings", [e.get("class") for e in views.findall('.//div')])

    def test_layout(self):
        report = ET.parse(ADDON/'report/certificate.xml')
        paper = report.find("./record[@id='paper_ram']")
        self.assertEqual(paper.find("./field[@name='format']").text, 'A4')
        self.assertEqual(report.find("./record[@id='report_ram']/field[@name='paperformat_id']").get("ref"), 'paper_ram')
        fields = {f.get("t-field") for f in report.findall(".//*[@t-field]")}
        self.assertTrue({"o.reviewer_id.name", "o.approved_at", "o.technician_id.name",
                         "o.production_id.name", "o.expected_label", "o.detected_gb",
                         "o.expected_gb", "o.difference", "o.name", "line.slot", "line.capacity"} <= fields)
        self.assertEqual(report.find(".//div[@t-if]").get("t-if"), "o.source != 'mo'")
