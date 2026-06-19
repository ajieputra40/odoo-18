# -*- coding: utf-8 -*-
import base64
import csv
import io

from odoo import fields, models, _
from odoo.exceptions import UserError


class MppPositionImportWizard(models.TransientModel):
    _name = "mpp.position.import.wizard"
    _description = "Import MPP Position Plan"

    project_id = fields.Many2one("project.master", required=True, readonly=True)
    file_data = fields.Binary(string="CSV File")
    file_name = fields.Char()

    def action_download_template(self):
        self.ensure_one()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "department",
            "designation",
            "position",
            "employment_type",
            "recruiter",
            "requested_qty",
            "budget_per_head",
            "gross_budget_per_head",
            "sla_days",
            "notes",
        ])
        writer.writerow([
            "IT",
            "Software Engineer",
            "Backend Developer",
            "contract",
            "EMP001",
            "2",
            "10000000",
            "13000000",
            self.project_id.mpp_sla_days or 30,
            "Need Python/Odoo skill",
        ])
        attachment = self.env["ir.attachment"].create({
            "name": "mpp_position_plan_template.csv",
            "type": "binary",
            "datas": base64.b64encode(output.getvalue().encode("utf-8")),
            "mimetype": "text/csv",
            "res_model": self._name,
            "res_id": self.id,
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % attachment.id,
            "target": "self",
        }

    def _clean(self, value):
        return (value or "").strip()

    def _required(self, row, key, row_number):
        value = self._clean(row.get(key))
        if not value:
            raise UserError(_("Row %(row)s: column '%(column)s' is required.") % {
                "row": row_number,
                "column": key,
            })
        return value

    def _find_one(self, model, domain, label, row_number):
        record = self.env[model].search(domain, limit=1)
        if not record:
            raise UserError(_("Row %(row)s: %(label)s was not found.") % {
                "row": row_number,
                "label": label,
            })
        return record

    def _parse_float(self, value, label, row_number):
        value = self._clean(value).replace(",", "")
        if not value:
            return 0.0
        try:
            return float(value)
        except ValueError as exc:
            raise UserError(_("Row %(row)s: %(label)s must be a number.") % {
                "row": row_number,
                "label": label,
            }) from exc

    def _parse_int(self, value, label, row_number, default=0):
        value = self._clean(value)
        if not value:
            return default
        try:
            return int(float(value))
        except ValueError as exc:
            raise UserError(_("Row %(row)s: %(label)s must be a whole number.") % {
                "row": row_number,
                "label": label,
            }) from exc

    def _find_employee(self, value, row_number):
        value = self._clean(value)
        if not value:
            return False
        domain = [
            "|", "|",
            ("name", "ilike", value),
            ("work_email", "=", value),
            ("user_id.login", "=", value),
        ]
        if "x_nik_karyawan" in self.env["hr.employee"]._fields:
            domain = ["|", ("x_nik_karyawan", "=", value)] + domain
        return self._find_one("hr.employee", domain, _("Recruiter '%s'") % value, row_number)

    def _prepare_line_vals(self, row, row_number):
        department_name = self._required(row, "department", row_number)
        position_name = self._required(row, "position", row_number)
        requested_qty = self._parse_int(self._required(row, "requested_qty", row_number), "requested_qty", row_number)
        budget_per_head = self._parse_float(self._required(row, "budget_per_head", row_number), "budget_per_head", row_number)
        gross_budget_per_head = self._parse_float(row.get("gross_budget_per_head"), "gross_budget_per_head", row_number)

        department = self._find_one("hr.department", [("name", "ilike", department_name)], _("Department '%s'") % department_name, row_number)
        position = self._find_one("hr.job", [("name", "ilike", position_name)], _("Position '%s'") % position_name, row_number)

        designation = False
        designation_value = self._clean(row.get("designation"))
        if designation_value:
            designation = self._find_one(
                "hr.designation",
                ["|", ("name", "ilike", designation_value), ("code", "=", designation_value)],
                _("Designation '%s'") % designation_value,
                row_number,
            )

        employment_type = self._clean(row.get("employment_type")) or "contract"
        allowed_types = dict(self.env["project.master.position.line"]._fields["employment_type"].selection)
        if employment_type not in allowed_types:
            raise UserError(_("Row %(row)s: employment_type must be one of %(values)s.") % {
                "row": row_number,
                "values": ", ".join(allowed_types),
            })

        recruiter = self._find_employee(row.get("recruiter"), row_number)

        return {
            "project_id": self.project_id.id,
            "department_id": department.id,
            "designation_id": designation.id if designation else False,
            "job_id": position.id,
            "employment_type": employment_type,
            "recruiter_id": recruiter.id if recruiter else False,
            "requested_qty": requested_qty,
            "budget_per_head": budget_per_head,
            "gross_budget_per_head": gross_budget_per_head,
            "line_sla_days": self.project_id.mpp_sla_days,
            "note": self._clean(row.get("notes")),
        }

    def action_import(self):
        self.ensure_one()
        if not self.file_data:
            raise UserError(_("Please upload a CSV file."))

        content = base64.b64decode(self.file_data)
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UserError(_("The file must be a UTF-8 CSV file.")) from exc

        reader = csv.DictReader(io.StringIO(text))
        required_columns = {"department", "position", "requested_qty", "budget_per_head"}
        missing = required_columns - set(reader.fieldnames or [])
        if missing:
            raise UserError(_("Missing required CSV columns: %s") % ", ".join(sorted(missing)))

        created = self.env["project.master.position.line"]
        for row_number, row in enumerate(reader, start=2):
            if not any(self._clean(value) for value in row.values()):
                continue
            created |= self.env["project.master.position.line"].create(self._prepare_line_vals(row, row_number))

        if not created:
            raise UserError(_("No position lines were imported."))

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Import Complete"),
                "message": _("%s position plan lines imported.") % len(created),
                "type": "success",
                "sticky": False,
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
