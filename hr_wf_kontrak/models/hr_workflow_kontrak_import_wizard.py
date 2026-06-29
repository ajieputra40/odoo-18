# -*- coding: utf-8 -*-
import base64
import csv
import io
from datetime import datetime

from odoo import fields, models, _
from odoo.exceptions import UserError


class HrWorkflowKontrakImportWizard(models.TransientModel):
    _name = "hr.workflow.kontrak.import.wizard"
    _description = "Import Kontrak Workflow"

    file_data = fields.Binary(string="CSV File", required=True)
    file_name = fields.Char()
    default_template_id = fields.Many2one(
        "hr.greatday.letter",
        string="Default PKWT Template",
        domain="[('code_type', '=', 'contract_extension')]",
        help="Dipakai bila kolom template_code pada CSV kosong.",
    )
    mark_as_done = fields.Boolean(
        string="Mark Imported Records as Done",
        default=True,
        help="Jika aktif, workflow hasil import akan langsung dibuat status Done agar siap generate PKWT.",
    )
    auto_generate_pkwt = fields.Boolean(
        string="Queue PKWT Generation on GreatDay",
        help="Jika aktif, setelah record berhasil dibuat/update dan status Done, sistem akan memasukkan generate PKWT ke queue cron.",
    )
    update_existing = fields.Boolean(
        string="Update Existing Contract Workflow",
        default=True,
        help="Jika aktif, sistem akan update record kontrak yang sudah ada untuk employee dan periode yang sama.",
    )

    def action_download_template(self):
        self.ensure_one()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "employee_nik",
            "contract_number_gd",
            "next_start",
            "next_end",
            "route_type",
            "template_code",
            "l1_note",
            "l2_note",
            "ir_note",
        ])
        writer.writerow([
            "1312345",
            "PKWT-2026-001",
            "2026-07-01",
            "2027-06-30",
            "cogs",
            "PKWT_CONTRACT_EXT",
            "Bulk import by IR",
            "",
            "Prepared from contract list",
        ])
        attachment = self.env["ir.attachment"].create({
            "name": "kontrak_bulk_import_template.csv",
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

    def _parse_date(self, value, label, row_number):
        value = self._clean(value)
        if not value:
            return False
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
        raise UserError(_("Row %(row)s: %(label)s must use YYYY-MM-DD or DD-MM-YYYY format.") % {
            "row": row_number,
            "label": label,
        })

    def _find_employee(self, nik, row_number):
        employee = self.env["hr.employee"].search([
            ("x_nik_karyawan", "=", nik),
            ("active", "=", True),
        ], limit=1)
        if not employee:
            raise UserError(_("Row %(row)s: employee with NIK '%(nik)s' was not found.") % {
                "row": row_number,
                "nik": nik,
            })
        return employee

    def _find_template(self, template_code, row_number):
        if template_code:
            template = self.env["hr.greatday.letter"].search([
                ("template_code", "=", template_code),
                ("code_type", "=", "contract_extension"),
            ], limit=1)
            if not template:
                raise UserError(_("Row %(row)s: template_code '%(code)s' was not found.") % {
                    "row": row_number,
                    "code": template_code,
                })
            return template
        return self.default_template_id

    def _resolve_route_type(self, raw_value, employee, row_number):
        route_type = self._clean(raw_value).lower()
        if route_type:
            if route_type not in ("sgna", "cogs"):
                raise UserError(_("Row %(row)s: route_type must be 'sgna' or 'cogs'.") % {
                    "row": row_number,
                })
            return route_type
        return employee.x_cost_center or "cogs"

    def _find_existing_workflow(self, employee, next_start, next_end):
        return self.env["hr.workflow.kontrak"].search([
            ("employee_id", "=", employee.id),
            ("next_start", "=", next_start),
            ("next_end", "=", next_end),
            ("state", "!=", "cancel"),
        ], limit=1, order="id desc")

    def _prepare_vals(self, row, row_number):
        employee_nik = self._required(row, "employee_nik", row_number)
        contract_number_gd = self._required(row, "contract_number_gd", row_number)
        next_start = self._parse_date(self._required(row, "next_start", row_number), "next_start", row_number)
        next_end = self._parse_date(self._required(row, "next_end", row_number), "next_end", row_number)

        if next_end < next_start:
            raise UserError(_("Row %(row)s: next_end cannot be earlier than next_start.") % {
                "row": row_number,
            })

        employee = self._find_employee(employee_nik, row_number)
        template = self._find_template(self._clean(row.get("template_code")), row_number)
        route_type = self._resolve_route_type(row.get("route_type"), employee, row_number)

        vals = {
            "employee_id": employee.id,
            "contract_number_gd": contract_number_gd,
            "next_start": next_start,
            "next_end": next_end,
            "route_type": route_type,
            "pkwt_template_id": template.id if template else False,
            "l1_note": self._clean(row.get("l1_note")),
            "l2_note": self._clean(row.get("l2_note")),
            "ir_note": self._clean(row.get("ir_note")),
        }
        if self.mark_as_done:
            vals.update({
                "state": "done",
                "api_status": "ok",
            })
        return employee, next_start, next_end, vals

    def action_import(self):
        self.ensure_one()
        if self.auto_generate_pkwt and not self.mark_as_done:
            raise UserError(_("Queue PKWT Generation requires 'Mark Imported Records as Done' to be enabled."))

        content = base64.b64decode(self.file_data or b"")
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UserError(_("The file must be a UTF-8 CSV file.")) from exc

        reader = csv.DictReader(io.StringIO(text))
        required_columns = {"employee_nik", "contract_number_gd", "next_start", "next_end"}
        missing = required_columns - set(reader.fieldnames or [])
        if missing:
            raise UserError(_("Missing required CSV columns: %s") % ", ".join(sorted(missing)))

        Kontrak = self.env["hr.workflow.kontrak"].with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )

        created = 0
        updated = 0
        queued = 0
        errors = []

        for row_number, row in enumerate(reader, start=2):
            if not any(self._clean(value) for value in row.values()):
                continue

            try:
                with self.env.cr.savepoint():
                    employee, next_start, next_end, vals = self._prepare_vals(row, row_number)
                    workflow = self._find_existing_workflow(employee, next_start, next_end) if self.update_existing else False

                    if workflow:
                        workflow.write(vals)
                        record = workflow
                        updated += 1
                    else:
                        vals["name"] = self.env["ir.sequence"].next_by_code("hr.workflow.kontrak") or "/"
                        record = Kontrak.create(vals)
                        created += 1

                    record.message_post(
                        body=record._wf_message_with_timestamp(
                            _("Imported from bulk kontrak list by %s.") % self.env.user.name
                        ),
                        subtype_xmlid="mail.mt_note",
                    )

                    if self.auto_generate_pkwt:
                        if not record.pkwt_template_id:
                            raise UserError(_("Row %(row)s: no PKWT template is set for queue generation.") % {
                                "row": row_number,
                            })
                        record.action_enqueue_pkwt_generation()
                        queued += 1
            except Exception as exc:
                errors.append(_("Row %(row)s: %(error)s") % {
                    "row": row_number,
                    "error": str(exc),
                })

        if not created and not updated and not errors:
            raise UserError(_("No kontrak rows were imported."))

        message_lines = [
            _("Created: %s") % created,
            _("Updated: %s") % updated,
            _("PKWT Queued: %s") % queued,
            _("Failed: %s") % len(errors),
        ]
        if errors:
            message_lines.append("")
            message_lines.extend(errors[:20])
            if len(errors) > 20:
                message_lines.append(_("... and %s more errors") % (len(errors) - 20))

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Kontrak Import Finished"),
                "message": "\n".join(message_lines),
                "type": "warning" if errors else "success",
                "sticky": bool(errors),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
