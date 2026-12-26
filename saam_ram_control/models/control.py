from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

from ..engine import assess, demonstration, label, profile, slot_name, total


def require_role(env, role):
    user = env.user
    if not (env.su or user.has_group("base.group_system") or
            user.has_group("saam_ram_control.group_" + role)):
        raise AccessError("Votre rôle ne permet pas cette opération.")


class RamPart(models.Model):
    _name = "saam.ram.part"
    _description = "Rôle du produit dans le contrôle RAM"
    _rec_name = "template_id"

    template_id = fields.Many2one("product.template", string="Article", required=True, ondelete="cascade")
    kind = fields.Selection([("pc", "PC fini"), ("assembly", "Sous-assemblage"),
                             ("ram", "Barrette RAM"), ("other", "Autre composant")],
                            string="Rôle", required=True)
    capacity = fields.Integer(string="Go par barrette")
    _one_part = models.Constraint("UNIQUE(template_id)", "Cet article est déjà classé.")
    _valid_size = models.Constraint(
        "CHECK ((kind='ram' AND COALESCE(capacity,0)>0) OR (kind!='ram' AND COALESCE(capacity,0)=0))",
        "Indiquer une capacité positive pour la RAM et zéro pour les autres articles.")

    @api.onchange("kind")
    def _onchange_kind(self):
        if self.kind != "ram":
            self.capacity = 0

    @api.model
    def _expected(self, mo):
        mo.ensure_one()
        mo.check_access("read")
        unit = self.env.ref("uom.product_uom_unit")
        if mo.company_id != self.env.company or mo.state != "done" or not mo.bom_id:
            raise ValidationError("Choisir un ordre terminé de la société active avec nomenclature.")
        if mo.uom_id != unit or mo.product_qty != 1 or mo.qty_produced != 1:
            raise ValidationError("Ce contrôle exige un ordre terminé pour un seul PC.")
        return self._profile_from_bom(mo.product_id, mo.bom_id, mo.company_id)

    @api.model
    def _profile_from_bom(self, finished, root_bom, company):
        unit = self.env.ref("uom.product_uom_unit")
        root = finished.id
        cache = {}

        def describe(pid):
            if pid in cache:
                return cache[pid]
            product = self.env["product.product"].browse(pid)
            part = self.search([("template_id", "=", product.product_tmpl_id.id)], limit=1)
            if not part:
                raise ValidationError(f"Classer d’abord {product.display_name} dans Articles RAM.")
            lines, output = [], 1
            if part.kind in ("pc", "assembly"):
                if pid == root:
                    bom = root_bom
                else:
                    bom = self.env["mrp.bom"].search([
                        ("product_tmpl_id", "=", product.product_tmpl_id.id),
                        ("company_id", "in", [False, company.id]),
                        ("product_id", "in", [False, product.id]),
                    ], limit=2)
                if len(bom) != 1:
                    raise ValidationError(f"Nomenclature absente ou ambiguë pour {product.display_name}.")
                if (not bom.active or bom.type != "normal" or bom.uom_id != unit
                        or bom.product_tmpl_id != product.product_tmpl_id
                        or (bom.product_id and bom.product_id != product)):
                    raise ValidationError("Vérifier le produit, le type et l’unité de la nomenclature.")
                output = bom.product_qty
                for row in bom.bom_line_ids:
                    if row.uom_id != unit or row.bom_product_template_attribute_value_ids:
                        raise ValidationError("Version limitée aux unités simples sans lignes conditionnelles.")
                    lines.append((row.product_id.id, row.product_qty))
            cache[pid] = (part.kind, part.capacity, output, lines)
            return cache[pid]

        try:
            return profile(root, describe)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc


