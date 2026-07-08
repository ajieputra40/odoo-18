from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

_OPEX_ACTIVITY_SELECTION = [
    ("pm", "PM"),
    ("cm", "CM"),
    ("survey", "Survey"),
    ("meeting", "Meeting"),
    ("training", "Training"),
    ("other", "Other"),
]

_REQUEST_TYPE_SELECTION = [
    ("cash_request", "Cash"),
    ("special_request", "Request Khusus"),
    ("security_tips_request", "Tips Security"),
    ("casual_wages_request", "Upah Casual / Man Power"),
    ("material_rectification_request", "Perbaikan Material"),
    ("fuel_vehicle_request", "BBM Kendaraan"),
    ("fuel_genset_request", "BBM Genset"),
    ("toll_parking_request", "Tol / Parkir"),
    ("photocopy_printing_request", "Fotocopy / Printing"),
    ("police_report_request", "Laporan Polisi"),
    ("tools_rent_request", "Sewa Tools"),
    ("transport_request", "Transport"),
    ("courier_request", "Courier"),
]

_FUEL_REQUEST_TYPES = {"fuel_vehicle_request", "fuel_genset_request"}

_EVIDENCE_TEMPLATE = {
    "cash_request": [
        ("bukti_kwitansi", "Bukti / Kwitansi"),
        ("foto_kegiatan", "Foto Kegiatan"),
    ],
    "special_request": [
        ("bukti_kwitansi", "Bukti / Kwitansi"),
        ("foto_kegiatan", "Foto Kegiatan"),
    ],
    "security_tips_request": [
        ("foto_jabat_tangan", "Foto Jabat Tangan"),
        ("bukti_kwitansi", "Bill / Kwitansi"),
        ("foto_ktp_security", "Foto KTP Security"),
    ],
    "casual_wages_request": [
        ("bukti_bill", "Bill / Kwitansi"),
        ("foto_ktp", "Foto KTP"),
        ("foto_aktivitas", "Foto Aktivitas Man Power"),
    ],
    "material_rectification_request": [
        ("bukti_bill", "Bill / Kwitansi"),
        ("foto_objek", "Foto Objek Material"),
    ],
    "fuel_vehicle_request": [
        ("odometer_sebelum", "Foto Odometer Sebelum"),
        ("odometer_sesudah", "Foto Odometer Sesudah"),
        ("foto_mobil", "Foto Mobil"),
        ("foto_spbu", "Foto SPBU"),
    ],
    "fuel_genset_request": [
        ("foto_dispenser", "Foto Dispenser"),
        ("foto_genset", "Foto Genset"),
        ("bukti_struk", "Bill / Struk"),
    ],
    "toll_parking_request": [
        ("bukti_bill", "Bill / Struk Tol/Parkir"),
    ],
    "photocopy_printing_request": [
        ("bukti_bill", "Bill / Struk"),
        ("foto_toko", "Foto Toko"),
    ],
    "police_report_request": [
        ("bukti_kwitansi", "Bill / Kwitansi"),
        ("dokumen_bap", "Dokumen BAP"),
        ("foto_kantor_polisi", "Foto Field Team di Kantor Polisi"),
    ],
    "tools_rent_request": [
        ("bukti_bill", "Bill / Kwitansi"),
        ("foto_objek", "Foto Objek Sewa"),
    ],
    "transport_request": [
        ("bukti_kwitansi", "Bill / Kwitansi"),
        ("foto_field_team", "Foto Field Team"),
    ],
    "courier_request": [
        ("bukti_kwitansi", "Bill / Kwitansi"),
        ("foto_kendaraan", "Foto Transportasi / Kendaraan"),
    ],
}


