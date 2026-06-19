# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, timedelta
import requests
import json
import hashlib
import logging
import unicodedata
import math

_logger = logging.getLogger(__name__)


class HrWorkflowSp(models.Model):
    _name = "hr.workflow.sp"
    _description = "Surat Peringatan (Warning Letter)"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    def _gd_letter_company_id(self, template_name):
        template_name = (template_name or "").upper()
        return 35292 if "HUP" in template_name else 35290

    name = fields.Char(default="/", readonly=True, copy=False, tracking=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("ir", "IR Review"),
        ("done", "Done"),
        ("cancel", "Cancelled"),
    ], default="draft", tracking=True)

    requester_id = fields.Many2one("res.users", default=lambda s: s.env.user, required=True, index=True, tracking=True)
    employee_id  = fields.Many2one("hr.employee", required=True, tracking=True)
    employee_nik = fields.Char(related="employee_id.x_nik_karyawan", string="NIK Karyawan", store=False, readonly=True)
    employee_user_id = fields.Many2one(related="employee_id.user_id", store=False)
    company_id   = fields.Many2one(related="employee_id.company_id", store=True, readonly=True)

    incident_date = fields.Date(required=True, tracking=True)
    reason        = fields.Text("Reason / Description", tracking=True, required=True)
    end_sp_date      = fields.Date(required=True, tracking=True)
    sp_level      = fields.Selection([("sp1","SP1"),("sp2","SP2"),("sp3","SP3")],
                                     string="SP Level", tracking=True)
    ir_note       = fields.Text("IR Notes")
    evidence = fields.Binary(string="Evidence File", required=True)

    l1_user_id = fields.Many2one("res.users", compute="_compute_l1", store=True)
    ir_group_id = fields.Many2one("res.groups", string="IR Group",
        default=lambda s: s.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False).id)

    history_ids = fields.Many2many(
        "hr.workflow.sp",
        compute="_compute_history_ids",
        string="SP History (this employee)",
        readonly=True,
    )
    
    allowed_employee_ids = fields.Many2many(
        "hr.employee",
        compute="_compute_allowed_employees",
        string="Allowed Employees",
    )

    def _log_workflow_chatter(self, message):
        for rec in self:
            rec.message_post(
                body=rec._wf_message_with_timestamp(message),
                subtype_xmlid="mail.mt_note",
            )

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
    
    @api.depends("employee_id", "name")
    def _compute_allowed_employees(self):
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        for rec in self:
            if (ir_group and ir_group in rec.env.user.groups_id) or rec._is_super_admin() or rec._is_project_admin():
                rec.allowed_employee_ids = self.env["hr.employee"].search([])
                continue
            # get current user as employee
            emp = self.env["hr.employee"].search([('user_id', '=', rec.env.uid)], limit=1)
            if not emp:
                rec.allowed_employee_ids = False
                continue
            rec.allowed_employee_ids = rec._get_all_subordinates(emp)

    @api.depends("employee_id")
    def _compute_history_ids(self):
        for rec in self:
            if not rec.employee_id:
                rec.history_ids = False
                continue
            rec.history_ids = self.search(
                [
                    ("employee_id", "=", rec.employee_id.id),
                    ("id", "!=", rec.id),
                ],
                order="create_date desc",
            )

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            # if not rec._user_has_direct_reports() and not rec._is_super_admin():
            #     raise UserError(_("Only users with direct reports can create a Warning Letter (SP)."))
            # if not rec._employee_is_my_direct_report(rec.employee_id) and not rec._is_super_admin():
            #     raise UserError(_("You can only create SP for your direct reports."))
            if rec.name == "/":
                rec.name = rec.env["ir.sequence"].next_by_code("hr.workflow.sp") or "/"
            rec._subscribe_super_admins()
        return recs

    @api.depends("employee_id", "employee_id.parent_id")
    def _compute_l1(self):
        for rec in self:
            l1_emp = rec.employee_id.parent_id
            rec.l1_user_id = l1_emp.user_id.id if l1_emp and l1_emp.user_id else False

    def action_submit_to_ir(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not self._is_super_admin() and self.env.user != rec.requester_id:
                raise UserError(_("Only the requester can submit to IR."))
        self.write({"state": "ir"})
        for rec in self:
            rec._log_workflow_chatter(
                _("Submitted by %s. Sent to IR Review.") % (self.env.user.display_name or self.env.user.name)
            )
            if rec.ir_group_id:
                rec._notify_group_super_admin(_("SP – IR Review"))
                rec._notify_group(rec.ir_group_id, _("SP – IR Review"))

    def action_ir_finalize(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        ir_group = self.env.ref("hr_wf_kontrak.group_ir")
        if not self._is_super_admin() and ir_group not in self.env.user.groups_id:
            raise UserError(_("Only IR members can finalize SP."))
        for rec in self:
            if not rec.sp_level:
                raise UserError(_("Please set the SP Level before finalizing."))
        self.write({"state": "done"})
        for rec in self:
            rec._log_workflow_chatter(
                _("Finalized by IR. SP Level: %s.") % (dict(rec._fields["sp_level"].selection).get(rec.sp_level, rec.sp_level or "-"))
            )
        # return self.action_print_sp_letter()
    
    # def action_ir_finalize(self):
    #     """Finalize SP and sync to GreatDayHR API"""
    #     ir_group = self.env.ref("hr_wf_kontrak.group_ir")
    #     if ir_group not in self.env.user.groups_id:
    #         raise UserError(_("Only IR members can finalize SP."))

    #     Connector = self.env["hr.greatday.connector"]

    #     for rec in self:
    #         if not rec.sp_level:
    #             raise UserError(_("Please set the SP Level before finalizing."))

    #         if not rec.employee_id.x_nik_karyawan:
    #             raise UserError(_("Employee NIK must be filled before syncing to GreatDayHR."))

    #         # ✅ Determine transaction type
    #         if rec.sp_level == "sp3":
    #             transaction_type = "TERMINATION"
    #         else:
    #             transaction_type = "PERSONALUPDATE"

    #         effective_date = rec.incident_date or fields.Date.context_today(self)

    #         # ✅ Payload format for GreatDayHR
    #         payload = {
    #             "transactionEffectiveDate": effective_date.strftime("%Y-%m-%d %H:%M:%S"),
    #             "resignReason": rec.reason or rec.sp_level,
    #             "customField1": "SP "+rec.sp_level,  # example custom field
    #         }

    #         # ✅ Send API transaction
    #         Connector.send_transaction(
    #             employee=rec.employee_id,
    #             transaction_type=transaction_type,
    #             extra_data=payload,
    #         )

    #         rec.message_post(
    #             body=_("✅ SP synced to GreatDayHR<br/>"
    #                 "SP Level: %s<br/>Effective Date: %s") %
    #                 (rec.sp_level, effective_date)
    #         )

    #     self.write({"state": "done"})
    #     return self.action_print_sp_letter()

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        self.write({"state": "cancel"})
        for rec in self:
            rec._log_workflow_chatter(_("SP workflow cancelled by %s.") % (self.env.user.display_name or self.env.user.name))

    def action_print_sp_letter(self):
        return self.env.ref("hr_wf_sp.action_report_sp_letter").report_action(self)

    def _user_has_direct_reports(self):
        emp = self.env["hr.employee"].search([("user_id","=",self.env.user.id)], limit=1)
        if not emp:
            return False
        return bool(self.env["hr.employee"].search_count([("parent_id","=",emp.id)]))

    def _employee_is_my_direct_report(self, employee):
        my_emp = self.env["hr.employee"].search([("user_id","=",self.env.user.id)], limit=1)
        return bool(my_emp and employee.parent_id and employee.parent_id.id == my_emp.id)
    
    def _notify_group(self, group, summary):
        if group:
            for user in group.users:
                self._sla_activity(user, summary)

    def _sla_activity(self, user, summary):
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary + ' (Super Admin Notification)',
            note=_("Action required"),
            # date_deadline=fields.Date.to_string(date.today() + timedelta(days=3)),
            date_deadline=fields.Date.to_string(date.today()),
        )

    def action_generate_sp_letter_gd(self):
        """Full sequence for updating employee, adding discipline,
        and generating + publishing SP Letter in GreatDayHR
        """

        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )

        self.ensure_one()

        Connector = self.env["hr.greatday.connector"]

        # -----------------------------------------------
        # 0. VALIDATION
        # -----------------------------------------------
        if not self.employee_id.x_nik_karyawan:
            raise UserError("Employee NIK (x_nik_karyawan) is required.")

        if not self.sp_level:
            raise UserError("SP Level must be filled before hitting GreatDay API.")

        # Get Template Code From hr.greatday.letter
        LetterTemplate = self.env["hr.greatday.letter"].search([
            ("name", "=", "Warning Letter")
        ], limit=1)

        if not LetterTemplate:
            raise UserError("GreatDay Letter template 'Warning Letter' is not configured.")

        template_code = LetterTemplate.template_code

        Connector._refresh_token()

        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token")


        # =========================================================
        # 0.a UPDATE EMPLOYEE CUSTOM FIELDS (DEV API - PERSONALUPDATE)
        # =========================================================

        base_url = Connector._get_base_url()
        update_url = base_url.rstrip("/") + "/employees/update"
        update_headers = {
            "Content-Type": "application/json",
            # Hardcoded Bearer token as requested
            "Authorization": (
                "Bearer " + token
            ),
        }

        update_payload = [
            {
                # preset SP Level
                "customField6": self.sp_level.upper(),      # e.g. SP1 / SP2 / SP3
                # preset SP Reason
                "customField7": self.reason or "",
                "transactionType": "PERSONALUPDATE",
                # empNo: using NIK as in your example
                "empNo": self.employee_id.x_nik_karyawan,
            }
        ]

        update_res = requests.post(update_url, json=update_payload, headers=update_headers)

        if update_res.status_code not in (200, 201):
            # If you want this to be non-blocking, change this to message_post instead of raise
            raise UserError(f"GreatDay EMP UPDATE failed: {update_res.text}")

        # -----------------------------------------------
        # 1. LOGIN TO GREATDAY (ENTERPRISE)
        # -----------------------------------------------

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
            raise UserError("GreatDay login failed: Missing Authorization ID.")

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
        # 2. ADD DISCIPLINE (ENTERPRISE)
        # =========================================================

        discipline_url = "https://enterprise3.greatdayhr.com/emp/dicipline/addDiciplineEmp?"

        
        if not self.incident_date:
            raise UserError("Incident Date must be filled for SP.")

        # Discipline date format
        mis_date = self.incident_date.strftime("%Y-%m-%dT00:00:00.000Z")

        end_date = self.end_sp_date.strftime("%Y-%m-%dT00:00:00.000Z")

        # # 6 months validity
        # end_date = (self.incident_date + timedelta(days=180)).strftime("%Y-%m-%dT00:00:00.000Z")

        # SP Level → Discipline Code
        dicipline_code = self.sp_level.upper() if self.sp_level else "SP1"

        discipline_payload = {
            "empId": [self.employee_id.x_id_gd or ""],   # employee GD ID
            "dateMisbehavior": mis_date,
            "startDate": mis_date,
            "endDate": end_date,
            "remark": self.reason or "",
            "place": "1",
            "diciplineCode": dicipline_code,
            "filePath": "",
            "fileName": "",
            "sendMail": False
        }

        sha1_hash_discipline = generate_x_gd_params(discipline_payload)

        discipline_res = requests.post(
            discipline_url,
            json=discipline_payload,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_discipline}
        )

        if discipline_res.status_code not in (200, 201):
            raise UserError(f"Add Discipline failed: {discipline_res.text}")

        # =========================================================
        # 3. GENERATE LETTER (PARSE TEMPLATE)
        # =========================================================

        gen_url = "https://enterprise3.greatdayhr.com/letter-template/parseTemplate"

        payload_generate = {
            "templateCode": template_code,
            "empIds": [self.employee_id.x_id_gd],
            "notes": self.reason or "",
            "signeeIds": [],
            "numberingPatternId": "-",
            "dueDate": fields.Date.today().strftime("%Y-%m-%d")
        }

        sha1_hash_letter = generate_x_gd_params(payload_generate)

        headers = {"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_letter}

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

            if msg.lower() == "employee not found!":
                need_retry = True


            # # GD standard error "sorry something went wrong"
            # if "Employee not found!" in msg.lower() or "general-" in msg:
            #     need_retry = True

        # ---------------------------
        # RETRY LOGIC (switch company)
        # ---------------------------

        if need_retry:
            # Call your helper function
            self._gd_switch_company(auth_token, company_id=self._gd_letter_company_id(LetterTemplate.name))

            sha1_hash_d = generate_x_gd_params(discipline_payload)

            discipline_res = requests.post(
                discipline_url,
                json=discipline_payload,
                headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_d}
            )

            gen_res = requests.post(gen_url, json=payload_generate, headers=headers)


        # ---------------------------
        # FINAL VALIDATION
        # ---------------------------
        if gen_res.status_code not in (200, 201):
            raise UserError(f"Failed to generate letter: {gen_res.text}")

        # -----------------------------------------------
        # 4. GET GENERATED LETTER ID (seqId)
        # -----------------------------------------------
        history_url = "https://enterprise3.greatdayhr.com/letter-template/getTemplateHistory?page=1&limit=20"

        payload_history = {
            "search": "",
            "generatedBy": "",
            "startDate": "",
            "endDate": "",
            "status": "generated"
        }

        sha1_hash_history = generate_x_gd_params(payload_history)

        hist_res = requests.post(
            history_url,
            json=payload_history,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_history}
        )

        if hist_res.status_code not in (200, 201):
            raise UserError(f"Failed to fetch generated letter: {hist_res.text}")

        hist_json = hist_res.json()
        data_list = hist_json.get("data", [])

        if not data_list:
            raise UserError("Generated letter not found in GreatDay history.")

        latest_letter = data_list[0]
        header_id = latest_letter.get("seqId")

        if not header_id:
            raise UserError("GreatDay response missing seqId (headerId).")

        # -----------------------------------------------
        # 5. PUBLISH LETTER
        # -----------------------------------------------

        publish_url = "https://enterprise3.greatdayhr.com/letter-template/publishAll"

        payload_publish = {
            "templateCode": template_code,
            "headerId": header_id,
            "reason": "Please check and sign your warning letter."
        }

        sha1_hash_publish = generate_x_gd_params(payload_publish)


        publish_res = requests.put(
            publish_url,
            json=payload_publish,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_publish}
        )

        if publish_res.status_code not in (200, 201):
            raise UserError(f"Failed to publish letter: {publish_res.text}")

        self._log_workflow_chatter(
            _("GreatDay SP data updated, discipline added, letter generated and published successfully.")
        )
        
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("GreatDay SP data updated, discipline added, letter generated and published successfully."),
                "sticky": False,
                "type": "success",  # success, warning, danger
            },
        }
    
    def _gd_switch_company(self, auth_token, company_id=None, session=None):
        session = session or requests.Session()
        self.ensure_one()
        if not company_id:
            template = self.env["hr.greatday.letter"].search([("name", "=", "Warning Letter")], limit=1)
            company_id = self._gd_letter_company_id(template.name)

        switch_url = f"https://enterprise3.greatdayhr.com/auth/switchCompany?companyId={company_id}"
        return session.get(
            switch_url,
            headers={"Authorization": auth_token},
            timeout=30,
        )