class RamControl(models.Model):
    _name = "saam.ram.control"
    _description = "Contrôle de la mémoire RAM"
    _order = "id desc"
    _check_company_auto = True

    name = fields.Char(string="Référence PC", required=True, copy=False)
    company_id = fields.Many2one("res.company", default=lambda s: s.env.company, required=True, readonly=True)
    source = fields.Selection([("mo", "Ordre de fabrication"), ("PF1", "Exercice PF1"),
                               ("PF2", "Exercice PF2")], default="mo", required=True, string="Source")
    production_id = fields.Many2one("mrp.production", string="Ordre de fabrication", copy=False,
                                    check_company=True, ondelete="restrict")
    product_id = fields.Many2one("product.product", string="PC", readonly=True, ondelete="restrict")
    technician_id = fields.Many2one("res.users", string="Technicien", readonly=True, required=True,
                                    default=lambda s: s.env.user, ondelete="restrict")
    reviewer_id = fields.Many2one("res.users", string="Validé par", readonly=True, ondelete="restrict")
    approved_at = fields.Datetime(string="Validé le", readonly=True)
    state = fields.Selection([("draft", "Brouillon"), ("rework", "À reprendre"),
                              ("review", "À valider"), ("approved", "Validé")],
                             default="draft", required=True, readonly=True, string="État")
    attempt = fields.Integer(string="Tentative", default=1, readonly=True, required=True)
    complete = fields.Boolean(string="Relevé complet pour cette tentative")
    expected = fields.Json(readonly=True, copy=False)
    expected_label = fields.Char(string="Répartition prévue", compute="_compute_summary")
    expected_gb = fields.Integer(string="Prévus (Go)", compute="_compute_summary")
    detected_gb = fields.Integer(string="Détectés (Go)", compute="_compute_summary")
    difference = fields.Integer(string="Écart (Go)", compute="_compute_summary")
    diagnosis = fields.Char(string="Diagnostic", compute="_compute_summary")
    reading_ids = fields.One2many("saam.ram.reading", "control_id", string="Mesures", copy=False)
    _unique_mo = models.Constraint("UNIQUE(production_id)", "Un contrôle existe déjà pour cet ordre.")
    _unique_name = models.Constraint("UNIQUE(company_id,name)", "Référence PC déjà utilisée dans cette société.")

    @api.onchange("source")
    def _onchange_source(self):
        if self.source != "mo":
            self.production_id = False

    def _current(self):
        return self.reading_ids.filtered(lambda line: line.attempt == self.attempt)

    def _result(self):
        try:
            return assess(self.expected or {}, [(x.slot, x.capacity) for x in self._current() if x.slot],
                          self.complete)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @api.depends("expected", "complete", "attempt", "reading_ids.slot",
                 "reading_ids.capacity", "reading_ids.attempt")
    def _compute_summary(self):
        for rec in self:
            rec.expected_label = label(rec.expected) if rec.expected else "Après enregistrement"
            rec.expected_gb = total(rec.expected or {})
            rec.detected_gb = sum(rec._current().mapped("capacity"))
            _, diff, diagnostic = rec._result()
            rec.difference = diff or 0
            rec.diagnosis = diagnostic

    @api.model_create_multi
    def create(self, vals_list):
        require_role(self.env, "technician")
        cleaned = []
        for vals in vals_list:
            name = (vals.get("name") or "").strip().upper()
            if not name:
                raise ValidationError("Saisir la référence interne du PC.")
            source = vals.get("source", "mo")
            if source not in ("mo", "PF1", "PF2"):
                raise ValidationError("Source inconnue.")
            mo = self.env["mrp.production"].browse(vals.get("production_id") or []).exists()
            if source == "mo" and len(mo) != 1:
                raise ValidationError("Sélectionner un ordre de fabrication terminé.")
            if source != "mo" and mo:
                raise ValidationError("Retirer l’ordre pour créer un exercice.")
            expected = self.env["saam.ram.part"]._expected(mo) if mo else demonstration(source)
            cleaned.append(dict(name=name, source=source, production_id=mo.id if mo else False,
                                company_id=self.env.company.id, technician_id=self.env.uid,
                                product_id=mo.product_id.id if mo else False, expected=expected,
                                state="draft", attempt=1, complete=False, reading_ids=[],
                                reviewer_id=False, approved_at=False))
        return super().create(cleaned)

    def _lock(self):
        self.ensure_one()
        self.check_access("write")
        self.env.cr.execute("SELECT id FROM saam_ram_control WHERE id = %s FOR UPDATE", (self.id,))
        self.invalidate_recordset(["state", "attempt", "reading_ids", "complete"])

    def _editable(self):
        require_role(self.env, "technician")
        self._lock()
        if self.technician_id != self.env.user or self.state != "draft":
            raise AccessError("Seul le technicien auteur peut modifier son brouillon.")

    def write(self, vals):
        if set(vals) - {"reading_ids", "complete"}:
            raise AccessError("Utiliser les boutons du contrôle pour changer son état.")
        for rec in self:
            rec._editable()
        for cmd in vals.get("reading_ids", []):
            if cmd[0] not in (0, 1, 2) or (cmd[0] and cmd[1] not in self._current().ids):
                raise AccessError("Seules les lignes de la tentative en cours sont modifiables.")
        return super().write(vals)

    def action_submit(self):
        self._editable()
        state, _, _ = self._result()
        if state == "draft":
            raise ValidationError("Renseigner les emplacements et cocher Relevé complet.")
        return super().write({"state": state})

    def action_retry(self):
        self._lock()
        if self.state != "rework" or self.technician_id != self.env.user:
            raise AccessError("Reprise réservée à l’auteur d’un contrôle à reprendre.")
        require_role(self.env, "technician")
        return super().write({"attempt": self.attempt + 1, "complete": False, "state": "draft"})

    def _review(self):
        require_role(self.env, "manager")
        self._lock()
        if self.env.user == self.technician_id:
            raise AccessError("Le responsable doit être différent du technicien.")
        if self.state != "review":
            raise ValidationError("Seul un dossier à valider peut être examiné.")

    def action_return(self):
        self._review()
        return super().write({"state": "rework"})

    def action_approve(self):
        self._review()
        if self._result()[0] != "review":
            raise ValidationError("Le relevé ne correspond pas au profil prévu.")
        return super().write({"state": "approved", "reviewer_id": self.env.uid,
                              "approved_at": fields.Datetime.now()})

    def _allow_print(self):
        self.check_access("read")
        if not self or any(r.state != "approved" or r._result()[0] != "review" for r in self):
            raise AccessError("Aucun bon avant validation indépendante.")

    def action_print(self):
        self.ensure_one()
        self._allow_print()
        # Imprimer ce bon interne même si la société n’a pas encore choisi
        # de mise en page. Le contrôle des droits et du visa reste obligatoire.
        return self.env.ref("saam_ram_control.report_ram").report_action(self, config=False)