class AventisOpexRequest(models.Model):
    _name = "aventis.opex.request"
    _description = "Aventis E-OPEX Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    @api.model
    def _default_requester_employee(self):
        return self.env.user.employee_id

    name = fields.Char(default="New", readonly=True, copy=False, tracking=True)
    requester_user_id = fields.Many2one(
        "res.users",
        string="User Peminta",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
        readonly=True,
    )
    requester_employee_id = fields.Many2one(
        "hr.employee",
        string="Karyawan Peminta",
        tracking=True,
        readonly=True,
        default=_default_requester_employee,
    )
    pm_id = fields.Many2one("project.master", string="Project", required=True, tracking=True)
    project_code = fields.Char(related="pm_id.project_code", string="Kode Project", store=True, readonly=True, tracking=True)
    project_name = fields.Char(related="pm_id.project_name", string="Nama Project", store=True, readonly=True, tracking=True)
    request_type = fields.Selection(_REQUEST_TYPE_SELECTION, string="Jenis Request", required=True, tracking=True)
    request_type_label = fields.Char(string="Jenis Request", compute="_compute_selection_labels", store=False)
    request_amount = fields.Float(string="Nilai Request", required=True, tracking=True)
    activity = fields.Selection(
        _OPEX_ACTIVITY_SELECTION,
        related="pm_id.opex_activity",
        string="Aktivitas",
        store=True,
        readonly=True,
        tracking=True,
    )
    activity_label = fields.Char(string="Aktivitas", compute="_compute_selection_labels", store=False)
    period_start = fields.Date(string="Periode Mulai", tracking=True)
    period_end = fields.Date(string="Periode Selesai", tracking=True)
    vehicle_id = fields.Many2one(
        "vehicle.data",
        string="Kendaraan",
        required=True,
        tracking=True,
        domain="[('employee_id', '=', requester_employee_id)]",
    )
    police_number = fields.Char(related="vehicle_id.plat_no", string="Nomor Polisi", store=True, readonly=True)
    vehicle_last_kilometer = fields.Float(
        related="vehicle_id.last_kilometer",
        string="KM Terakhir Master",
        store=True,
        readonly=True,
    )
    request_description = fields.Text(string="Deskripsi Request", required=True, tracking=True)

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Diajukan"),
            ("l1_approved", "Disetujui L1"),
            ("approved", "Disetujui"),
            ("rejected", "Ditolak"),
            ("settlement_submitted", "Settlement Diajukan"),
            ("settlement_returned", "Settlement Dikembalikan"),
            ("completed", "Selesai"),
        ],
        string="Status",
        default="draft",
        tracking=True,
    )
    state_label = fields.Char(string="Status", compute="_compute_selection_labels", store=False)

    l1_approved_by = fields.Many2one("res.users", string="Approved L1 Oleh", readonly=True, tracking=True)
    l1_approved_date = fields.Datetime(string="Tanggal Approve L1", readonly=True, tracking=True)
    l2_approved_by = fields.Many2one("res.users", string="Approved L2 Oleh", readonly=True, tracking=True)
    l2_approved_date = fields.Datetime(string="Tanggal Approve L2", readonly=True, tracking=True)
    reviewed_by = fields.Many2one("res.users", string="Direview Oleh", readonly=True, tracking=True)
    reviewed_date = fields.Datetime(string="Tanggal Review", readonly=True, tracking=True)
    admin_note = fields.Text(string="Catatan Admin", tracking=True)
    rejection_reason = fields.Text(string="Alasan Reject", tracking=True)
    settlement_review_note = fields.Text(string="Catatan Review Settlement", tracking=True)
    transfer_evidence_attachment_ids = fields.Many2many(
        "ir.attachment",
        "aventis_opex_transfer_attachment_rel",
        "request_id",
        "attachment_id",
        string="Bukti Transfer",
    )

    request_submit_latitude = fields.Float(string="Latitude Submit Request", digits=(16, 6), readonly=True, tracking=True)
    request_submit_longitude = fields.Float(string="Longitude Submit Request", digits=(16, 6), readonly=True, tracking=True)
    settlement_submit_latitude = fields.Float(string="Latitude Submit Settlement", digits=(16, 6), readonly=True, tracking=True)
    settlement_submit_longitude = fields.Float(string="Longitude Submit Settlement", digits=(16, 6), readonly=True, tracking=True)

    settlement_line_ids = fields.One2many("aventis.opex.settlement.line", "request_id", string="Detail Settlement Site")
    settlement_evidence_line_ids = fields.One2many(
        "aventis.opex.evidence.line",
        "request_id",
        string="Bukti Settlement",
        copy=False,
    )
    kilometer_before = fields.Float(string="KM Awal", tracking=True)
    kilometer_after = fields.Float(string="KM Akhir", tracking=True)
    settlement_note = fields.Text(string="Catatan Settlement", tracking=True)
    settlement_submitted_date = fields.Datetime(string="Tanggal Submit Settlement", readonly=True, tracking=True)

    total_site_count = fields.Integer(string="Total Site", compute="_compute_settlement_summary", store=True)
    total_settlement_lines = fields.Integer(string="Total Baris Settlement", compute="_compute_settlement_summary", store=True)
    total_evidence_count = fields.Integer(string="Total Bukti", compute="_compute_settlement_summary", store=True)
    current_balance_amount = fields.Float(string="Saldo Berjalan", compute="_compute_dashboard_amounts")
    total_fuel_amount = fields.Float(string="Total Fuel", compute="_compute_dashboard_amounts")

    _sql_constraints = [
        ("aventis_opex_request_name_uniq", "unique(name)", "Request number must be unique."),
    ]

    @api.depends("settlement_line_ids", "settlement_evidence_line_ids")
    def _compute_settlement_summary(self):
        for rec in self:
            rec.total_settlement_lines = len(rec.settlement_line_ids)
            rec.total_site_count = len(rec.settlement_line_ids.filtered(lambda x: x.site_id))
            rec.total_evidence_count = len(rec.settlement_evidence_line_ids)

    def _get_selection_label(self, field_name, value):
        field = self._fields[field_name]
        selection = field._description_selection(self.env)
        selection = dict(selection or [])
        return selection.get(value, value or False)

    @api.depends("request_type", "activity", "state")
    def _compute_selection_labels(self):
        for rec in self:
            rec.request_type_label = rec._get_selection_label("request_type", rec.request_type)
            rec.activity_label = rec._get_selection_label("activity", rec.activity)
            rec.state_label = rec._get_selection_label("state", rec.state)

    @api.depends("request_amount", "request_type", "state")
    def _compute_dashboard_amounts(self):
        for rec in self:
            rec.current_balance_amount = rec.request_amount if rec.state in ("approved", "settlement_returned") else 0.0
            rec.total_fuel_amount = rec.request_amount if rec.request_type in _FUEL_REQUEST_TYPES and rec.state in ("approved", "settlement_submitted", "completed", "settlement_returned") else 0.0

    @api.onchange("requester_user_id")
    def _onchange_requester_user(self):
        for rec in self:
            rec._sync_requester_defaults()

    @api.onchange("request_type")
    def _onchange_request_type(self):
        for rec in self:
            rec._apply_evidence_template()

    @api.onchange("vehicle_id")
    def _onchange_vehicle_id(self):
        for rec in self:
            if rec.vehicle_id:
                rec.kilometer_before = rec.vehicle_id.last_kilometer or 0.0
                if not rec.kilometer_after or rec.kilometer_after < rec.kilometer_before:
                    rec.kilometer_after = rec.kilometer_before

    def _sync_requester_defaults(self):
        for rec in self:
            employee = rec.requester_user_id.employee_id
            rec.requester_employee_id = employee
            rec.pm_id = employee.project_id if employee else False

    def _prepare_evidence_commands(self):
        self.ensure_one()
        commands = [(5, 0, 0)]
        for sequence, (evidence_code, label) in enumerate(_EVIDENCE_TEMPLATE.get(self.request_type, []), start=1):
            commands.append((0, 0, {
                "sequence": sequence,
                "evidence_code": evidence_code,
                "evidence_label": label,
            }))
        return commands

    def _apply_evidence_template(self):
        for rec in self:
            rec.settlement_evidence_line_ids = rec._prepare_evidence_commands()

    def _refresh_evidence_template(self):
        for rec in self:
            rec.settlement_evidence_line_ids.unlink()
            rec.write({"settlement_evidence_line_ids": rec._prepare_evidence_commands()})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("aventis.opex.request") or "New"
            if vals.get("requester_user_id") and not vals.get("requester_employee_id"):
                employee = self.env["hr.employee"].search([("user_id", "=", vals["requester_user_id"])], limit=1)
                vals["requester_employee_id"] = employee.id
                if employee and employee.project_id and not vals.get("pm_id"):
                    vals["pm_id"] = employee.project_id.id
            if vals.get("vehicle_id") and "kilometer_before" not in vals:
                vehicle = self.env["vehicle.data"].browse(vals["vehicle_id"])
                vals["kilometer_before"] = vehicle.last_kilometer or 0.0
                vals.setdefault("kilometer_after", vals["kilometer_before"])
            request_type = vals.get("request_type")
            if request_type and not vals.get("settlement_evidence_line_ids"):
                vals["settlement_evidence_line_ids"] = [
                    (0, 0, {
                        "sequence": sequence,
                        "evidence_code": evidence_code,
                        "evidence_label": label,
                    })
                    for sequence, (evidence_code, label) in enumerate(_EVIDENCE_TEMPLATE.get(request_type, []), start=1)
                ]
        return super().create(vals_list)

    def write(self, vals):
        old_states = {rec.id: rec.state for rec in self}
        request_type_changed = "request_type" in vals
        if vals.get("vehicle_id") and "kilometer_before" not in vals:
            vehicle = self.env["vehicle.data"].browse(vals["vehicle_id"])
            vals["kilometer_before"] = vehicle.last_kilometer or 0.0
            vals.setdefault("kilometer_after", vals["kilometer_before"])
        result = super().write(vals)
        if request_type_changed:
            for rec in self.filtered(lambda r: r.state == "draft"):
                rec._refresh_evidence_template()
        for rec in self:
            old_state = old_states.get(rec.id)
            if vals.get("state") and old_state != rec.state:
                rec._notify_state_change(old_state)
        return result

    @api.constrains("request_amount")
    def _check_request_amount(self):
        for rec in self:
            if rec.request_amount <= 0:
                raise ValidationError(_("Nilai request harus lebih besar dari nol."))

    @api.constrains("period_start", "period_end")
    def _check_period_range(self):
        for rec in self:
            if rec.period_start and rec.period_end and rec.period_end < rec.period_start:
                raise ValidationError(_("Periode selesai harus lebih besar atau sama dengan periode mulai."))

    @api.constrains("kilometer_before", "kilometer_after")
    def _check_kilometer(self):
        for rec in self:
            if rec.kilometer_before and rec.kilometer_after and rec.kilometer_after < rec.kilometer_before:
                raise ValidationError(_("KM akhir harus lebih besar atau sama dengan KM awal."))

    @api.constrains("requester_employee_id", "pm_id")
    def _check_project_matches_employee(self):
        for rec in self:
            employee = rec.requester_employee_id
            if not employee:
                continue
            if not employee.project_id:
                raise ValidationError(_("Karyawan peminta belum memiliki project."))
            if employee.project_id != rec.pm_id:
                raise ValidationError(_("Project harus sama dengan project milik karyawan peminta."))

    @api.constrains("requester_employee_id", "vehicle_id")
    def _check_vehicle_owner(self):
        for rec in self:
            if rec.vehicle_id and rec.requester_employee_id and rec.vehicle_id.employee_id != rec.requester_employee_id:
                raise ValidationError(_("Kendaraan yang dipilih bukan milik karyawan peminta."))

    def _ensure_requester_context(self):
        for rec in self:
            if not rec.requester_employee_id:
                raise UserError(_("Karyawan peminta wajib terisi."))
            if not rec.requester_employee_id.project_id:
                raise UserError(_("Karyawan peminta wajib memiliki project sebelum membuat request OPEX."))
            if not rec.vehicle_id:
                raise UserError(_("Kendaraan wajib dipilih dari master data kendaraan."))
            if rec.vehicle_id.employee_id != rec.requester_employee_id:
                raise UserError(_("Kendaraan yang dipilih tidak terdaftar pada karyawan ini."))

    def _notify_admin_action_required(self, summary):
        recipients = (
            self.env.ref("aventis_e_opex.group_aventis_e_opex_admin").users
            | self.env.ref("aventis_e_opex.group_aventis_e_opex_l2").users
        )
        for rec in self:
            rec.message_post(
                body=summary,
                partner_ids=recipients.mapped("partner_id").ids,
            )

    def _notify_field_team_update(self, message):
        for rec in self:
            partner = rec.requester_user_id.partner_id
            rec.message_post(body=message, partner_ids=partner.ids)

    def _notify_state_change(self, old_state):
        self.ensure_one()
        if self.state in ("approved", "rejected", "settlement_returned", "completed"):
            self._notify_field_team_update(
                _("Aventis E-OPEX request %s changed from %s to %s.") % (
                    self.name,
                    dict(self._fields["state"].selection).get(old_state, old_state or "-"),
                    dict(self._fields["state"].selection).get(self.state, self.state),
                )
            )

    @api.model
    def get_menu_badges(self):
        user = self.env.user
        counts = {}
        if user.has_group("aventis_e_opex.group_aventis_e_opex_admin"):
            counts["aventis_e_opex.menu_aventis_e_opex_admin_root"] = self.search_count([
                ("state", "in", ["submitted", "settlement_submitted"]),
            ])
        if user.has_group("aventis_e_opex.group_aventis_e_opex_l2"):
            counts["aventis_e_opex.menu_aventis_e_opex_admin_root"] = counts.get(
                "aventis_e_opex.menu_aventis_e_opex_admin_root", 0
            ) + self.search_count([
                ("state", "=", "l1_approved"),
                ("request_type", "=", "special_request"),
            ])
        if user.has_group("aventis_e_opex.group_aventis_e_opex_field_team"):
            counts["aventis_e_opex.menu_aventis_e_opex_field_root"] = self.search_count([
                ("requester_user_id", "=", user.id),
                ("state", "in", ["approved", "rejected", "settlement_returned", "completed"]),
            ])
        return counts

    def _submit_request_core(self):
        for rec in self:
            rec._ensure_requester_context()
            if not rec.activity or not rec.period_start or not rec.period_end or not rec.request_description:
                raise UserError(_("Aktivitas, periode mulai, periode selesai, dan deskripsi request wajib diisi."))
            rec.state = "submitted"
            rec._notify_admin_action_required(_("New Aventis E-OPEX request submitted: %s") % rec.name)
        return True

    def action_capture_request_location(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "aventis_e_opex_capture_geolocation",
            "params": {
                "model": self._name,
                "res_id": self.id,
                "latitude_field": "request_submit_latitude",
                "longitude_field": "request_submit_longitude",
                "label": _("lokasi submit request"),
                "next_method": "action_submit_request",
            },
        }

    def action_submit_request(self):
        return self._submit_request_core()

    def action_l1_approve(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError(_("Hanya request berstatus Submitted yang bisa di-approve L1."))
            if not rec.transfer_evidence_attachment_ids:
                raise UserError(_("Sebelum approve, admin wajib upload bukti transfer uang."))
            vals = {
                "l1_approved_by": self.env.user.id,
                "l1_approved_date": fields.Datetime.now(),
            }
            vals["state"] = "l1_approved" if rec.request_type == "special_request" else "approved"
            rec.write(vals)
        return True

    def action_l2_approve(self):
        for rec in self:
            if rec.state != "l1_approved" or rec.request_type != "special_request":
                raise UserError(_("Hanya special request yang sudah L1 Approved yang bisa di-approve L2."))
            rec.write({
                "state": "approved",
                "l2_approved_by": self.env.user.id,
                "l2_approved_date": fields.Datetime.now(),
            })
        return True

    def action_reject(self):
        for rec in self:
            if rec.state not in ("submitted", "l1_approved", "settlement_submitted"):
                raise UserError(_("Hanya request approval aktif yang bisa di-reject atau dikembalikan."))
            new_state = "settlement_returned" if rec.state == "settlement_submitted" else "rejected"
            rec.write({
                "state": new_state,
                "reviewed_by": self.env.user.id,
                "reviewed_date": fields.Datetime.now(),
            })
        return True

    def _validate_settlement_evidences(self):
        for rec in self:
            if not rec.settlement_evidence_line_ids:
                raise UserError(_("Bukti settlement belum tersedia."))
            rec.settlement_evidence_line_ids._validate_before_submit()

    def _submit_settlement_core(self):
        for rec in self:
            if rec.state not in ("approved", "settlement_returned"):
                raise UserError(_("Settlement hanya bisa dikirim setelah request di-approve atau dikembalikan."))
            if not rec.settlement_line_ids:
                raise UserError(_("Tambahkan minimal satu baris site / TT-WO pada settlement."))
            rec._validate_settlement_evidences()
            if rec.kilometer_after < rec.kilometer_before:
                raise UserError(_("KM akhir harus lebih besar atau sama dengan KM awal."))
            rec.settlement_line_ids._validate_before_submit()
            rec.write({
                "state": "settlement_submitted",
                "settlement_submitted_date": fields.Datetime.now(),
            })
            rec._notify_admin_action_required(_("Settlement submitted for Aventis E-OPEX request: %s") % rec.name)
        return True

    def action_capture_settlement_location(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "aventis_e_opex_capture_geolocation",
            "params": {
                "model": self._name,
                "res_id": self.id,
                "latitude_field": "settlement_submit_latitude",
                "longitude_field": "settlement_submit_longitude",
                "label": _("lokasi submit settlement"),
                "next_method": "action_submit_settlement",
            },
        }

    def action_submit_settlement(self):
        return self._submit_settlement_core()

    def action_admin_complete(self):
        for rec in self:
            if rec.state != "settlement_submitted":
                raise UserError(_("Hanya request settlement submitted yang bisa diselesaikan."))
            rec.write({
                "state": "completed",
                "reviewed_by": self.env.user.id,
                "reviewed_date": fields.Datetime.now(),
            })
            if rec.vehicle_id and rec.kilometer_after:
                rec.vehicle_id.last_kilometer = rec.kilometer_after
        return True


class AventisOpexSettlementLine(models.Model):
    _name = "aventis.opex.settlement.line"
    _description = "Aventis E-OPEX Settlement Line"
    _order = "id desc"

    request_id = fields.Many2one("aventis.opex.request", required=True, ondelete="cascade")
    site_id = fields.Many2one("aventis.opex.site", string="Site", required=True, domain=[("active", "=", True)])
    tt_wo = fields.Char(string="TT / WO", required=True)
    note = fields.Text(string="Catatan")

    def _validate_before_submit(self):
        for rec in self:
            if not rec.site_id:
                raise UserError(_("Site wajib diisi pada seluruh baris settlement."))
            if not rec.tt_wo:
                raise UserError(_("TT / WO wajib diisi pada seluruh baris settlement."))


class AventisOpexEvidenceLine(models.Model):
    _name = "aventis.opex.evidence.line"
    _description = "Aventis E-OPEX Evidence Line"
    _order = "sequence, id"

    request_id = fields.Many2one("aventis.opex.request", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    evidence_code = fields.Char(string="Kode Bukti", required=True, readonly=True)
    evidence_label = fields.Char(string="Nama Bukti", required=True, readonly=True)
    attachment_file = fields.Binary(string="Foto Bukti", attachment=True, required=False)
    attachment_filename = fields.Char(string="Nama File")
    latitude = fields.Float(string="Latitude", digits=(16, 6), readonly=True)
    longitude = fields.Float(string="Longitude", digits=(16, 6), readonly=True)
    captured_at = fields.Datetime(string="Waktu Capture", readonly=True)
    note = fields.Text(string="Catatan")

    def action_capture_location(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "aventis_e_opex_capture_geolocation",
            "params": {
                "model": self._name,
                "res_id": self.id,
                "latitude_field": "latitude",
                "longitude_field": "longitude",
                "datetime_field": "captured_at",
                "label": self.evidence_label,
            },
        }

    def _validate_before_submit(self):
        for rec in self:
            if not rec.attachment_file:
                raise UserError(_("Bukti '%s' wajib diupload.") % rec.evidence_label)
