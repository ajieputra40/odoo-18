# -*- coding: utf-8 -*-
from datetime import date, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import requests
import hashlib
import logging
import unicodedata
import math
import json

class HrWorkflowMpd(models.Model):
    _name = "hr.workflow.mpd"
    _description = "Mutasi / Promosi / Demosi Workflow"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]  # ✅ include super admin mixin
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    def _gd_letter_company_id(self, template_name):
        template_name = (template_name or "").upper()
        return 35292 if "HUP" in template_name else 35290

    # Basics
    name = fields.Char(default="/", readonly=True, copy=False, tracking=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("l2", "L2 Review"),
        ("hr_region", "HR Region"),
        ("pmo", "PMO Approval"),
        ("employee_clearance", "Employee Clearance"),
        ("ops_verify", "Logistics Approval"),
        ("ir", "IR Final"),
        ("done", "Done"),
        ("cancel", "Cancelled"),
    ], default="draft", tracking=True)

    requester_id = fields.Many2one("res.users", default=lambda s: s.env.user, index=True, tracking=True)
    employee_id = fields.Many2one("hr.employee", required=True, tracking=True)
    employee_nik = fields.Char(related="employee_id.x_nik_karyawan", string="NIK Karyawan", store=False, readonly=True)
    company_id  = fields.Many2one(related="employee_id.company_id", store=True, readonly=True)

    # Current organization (optional – helpful in PDFs or API)
    current_dept  = fields.Many2one("hr.department", string="Current Dept", related="employee_id.department_id", store=False)
    current_job   = fields.Many2one("hr.job", string="Current Job", related="employee_id.job_id", store=False)

    # Target move (L1 fills these)
    move_type = fields.Selection([("mutasi","Mutasi"),("promosi","Promosi"),("demosi","Demosi")],
                                 required=True, tracking=True)
    target_dept = fields.Many2one("hr.department", required=True, tracking=True)
    target_job  = fields.Many2one("hr.job", tracking=True)
    target_gd_company_id = fields.Many2one(
        "hr.greatday.company",
        string="Target Company",
        tracking=True,
    )
    effective_date = fields.Date(required=True, tracking=True)
    project_master_id = fields.Many2one("project.master", string="Project Code", tracking=True, required=True)
    project_code   = fields.Char("Project Code", tracking=True, readonly=True)
    project_name   = fields.Char("Project Name", tracking=True, readonly=True)
    sk_nomor_gd    = fields.Char("SK Nomor GD", tracking=True)
    l1_note        = fields.Text("L1 Notes")
    l2_note        = fields.Text("L2 Notes")
    hr_region_note = fields.Text("HR Region Notes")
    ops_note       = fields.Text("Logistics Approval Notes")
    ir_note        = fields.Text("IR Notes")

    # Approver chain
    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)
    l2_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    # Groups (notify all members)
    hr_region_group_id = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_mpd.group_hr_region", raise_if_not_found=False).id)
    pmo_group_id       = fields.Many2one("res.groups", default=lambda s: s.env.ref("mpp_project_budget.group_mpp_pmo", raise_if_not_found=False).id)
    logistics_group_id = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_mpd.group_logistics", raise_if_not_found=False).id)
    it_group_id        = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_mpd.group_it", raise_if_not_found=False).id)
    ir_group_id        = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False).id)

    # Clearance flags
    clearance_needed_logistics = fields.Boolean(default=True)
    clearance_needed_it        = fields.Boolean(default=True)
    clearance_done_logistics   = fields.Boolean(default=False, tracking=True)
    clearance_done_it          = fields.Boolean(default=False, tracking=True)

    allowed_employee_ids = fields.Many2many(
        "hr.employee",
        compute="_compute_allowed_employees",
        string="Allowed Employees",
    )

 

    # ====================================================
    # CREATION + APPROVER CHAIN
    # ====================================================
    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._sync_project_master_values(dict(vals)) for vals in vals_list]
        recs = super().create(vals_list)
        for rec in recs:
            if rec.name == "/":
                rec.name = rec.env["ir.sequence"].next_by_code("hr.workflow.mpd") or "/"
            if not rec._user_can_initiate() and not rec._is_super_admin():
                raise UserError(_("Only L1/L2/HOD, IR, or Super Admin may initiate MPD."))
            rec._subscribe_super_admins()  # ✅ auto-subscribe super admin
        return recs

    def write(self, vals):
        vals = self._sync_project_master_values(dict(vals))
        return super().write(vals)

    @api.model
    def _sync_project_master_values(self, vals):
        if "project_master_id" not in vals:
            return vals
        project_master_id = vals.get("project_master_id")
        if not project_master_id:
            vals["project_code"] = False
            vals["project_name"] = False
            return vals
        project = self.env["project.master"].browse(project_master_id)
        vals["project_code"] = project.project_code or False
        vals["project_name"] = project.project_name or False
        return vals

    @api.onchange("project_master_id")
    def _onchange_project_master_id(self):
        for rec in self:
            rec.project_code = rec.project_master_id.project_code or False
            rec.project_name = rec.project_master_id.project_name or False

    @api.depends("employee_id", "employee_id.parent_id", "employee_id.parent_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            l1_emp = rec.employee_id.parent_id
            l2_emp = l1_emp.parent_id if l1_emp else False
            rec.l1_user_id = l1_emp.user_id.id if l1_emp and l1_emp.user_id else False
            rec.l2_user_id = l2_emp.user_id.id if l2_emp and l2_emp.user_id else False

    @api.depends("employee_id", "name")
    def _compute_allowed_employees(self):
        HrEmployee = self.env["hr.employee"]

        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)

        for rec in self:
            if (ir_group and ir_group in rec.env.user.groups_id) or rec._is_project_admin():
                rec.allowed_employee_ids = HrEmployee.search([])
                continue

            emp = HrEmployee.search([("user_id", "=", rec.env.uid)], limit=1)
            if not emp:
                rec.allowed_employee_ids = False
                continue

            rec.allowed_employee_ids = rec._get_all_subordinates(emp)


    def _get_all_subordinates(self, employee):
        """Return all direct + indirect subordinates of employee."""
        all_subs = self.env['hr.employee']

        def recurse(e):
            nonlocal all_subs
            children = self.env['hr.employee'].search([('parent_id', '=', e.id)])
            for c in children:
                all_subs |= c
                recurse(c)

        recurse(employee)
        return all_subs

    # ====================================================
    # WORKFLOW ACTIONS
    # ====================================================
    def action_submit_l2(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not (rec._is_super_admin() or rec._is_ir_user()) and self.env.user not in (rec.requester_id | rec.l1_user_id):
                raise UserError(_("Only L1/requester, IR, or Super Admin can submit to L2."))
            if not (rec.target_dept and rec.effective_date):
                raise UserError(_("Please fill target department and effective date."))
        self.write({"state": "l2"})
        self._sla(rec_field="l2_user_id", title=_("MPD – L2 Review"))
        self._notify_group_super_admin(_("MPD submitted to L2"))  # ✅ notify super admin

    def action_l2_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not (rec._is_super_admin() or rec._is_ir_user()):
                rec._ensure_user_is(rec.mapped("l2_user_id"))
        self.write({"state": "hr_region"})
        self._notify_group(self.mapped("hr_region_group_id"), _("MPD – HR Region Review"))
        self._notify_group_super_admin(_("MPD L2 Approved – Sent to HR Region"))  # ✅ notify super admin

    def action_hr_region_done(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not (rec._is_super_admin() or rec._is_ir_user()):
                rec._ensure_user_in_group(self.env.ref("hr_wf_mpd.group_hr_region"))
        self.write({"state": "pmo"})
        self._notify_group(self.mapped("pmo_group_id"), _("MPD - PMO Approval"))
        self._notify_group_super_admin(_("MPD HR Region Approved - Sent to PMO"))

    def action_pmo_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not (rec._is_super_admin() or rec._is_ir_user()):
                rec._ensure_user_in_group(self.env.ref("mpp_project_budget.group_mpp_pmo"))
            if rec.state != "pmo":
                raise UserError(_("This step can only be done after HR Region approval."))
        self.write({"state": "employee_clearance"})
        for rec in self:
            if rec.employee_id.user_id:
                rec._sla_user(rec.employee_id.user_id, _("MPD - Employee Clearance"))
        self._notify_group_super_admin(_("MPD PMO Approved - Employee Clearance"))  # ✅ notify super admin

    def action_employee_confirm_clearance(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            employee_user = rec.employee_id.user_id
            if not (rec._is_super_admin() or rec._is_ir_user()):
                if self.env.user != employee_user:
                    if self.env.ref("hr_wf_mpd.group_hr_region") not in self.env.user.groups_id:
                        raise UserError(_("Only the employee, HR Region, IR, or Super Admin can confirm clearance."))
            if rec.state != "employee_clearance":
                raise UserError(_("This step can only be done after PMO approval."))
        self.write({"state": "ops_verify"})
        self._notify_group_super_admin(_("MPD Employee Clearance Confirmed – Sent to Logistics Approval"))  # ✅ notify super admin
        return True

    def action_ops_verify(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not (rec._is_super_admin() or rec._is_ir_user()):
                if rec.clearance_needed_logistics and not rec.clearance_done_logistics:
                    raise UserError(_("Logistics clearance not completed."))
                if rec.clearance_needed_it and not rec.clearance_done_it:
                    raise UserError(_("IT clearance not completed."))
        self.write({"state": "ir"})
        self._notify_group(self.mapped("ir_group_id"), _("MPD – IR Final"))
        self._notify_group_super_admin(_("MPD Logistics Approved – Sent to IR"))  # ✅ notify super admin

    def action_ir_finalize(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        if not (self._is_super_admin() or self._is_ir_user()):
            self._ensure_user_in_group(self.env.ref("hr_wf_kontrak.group_ir"))

        self.write({"state": "done"})
        self._notify_group_super_admin(_("MPD IR Finalized – Completed"))  # ✅ notify super admin
        return True

    # def action_cancel(self):
    #     self.write({"state": "cancel"})
    #     self._notify_group_super_admin(_("MPD Cancelled"))  # ✅ notify super admin

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Cancel MPD Workflow"),
            "res_model": "hr.workflow.mpd.cancel.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_mpd_id": self.id,
            },
        }

    # ====================================================
    # GUARDS + SLA HELPERS
    # ====================================================
    def _user_can_initiate(self):
        user = self.env.user
        hr_region = self.env.ref("hr_wf_mpd.group_hr_region")
        hod = self.env.ref("hr.group_hr_manager", raise_if_not_found=False)
        ir = self.env.ref("hr_wf_kontrak.group_ir")
        if hr_region in user.groups_id or ir in user.groups_id or (hod and hod in user.groups_id) or self._is_project_admin():
            return True
        my_emp = self.env["hr.employee"].search([("user_id", "=", user.id)], limit=1)
        if not my_emp:
            return False
        return bool(
            self.employee_id.parent_id == my_emp or
            (self.employee_id.parent_id and self.employee_id.parent_id.parent_id == my_emp)
        )

    def _is_ir_user(self):
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        return bool(ir_group and ir_group in self.env.user.groups_id)

    def _ensure_user_is(self, users):
        if self._is_super_admin():
            return
        if self.env.user not in users:
            raise UserError(_("You are not allowed to perform this action."))

    def _ensure_user_in_group(self, group):
        if self._is_super_admin():
            return
        if group not in self.env.user.groups_id:
            raise UserError(_("Only %s members can perform this action.") % group.name)

    def _sla(self, rec_field=None, title="Task", days=7):
        for rec in self:
            if rec_field:
                user = getattr(rec, rec_field)
                if user:
                    self._sla_user(user, title, days)

    def _sla_user(self, user, title, days=7):
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id, summary=title,
            date_deadline=fields.Date.to_string(date.today()),
        )

    def _notify_group(self, group, title):
        for g in group:
            if not g:
                continue
            for user in g.users:
                self._sla_user(user, title)

    def _get_current_job_name(self):
        self.ensure_one()
        return (self.current_job.name if self.current_job else False) or self.employee_id.x_designation or None

    def action_generate_pkwt(self):
        """Placeholder for PKWT generation API call"""
        if self.state != "ir":
            raise UserError(_("PKWT can only be generated in IR stage."))

        # TODO: hit API GreatDayHR here
        # Example:
        # response = self.env['hr.greatday.connector'].send_pkwt(payload)

        self.message_post(body=self._wf_message_with_timestamp(_("📄 PKWT generation triggered (API pending implementation).")))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("PKWT Generated"),
                "message": _("PKWT generation request has been sent."),
                "sticky": False,
                "type": "success",
            },
        }

    def action_generate_addendum(self):
        """Placeholder for Addendum generation API call"""
        if self.state != "ir":
            raise UserError(_("Addendum can only be generated in IR stage."))

        # TODO: hit API GreatDayHR here
        # Example:
        # response = self.env['hr.greatday.connector'].send_addendum(payload)

        self.message_post(body=self._wf_message_with_timestamp(_("📄 Addendum generation triggered (API pending implementation).")))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Addendum Generated"),
                "message": _("Addendum generation request has been sent."),
                "sticky": False,
                "type": "success",
            },
        }
    
    def action_generate_mpd_gd(self):
        """Trigger GreatDayHR MPD + Discipline + Letter Generation with selected template."""
        self.ensure_one()

        Connector = self.env["hr.greatday.connector"]
        employee = self.employee_id.sudo()
        can_transfer_mpp = bool(getattr(employee, "action_transfer_mpp_on_mpd", False))

        # -----------------------------------------------
        # 0. VALIDATION
        # -----------------------------------------------
        if not self.employee_id.x_nik_karyawan:
            raise UserError("Employee NIK (x_nik_karyawan) is required.")
        if can_transfer_mpp and self.project_code:
            employee.action_transfer_mpp_on_mpd(
                project_code=self.project_code,
                target_job=self.target_job,
                target_dept=self.target_dept,
                validate_only=True,
            )

        Connector._refresh_token()

        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token")

        def _gd_get_encode(e: str) -> str:
            """Replicate GreatDay getEncode()"""
            result = ""
            for ch in e:
                code = ord(ch)

                if 0x80 <= code <= 0x7FF:
                    result += chr(192 | (code >> 6))
                    result += chr(128 | (code & 63))

                elif 0x800 <= code <= 0xFFFF:
                    result += chr(224 | (code >> 12))
                    result += chr(128 | ((code >> 6) & 63))
                    result += chr(128 | (code & 63))

                else:
                    result += ch

            return result


        def _gd_rotl(value, shift):
            return ((value << shift) | (value >> (32 - shift))) & 0xFFFFFFFF


        def _gd_f(t, b, c, d):
            if t == 0:
                return (b & c) ^ (~b & d)
            elif t == 1 or t == 3:
                return b ^ c ^ d
            elif t == 2:
                return (b & c) ^ (b & d) ^ (c & d)


        def _gd_to_hex(value):
            result = ""
            for i in range(7, -1, -1):
                result += format((value >> (4 * i)) & 0xF, "x")
            return result


        def _gd_set_hash(e: str):
            """Custom SHA1 implementation used by GreatDay"""
            e = _gd_get_encode(e)
            K = [1518500249, 1859775393, 2400959708, 3395469782]

            e += "\x80"
            blocks = math.ceil((len(e) / 4 + 2) / 16)
            M = []

            for i in range(blocks):
                block = []
                for j in range(16):
                    idx = 64 * i + 4 * j

                    def char_code(k):
                        return ord(e[k]) if k < len(e) else 0

                    value = (
                        (char_code(idx) << 24) |
                        (char_code(idx + 1) << 16) |
                        (char_code(idx + 2) << 8) |
                        (char_code(idx + 3))
                    )
                    block.append(value)

                M.append(block)

            M[-1][14] = math.floor((8 * (len(e) - 1)) / (2 ** 32))
            M[-1][15] = (8 * (len(e) - 1)) & 0xFFFFFFFF

            h0 = 1732584193
            h1 = 4023233417
            h2 = 2562383102
            h3 = 271733878
            h4 = 3285377520

            for block in M:
                W = [0] * 80

                for i in range(16):
                    W[i] = block[i]

                for i in range(16, 80):
                    W[i] = _gd_rotl(W[i - 3] ^ W[i - 8] ^ W[i - 14] ^ W[i - 16], 1)

                a, b, c, d, e_val = h0, h1, h2, h3, h4

                for i in range(80):
                    t = i // 20
                    temp = (
                        _gd_rotl(a, 5)
                        + _gd_f(t, b, c, d)
                        + e_val
                        + K[t]
                        + W[i]
                    ) & 0xFFFFFFFF

                    e_val = d
                    d = c
                    c = _gd_rotl(b, 30)
                    b = a
                    a = temp

                h0 = (h0 + a) & 0xFFFFFFFF
                h1 = (h1 + b) & 0xFFFFFFFF
                h2 = (h2 + c) & 0xFFFFFFFF
                h3 = (h3 + d) & 0xFFFFFFFF
                h4 = (h4 + e_val) & 0xFFFFFFFF

            result = (
                _gd_to_hex(h0)
                + _gd_to_hex(h1)
                + _gd_to_hex(h2)
                + _gd_to_hex(h3)
                + _gd_to_hex(h4)
            )

            return result.upper()


        def _gd_sort_recursive(obj):
            if isinstance(obj, list):
                return [_gd_sort_recursive(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _gd_sort_recursive(obj[k]) for k in sorted(obj.keys())}
            return obj


        def generate_x_gd_params(payload: dict, secret="5unf15hD4740N", rounds=7) -> str:
            """
            Generate GreatDay X-GD-Params header value
            """

            # Normalize like frontend
            payload = unicodedata.normalize("NFKC", json.dumps(payload))
            payload = json.loads(payload)

            # Sort keys recursively
            sorted_body = _gd_sort_recursive(payload)

            # Compact JSON (NO SPACES)
            body_string = json.dumps(sorted_body, separators=(",", ":")).strip()

            # Reverse secret (same as getHash logic)
            reversed_secret = secret[::-1]

            result = _gd_set_hash(body_string + reversed_secret)

            for _ in range(1, rounds):
                result = _gd_set_hash(result + reversed_secret)

            return result

        # =========================================================
        # 0.a UPDATE EMPLOYEE CUSTOM FIELDS (DEV API - PERSONALUPDATE)
        # =========================================================

        base_url = Connector._get_base_url()
        update_url = base_url.rstrip("/") + "/employees/update"
        update_headers = {
            "Content-Type": "application/json",
            "Authorization": (
                "Bearer " + token
            ),
        }

        update_values = {
            "customField8": self._get_current_job_name(),
            "customField11": self.sk_nomor_gd or "",
            "transactionType": "PERSONALUPDATE",
            "empNo": self.employee_id.x_nik_karyawan,
        }
        if self.target_gd_company_id:
            update_values["companyId"] = self.target_gd_company_id.company_id

        update_payload = [update_values]

        update_res = requests.post(update_url, json=update_payload, headers=update_headers)

        if update_res.status_code not in (200, 201):
            # If you want this to be non-blocking, change this to message_post instead of raise
            raise UserError(f"GreatDay EMP UPDATE failed: {update_res.text}")

        # ==========================
        # GET SELECTED TEMPLATE
        # ==========================

        template_code_raw = self.env["hr.greatday.letter"].search([
            ("code_type", "=", "addendum")
        ], limit=1)

        template_code = template_code_raw.template_code

        gd_type = {
            "mutasi": "MUTATION",
            "promosi": "PROMOTION",
            "demosi": "DEMOTION",
        }.get(self.move_type, "MUTATION")

        if not self.effective_date:
            raise UserError(_("Effective date must be set before finalizing."))
        
        # =========================================================
        # 1. GET POSITION CODE FROM GREATDAY
        # =========================================================

        position_name = self.target_job.name if self.target_job else None
        if not position_name:
            raise UserError(_("Target Job must be set."))

        get_position_url = base_url.rstrip("/") + "/company/position"

        position_body = {
            "page": 0,
            "limit": 100,
            "position": position_name,
        }

        position_headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token,
        }

        position_res = requests.post(
            get_position_url,
            json=position_body,
            headers=position_headers
        )

        if position_res.status_code not in (200, 201):
            raise UserError(f"Failed to fetch position: {position_res.text}")

        position_json = position_res.json()
        position_data = position_json.get("data", [])

        if not position_data:
            raise UserError(
                f"Position '{position_name}' not found in GreatDay."
            )

        # ✅ Extract posCode
        pos_code = position_data[0].get("posCode")

        if not pos_code:
            raise UserError("posCode not returned from GreatDay.")

        # Prepare payload
        payload = {
            "transactionType": gd_type,
            "transactionEffectiveDate": self.effective_date.strftime("%Y-%m-%d %H:%M:%S"),
            "empNo": self.employee_id.x_nik_karyawan,
            "project_code": self.project_code,
            "orgUnit": self.target_dept.name if self.target_dept else None,
            "position": pos_code,
        }

        # Send to GreatDay
        ggwp = Connector.send_transaction(
            employee=self.employee_id,
            transaction_type=gd_type,
            extra_data=payload
        )

        # =========================================================
        # 1. LOGIN GREATDAY (ENTERPRISE LOGIN)
        # =========================================================
        login_url = "https://enterprise3.greatdayhr.com/auth/login"

        payload_login = {
            "username": "1312166",
            "password": "8C965774075C12277885BED094E7A62070F3B03D",
            "pswd": "8C965774075C12277885BED094E7A62070F3B03D",
            "npwd": "50063B1E0F5E5A22FEE53880B664A14D3B6E3F92",
            "ist": "sfgo11479",
            "preLoginData": {
                "SFPATH": "http://172.17.200.215:8082/sf6/index.cfm",
                "SF7PATH": "https://workplaze.dataon.com",
                "MODE": [],
                "ACCOUNT": "sfgo11479",
                "IST": "11479",
                "CUSTOM": [],
                "ACCOUNTNAME": "PMT Group",
                "GOPATH": "https://apigreatday.dataon.com",
                "GOPATHNEW": "https://enterprise3.greatdayhr.com",
                "PAYROLLPATH": "https://payroll.greatdayhr.com"
            },
            "deviceInfo": {
                "SFGOVersionNumber": "",
                "SFGOVersionCode": "",
                "Model": "Chrome",
                "Platform": "Browser",
                "Version": "142.0.0.0",
                "DeviceID": None,
                "IMEI": None,
                "Ready": True,
                "tokenFCM": ""
            },
            "keep": True,
            "versionApps": {
                "code": "",
                "number": ""
            },
            "language": "en",
            "ssoAuthCode": False,
            "ssoTAM": False
        }

        login_headers = {
            "Content-Type": "application/json",
            "X-Gd-Params": Connector._generate_x_gd_params(payload_login),
        }
        login_res = requests.post(login_url, json=payload_login, headers=login_headers)
        if login_res.status_code not in (200, 201):
            raise UserError(f"Login failed: {login_res.text}")

        login_json = login_res.json()
        auth_token = login_json.get("id")

        if not auth_token:
            raise UserError("GreatDay Login Failed: Missing token.")

        # =========================================================
        # 3. GENERATE LETTER
        # =========================================================
        gen_url = "https://enterprise3.greatdayhr.com/letter-template/parseTemplate"

        payload_generate = {
            "templateCode": template_code,
            "empIds": [self.employee_id.x_id_gd],
            "notes": "",
            "signeeIds": [],
            "numberingPatternId": "-",
            "dueDate": fields.Date.today().strftime("%Y-%m-%d")
        }

        sha1_hash_generate = generate_x_gd_params(payload_generate)

        headers = {"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_generate}

        # ---------------------------
        # FIRST ATTEMPT
        # ---------------------------
        gen_res = requests.post(gen_url, json=payload_generate, headers=headers)

        # ---------------------------
        # CHECK ERROR
        # ---------------------------
        need_retry = False

        if gen_res.status_code not in (200, 201):
            try:
                msg = gen_res.json().get("message", "")
            except:
                msg = gen_res.text or ""

            # GD standard error "sorry something went wrong"
            if "something went wrong" in msg.lower() or "general-" in msg:
                need_retry = True

        # ---------------------------
        # RETRY LOGIC (switch company)
        # ---------------------------
        if need_retry:
            # Call your helper function
            self._gd_switch_company(auth_token, company_id=self._gd_letter_company_id(template_code_raw.name))

            # Retry parseTemplate
            gen_res = requests.post(gen_url, json=payload_generate, headers=headers)

        # ---------------------------
        # FINAL VALIDATION
        # ---------------------------
        if gen_res.status_code not in (200, 201):
            raise UserError(f"Failed to generate letter: {gen_res.text}")

        # =========================================================
        # 4. GET SEQ ID
        # =========================================================
        history_url = "https://enterprise3.greatdayhr.com/letter-template/getTemplateHistory?page=1&limit=20"

        hist_payload = {
            "search": "",
            "generatedBy": "",
            "startDate": "",
            "endDate": "",
            "status": ""
        }

        sha1_hash_hist = generate_x_gd_params(hist_payload)

        hist_res = requests.post(
            history_url,
            json=hist_payload,
            headers={"Authorization": auth_token, "Content-Type": "application/json","X-Gd-Params":sha1_hash_hist}
        )

        if hist_res.status_code not in (200, 201):
            raise UserError(f"Failed to fetch generated letter: {hist_res.text}")

        hist_json = hist_res.json()
        data_list = hist_json.get("data", [])

        if not data_list:
            raise UserError("Generated letter not found.")

        header_id = data_list[0].get("seqId")

        if not header_id:
            raise UserError("No seqId returned from GreatDay.")

        # =========================================================
        # 5. PUBLISH LETTER
        # =========================================================
        publish_url = "https://enterprise3.greatdayhr.com/letter-template/publishAll"

        payload_publish = {
            "templateCode": template_code,
            "headerId": header_id,
            "reason": "Please check and sign your letter."
        }

        sha1_hash_publish = generate_x_gd_params(payload_publish)

        publish_res = requests.put(
            publish_url,
            json=payload_publish,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_publish}
        )

        if publish_res.status_code not in (200, 201):
            raise UserError(f"Failed to publish letter: {publish_res.text}")

        if can_transfer_mpp and self.project_code:
            employee.action_transfer_mpp_on_mpd(
                project_code=self.project_code,
                target_job=self.target_job,
                target_dept=self.target_dept,
                validate_only=False,
            )
            self.message_post(
                body=self._wf_message_with_timestamp(_(
                    "MPP assignment moved to project code %(project)s after MPD sync.\n"
                    "Employee: %(employee)s"
                ) % {
                    "project": self.project_code,
                    "employee": self.employee_id.name,
                })
            )

        # SUCCESS POPUP
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("GreatDay Sync Successful"),
                "message": _("Discipline + Letter successfully processed in GreatDayHR."),
                "type": "success",
                "sticky": False,
            },
        }
    
    def _gd_switch_company(self, auth_token, company_id=None, session=None):
        session = session or requests.Session()
        self.ensure_one()
        if not company_id:
            template = self.env["hr.greatday.letter"].search([("code_type", "=", "addendum")], limit=1)
            company_id = self._gd_letter_company_id(template.name)

        switch_url = f"https://enterprise3.greatdayhr.com/auth/switchCompany?companyId={company_id}"
        return session.get(
            switch_url,
            headers={"Authorization": auth_token},
            timeout=30,
        )
