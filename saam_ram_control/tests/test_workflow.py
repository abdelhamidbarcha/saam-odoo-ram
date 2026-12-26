from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase


class TestSaamRam(TransactionCase):
    def setUp(self):
        super().setUp()
        # Deux comptes standards de la base de test, sans changer leurs droits.
        self.root = self.env.ref("base.user_root")
        self.reviewer = self.env.ref("base.user_admin")
        self.card = self.env["saam.ram.control"].with_user(self.root).create({
            "name": "DEMO-PF2-01", "source": "PF2",
        })

    def add(self, slot, gb):
        return self.card.env["saam.ram.reading"].create({
            "control_id": self.card.id, "slot": slot, "capacity": gb,
        })

    def test_missing(self):
        self.add("A", 8)
        with self.assertRaises(ValidationError):
            self.card.action_submit()
        self.card.write({"complete": True})
        self.card.action_submit()
        self.assertEqual(self.card.state, "rework")
        self.assertEqual(self.card.difference, -8)
        with self.assertRaises(AccessError):
            self.card.action_print()

    def test_retry_and_approval(self):
        first = self.add("A", 16)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.assertEqual(self.card.state, "rework")
        self.assertEqual(self.card.difference, 0)
        self.card.action_retry()
        with self.assertRaises(AccessError):
            first.write({"capacity": 8})
        self.add("A", 8)
        self.add("B", 8)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.assertEqual(self.card.state, "review")
        self.assertEqual(len(self.card.reading_ids), 3)
        with self.assertRaises(AccessError):
            self.card.action_approve()
        with self.assertRaises(AccessError):
            self.card.write({"state": "approved"})
        self.card.with_user(self.reviewer).action_approve()
        self.assertEqual(self.card.state, "approved")
        action = self.card.action_print()
        self.assertEqual(action["type"], "ir.actions.report")
        self.assertEqual(action["report_name"], "saam_ram_control.bon_ram")
        self.assertEqual(action["report_type"], "qweb-pdf")
        self.assertEqual(action["context"]["active_ids"], self.card.ids)
        with self.assertRaises(AccessError):
            first.unlink()

    def test_return(self):
        self.add("DIMM1", 8)
        self.add("DIMM2", 8)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.card.with_user(self.reviewer).action_return()
        self.assertEqual(self.card.state, "rework")

    def test_bad_reference(self):
        with self.assertRaises(ValidationError):
            self.card.env["saam.ram.control"].create({"name": "PC-SANS-OF", "source": "mo"})

    def test_multilevel_bom(self):
        parts = self.env["saam.ram.part"]
        products = {}
        for code, kind in (("S1", "assembly"), ("PF2", "pc"), ("A5", "ram")):
            product = self.env["product.product"].create({"name": "TEST " + code, "type": "consu"})
            products[code] = product
            parts.create({"template_id": product.product_tmpl_id.id, "kind": kind,
                          "capacity": 8 if kind == "ram" else 0})

        def make_bom(code, children):
            return self.env["mrp.bom"].create({
                "product_tmpl_id": products[code].product_tmpl_id.id,
                "product_qty": 1, "uom_id": self.env.ref("uom.product_uom_unit").id,
                "type": "normal",
                "bom_line_ids": [(0, 0, {"product_id": products[key].id,
                                        "uom_id": products[key].uom_id.id,
                                        "product_qty": 1}) for key in children],
            })

        make_bom("S1", ["A5"])
        bom = make_bom("PF2", ["S1", "A5"])
        self.assertEqual(parts._profile_from_bom(products["PF2"], bom, self.env.company), {"8": 2})
        self.assertTrue({"uom_id", "qty_produced", "product_qty", "bom_id"} <=
                        set(self.env["mrp.production"]._fields))

    def test_shortage_then_excess(self):
        self.add("DIMM1", 8)
        self.add("DIMM2", 0)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.assertEqual((self.card.difference, self.card.state), (-8, "rework"))
        self.card.action_retry()
        self.add("DIMM1", 8)
        self.add("DIMM2", 16)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.assertEqual((self.card.detected_gb, self.card.difference), (24, 8))
        self.assertEqual(self.card.diagnosis, "Capacité excédentaire")
        self.assertEqual((self.card.attempt, len(self.card.reading_ids)), (2, 4))
        with self.assertRaises(AccessError):
            self.card.action_print()

    def test_certificate_html(self):
        self.add("ANCIEN-ESSAI", 16)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.card.action_retry()
        self.add("DIMM1", 8)
        self.add("DIMM2", 8)
        self.card.write({"complete": True})
        self.card.action_submit()
        self.card.with_user(self.reviewer).action_approve()
        body, fmt = self.env["ir.actions.report"]._render_qweb_html(
            "saam_ram_control.report_ram", self.card.ids)
        source = body.decode("utf-8") if isinstance(body, bytes) else str(body)
        self.assertEqual(fmt, "html")
        for part in ("SIMULATION", "DIMM1", "DIMM2", self.card.name):
            self.assertIn(part, source)
        self.assertNotIn("ANCIEN-ESSAI", source)
