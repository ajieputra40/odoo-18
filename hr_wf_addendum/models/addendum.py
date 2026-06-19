# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date

class HrWorkflowAddendum(models.Model):
    _name = "hr.workflow.addendum"
    _description = "Addendum Workflow"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    # Basics
    name = fields.Char(default="/", readonly=True, copy=False, tracking=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("l1", "L1 Review"),
        ("l2", "L2 Review"),
        ("ir_or_payroll", "IR/Payroll Review"),
        ("hr_mgr_or_hod", "HR Manager/HOD"),
        ("ir_final", "IR Final"),
        ("done", "Done"),
        ("cancel", "Cancelled"),
    ], default="draft", tracking=True)

    requester_id = fields.Many2one("res.users", default=lambda s: s.env.user, index=True, tracking=True)
    employee_id  = fields.Many2one("hr.employee", required=True, tracking=True)
    employee_nik = fields.Char(related="employee_id.x_nik_karyawan", string="NIK Karyawan", store=False, readonly=True)
    company_id   = fields.Many2one(related="employee_id.company_id", store=True, readonly=True)

    # Route detection: SG&A vs COGS (from x_project_code)
    # route_type = fields.Selection([("sgna","SG&A"), ("cogs","COGS")],
    #                               compute="_compute_route", store=True)
    
    route_type = fields.Selection([("sgna","SG&A"), ("cogs","COGS")],
                                  store=True)

    # Approver chain
    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)
    l2_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    # Groups (everyone in these groups can act on their step)
    payroll_group_id   = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_exit_clearance.group_payroll", raise_if_not_found=False))
    ir_group_id        = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False))
    hr_manager_group_id= fields.Many2one("res.groups", default=lambda s: s.env.ref("hr.group_hr_manager", raise_if_not_found=False))
    hr_hod_group_id    = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_kontrak.group_hod", raise_if_not_found=False))

    # Business fields (example set—adapt to your templates/API)
    effective_date   = fields.Date(required=True, tracking=True)
    change_summary   = fields.Text("Change Summary (Comp/Title/Terms)", tracking=True)
    salary_change    = fields.Boolean("Changes Salary Package?")
    project_code     = fields.Char("Project Code", tracking=True)

    l1_note = fields.Text("L1 Notes")
    l2_note = fields.Text("L2 Notes")
    mid_note = fields.Text("IR/Payroll Notes")
    hr_note = fields.Text("HR Mgr/HOD Notes")
    ir_final_note = fields.Text("IR Final Notes")

    # Output
    letter_generated = fields.Boolean("Letter Generated", readonly=True)
    letter_date      = fields.Date(readonly=True)

    # Create guards: only IR or L1 (direct manager of employee)
    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            if rec.name == "/":
                rec.name = rec.env["ir.sequence"].next_by_code("hr.workflow.addendum") or "/"
            if not rec._user_is_ir() and not rec._user_is_l1_of(rec.employee_id):
                raise UserError(_("Only IR or the employee's L1 can create an addendum."))
        return recs

    # Chain
    @api.depends("employee_id", "employee_id.parent_id", "employee_id.parent_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            l1_emp = rec.employee_id.parent_id
            l2_emp = l1_emp.parent_id if l1_emp else False
            rec.l1_user_id = l1_emp.user_id.id if l1_emp and l1_emp.user_id else False
            rec.l2_user_id = l2_emp.user_id.id if l2_emp and l2_emp.user_id else False

    # # Route detection (COGS in x_project_code → COGS, else SG&A)
    # @api.depends("employee_id", "employee_id.x_project_code")
    # def _compute_route(self):
    #     for rec in self:
    #         txt = (rec.employee_id.x_project_code or "").upper()
    #         rec.route_type = "cogs" if "COGS" in txt else "sgna"

    # ---- Flow actions
    def action_submit_l1(self):
        # creator can submit; if creator is IR, still pass through L1
        if self.env.user not in self.mapped("requester_id") and not self._user_is_ir():
            raise UserError(_("Only the requester or IR can submit to L1."))
        self.write({"state": "l1"})

    def action_l1_approve(self):
        self._ensure_user_is(self.mapped("l1_user_id"))
        self.write({"state": "l2"})

    def action_l2_approve(self):
        self._ensure_user_is(self.mapped("l2_user_id"))
        self.write({"state": "ir_or_payroll"})

    def action_mid_approve(self):
        # IR for COGS, Payroll for SG&A
        for rec in self:
            if rec.route_type == "cogs":
                if not rec._user_is_ir():
                    raise UserError(_("Only IR may approve this step for COGS."))
            else:
                if not rec._user_in_group(rec.payroll_group_id):
                    raise UserError(_("Only Payroll may approve this step for SG&A."))
        self.write({"state": "hr_mgr_or_hod"})

    def action_hr_approve(self):
        # HR Manager for COGS, HR HOD for SG&A
        for rec in self:
            if rec.route_type == "cogs":
                if not rec._user_in_group(rec.hr_manager_group_id):
                    raise UserError(_("Only HR Manager may approve this step for COGS."))
            else:
                if not rec._user_in_group(rec.hr_hod_group_id):
                    raise UserError(_("Only HR HOD may approve this step for SG&A."))
        self.write({"state": "ir_final"})

    def action_ir_finalize(self):
        if not self._user_is_ir():
            raise UserError(_("Only IR may finalize and generate the addendum letter."))
        # generate letter
        self._generate_letter()
        self.write({"state": "done"})
        # auto-send email if you like:
        template = self.env.ref("hr_wf_addendum.mail_tmpl_addendum_letter", raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
        return True

    def action_cancel(self):
        self.write({"state": "cancel"})

    # ---- Output helpers
    def action_print_letter(self):
        return self.env.ref("hr_wf_addendum.action_report_addendum").report_action(self)

    def _generate_letter(self):
        self.write({"letter_generated": True, "letter_date": date.today()})
        # nothing else required if you use the report action on demand

    # ---- Guards
    def _user_is_ir(self):
        grp = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        return bool(grp and grp in self.env.user.groups_id)

    def _user_in_group(self, group):
        return bool(group and group in self.env.user.groups_id)

    def _user_is_l1_of(self, employee):
        my_emp = self.env["hr.employee"].search([("user_id","=",self.env.user.id)], limit=1)
        return bool(my_emp and employee.parent_id and employee.parent_id.id == my_emp.id)
    
    def _ensure_user_is(self, users):
        if self.env.user not in users:
            raise UserError(_("You are not allowed to perform this action."))
