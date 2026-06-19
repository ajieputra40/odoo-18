from odoo import http
from odoo.http import request
import base64
import logging

_logger = logging.getLogger(__name__)

class RecruitmentController(http.Controller):

    @http.route('/recruitment/apply', type='http', auth='public', website=True)
    def recruitment_form(self, recruiter_nik=None, access_token=None, **kwargs):
        recruiter_group = request.env.ref('recruitment_portal_form.hr_recruitment_role')
        recruiters = request.env['hr.employee'].sudo().search([
            ('user_id.groups_id', 'in', [recruiter_group.id])
        ])
        project_codes = request.env['hr.project.code'].sudo().search([('active', '=', True)])
        recruitment_record = None
        
        # Find recruiter with the given x_nik_karyawan
        selected_recruiter_id = None
        if access_token:
            recruitment_record = request.env['hr.recruitment.external'].sudo().search([
                ('access_token', '=', access_token)
            ], limit=1)
            if recruitment_record and recruitment_record.recruiter_id:
                selected_recruiter_id = recruitment_record.recruiter_id.id
        if recruiter_nik:
            recruiter = request.env['hr.employee'].sudo().search([
                ('x_nik_karyawan', '=', recruiter_nik)
            ], limit=1)
            if recruiter:
                selected_recruiter_id = recruiter.id

        if recruitment_record and recruitment_record.recruiter_id:
            recruiters |= recruitment_record.recruiter_id
        elif selected_recruiter_id:
            selected_recruiter = request.env['hr.employee'].sudo().browse(selected_recruiter_id)
            if selected_recruiter.exists():
                recruiters |= selected_recruiter

        return request.render('recruitment_portal_form.form_template', {
            'recruiters': recruiters,
            'project_codes': project_codes,
            'selected_recruiter_id': selected_recruiter_id,
            'recruitment_record': recruitment_record,
        })

    # @http.route('/recruitment/submit', type='http', auth='public', website=True, methods=['POST'])
    # def submit_form(self, **post):
    #     uploaded_fields = [
    #         'ktp_attachment', 'kk_attachment', 'photo_passport', 'bank_book_attachment',
    #         'commitment_letter', 'cv_file', 'npwp_file', 'skck_file', 'sim_a_b1_file',
    #         'sim_c_file', 'health_certificate', 'drug_free_letter',
    #         'bpjs_kesehatan_card', 'bpjs_ketenagakerjaan_card'
    #     ]

    #     values = post.copy()
        
    #     # Convert recruiter_id to integer
    #     recruiter_id = post.get('recruiter_id')
    #     if recruiter_id:
    #         values['recruiter_id'] = int(recruiter_id)

    #     # Handle uploaded files
    #     for field in uploaded_fields:
    #         file = request.httprequest.files.get(field)
    #         if file:
    #             values[field] = base64.b64encode(file.read()).decode('utf-8')
    #         else:
    #             values[field] = False

    #     request.env['hr.recruitment.external'].sudo().create(values)
    #     return request.render('recruitment_portal_form.thank_you')

    @http.route('/recruitment/submit', type='http', auth='public', website=True, methods=['POST'])
    def submit_form(self, **post):
        uploaded_fields = [
            'ktp_attachment', 'kk_attachment', 'photo_passport', 'bank_book_attachment',
            'commitment_letter', 'cv_file', 'npwp_file', 'skck_file', 'sim_a_b1_file',
            'sim_c_file', 'health_certificate', 'drug_free_letter',
            'bpjs_kesehatan_card', 'bpjs_ketenagakerjaan_card'
        ]

        values = post.copy()

        # 1) Normalize recruiter_id
        recruiter_id = post.get('recruiter_id')
        if recruiter_id:
            try:
                values['recruiter_id'] = int(recruiter_id)
            except Exception:
                values['recruiter_id'] = False

        project_code_id = post.get('project_code_id')
        if project_code_id:
            try:
                values['project_code_id'] = int(project_code_id)
            except Exception:
                values['project_code_id'] = False
        else:
            values['project_code_id'] = False

        salary_replacement = post.get('salary_replacement')
        if salary_replacement not in (None, ''):
            try:
                values['salary_replacement'] = float(salary_replacement)
            except Exception:
                values['salary_replacement'] = 0.0
        else:
            values['salary_replacement'] = 0.0

        # 2) Read rehire inputs from website form
        # Expecting <select name="is_rehire">yes/no</select> and <textarea name="rehire_note">
        is_rehire_raw = (post.get('is_rehire') or '').strip().lower()
        values['is_rehire'] = True if is_rehire_raw == 'yes' else False
        values['rehire_note'] = post.get('rehire_note') or False

        # 3) Auto-check rehire against hr.employee
        nik_ktp = (post.get('nik_ktp') or '').strip()
        email = (post.get('email') or '').strip().lower()

        domain = ['|', '|', '|',
                  ('identification_id', '=', nik_ktp),
                  ('x_nik_karyawan', '=', nik_ktp),
                  ('work_email', '=', email),
                  ('private_email', '=', email)]
        emp = request.env['hr.employee'].sudo().search(domain, limit=1)

        # Keep only fields that exist on hr.recruitment.external
        values['rehire_match_employee_id'] = emp.id if emp else False

        # 4) Handle file uploads
        for field in uploaded_fields:
            file = request.httprequest.files.get(field)
            if file:
                values[field] = base64.b64encode(file.read()).decode('utf-8')
            else:
                values[field] = False

        access_token = post.get('access_token')
        recruitment_record = None
        if access_token:
            recruitment_record = request.env['hr.recruitment.external'].sudo().search([
                ('access_token', '=', access_token)
            ], limit=1)

        if recruitment_record:
            if not values.get('recruiter_id') and recruitment_record.recruiter_id:
                values['recruiter_id'] = recruitment_record.recruiter_id.id
            recruitment_record.write(values)
        else:
            request.env['hr.recruitment.external'].sudo().create(values)
        return request.render('recruitment_portal_form.thank_you')