class RamReading(models.Model):
    _name = "saam.ram.reading"
    _description = "Relevé RAM par emplacement"
    _rec_name = "slot"
    _order = "attempt desc, slot"

    control_id = fields.Many2one("saam.ram.control", required=True, ondelete="cascade", index=True)
    attempt = fields.Integer(string="Essai", required=True, readonly=True, default=1)
    slot = fields.Char(required=True, string="Emplacement")
    capacity = fields.Integer(required=True, string="Capacité détectée (Go)")
    _unique_slot = models.Constraint("UNIQUE(control_id,attempt,slot)", "Emplacement déjà relevé pour cet essai.")
    _valid_capacity = models.Constraint("CHECK(capacity>=0)", "La capacité doit être positive ou nulle.")

    @api.model
    def _slot(self, value):
        try:
            return slot_name(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @api.model_create_multi
    def create(self, vals_list):
        cleaned = []
        for vals in vals_list:
            parent = self.env["saam.ram.control"].browse(vals.get("control_id") or [])
            if len(parent) != 1:
                raise ValidationError("Enregistrer le contrôle avant les mesures.")
            parent._editable()
            cleaned.append(dict(control_id=parent.id, slot=self._slot(vals.get("slot")),
                                capacity=vals.get("capacity", 0), attempt=parent.attempt))
        return super().create(cleaned)

    def _check_edit(self):
        for rec in self:
            rec.control_id._editable()
            if rec.attempt != rec.control_id.attempt:
                raise AccessError("Les anciennes tentatives sont conservées.")

    def write(self, vals):
        self._check_edit()
        if set(vals) - {"slot", "capacity"}:
            raise AccessError("La ligne doit rester sur le même contrôle et le même essai.")
        if "slot" in vals:
            vals = dict(vals, slot=self._slot(vals["slot"]))
        return super().write(vals)

    def unlink(self):
        self._check_edit()
        return super().unlink()


class ReportControl(models.AbstractModel):
    _name = "report.saam_ram_control.bon_ram"
    _description = "Bon de conformité RAM"

    @api.model
    def _get_report_values(self, docids, data=None):
        records = self.env["saam.ram.control"].browse(docids)
        records._allow_print()
        return {"doc_ids": records.ids, "doc_model": records._name, "docs": records}
