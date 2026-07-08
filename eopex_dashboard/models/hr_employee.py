from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _build_eopex_history_lines(self, requests, request_types=None):
        history_lines = []
        filtered_requests = requests.filtered(lambda req: not request_types or req.request_type in request_types)
        selection = dict(self.env["aventis.opex.request"]._fields["request_type"].selection)
        for rec in filtered_requests:
            approval_date = rec.l2_approved_date or rec.l1_approved_date or rec.create_date
            if rec.state in ("approved", "settlement_returned", "settlement_submitted", "completed"):
                history_lines.append({
                    "request_name": rec.name,
                    "project_code": rec.project_code,
                    "request_type": selection.get(rec.request_type, rec.request_type),
                    "direction": "Masuk",
                    "direction_color": "#198754",
                    "amount": rec.request_amount,
                    "date": fields.Datetime.to_string(approval_date) if approval_date else "-",
                })
            if rec.state in ("settlement_submitted", "completed"):
                out_date = rec.settlement_submitted_date or rec.reviewed_date or rec.write_date
                history_lines.append({
                    "request_name": rec.name,
                    "project_code": rec.project_code,
                    "request_type": selection.get(rec.request_type, rec.request_type),
                    "direction": "Keluar",
                    "direction_color": "#dc3545",
                    "amount": rec.request_amount,
                    "date": fields.Datetime.to_string(out_date) if out_date else "-",
                })
        history_lines.sort(key=lambda item: item["date"] or "", reverse=True)
        return history_lines[:10]

    @api.model
    def get_eopex_dashboard_data(self):
        user = self.env.user
        employee = user.employee_id
        requests = self.env["aventis.opex.request"].sudo().search(
            [("requester_user_id", "=", user.id)],
            order="write_date desc, id desc",
        )
        current_balance = sum(requests.filtered(lambda req: req.state in ("approved", "settlement_returned")).mapped("request_amount"))
        total_fuel = sum(
            requests.filtered(
                lambda req: req.request_type in ("fuel_vehicle_request", "fuel_genset_request")
                and req.state in ("approved", "settlement_returned", "settlement_submitted", "completed")
            ).mapped("request_amount")
        )
        return {
            "employee_name": employee.name if employee else user.name,
            "project_name": employee.project_name if employee else False,
            "project_code": employee.project_code if employee else False,
            "current_balance": current_balance,
            "total_fuel": total_fuel,
            "request_count": len(requests),
            "pending_count": len(requests.filtered(lambda req: req.state in ("submitted", "l1_approved", "settlement_submitted"))),
            "value_history": self._build_eopex_history_lines(requests),
            "fuel_history": self._build_eopex_history_lines(
                requests,
                request_types={"fuel_vehicle_request", "fuel_genset_request"},
            ),
            "can_open_my_requests": user.has_group("aventis_e_opex.group_aventis_e_opex_field_team"),
            "can_open_settlement": user.has_group("aventis_e_opex.group_aventis_e_opex_field_team"),
            "can_open_notification": user.has_group("aventis_e_opex.group_aventis_e_opex_field_team"),
            "can_open_all_requests": user.has_group("aventis_e_opex.group_aventis_e_opex_admin"),
            "can_open_admin_queue": user.has_group("aventis_e_opex.group_aventis_e_opex_admin"),
            "can_open_l2_queue": user.has_group("aventis_e_opex.group_aventis_e_opex_l2"),
        }
