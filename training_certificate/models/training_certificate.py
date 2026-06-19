from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime
import qrcode
import io
import base64
import logging
from odoo.exceptions import ValidationError


_logger = logging.getLogger(__name__) 

class TrainingCertificate(models.Model):
    _name = 'training.certificate'
    _description = 'Training Certificate'
    _inherit = ['mail.thread']

    participant_name = fields.Char(string="Nama Lengkap")
    participant_email = fields.Char(string="Email Penerima")
    participant_birthplace = fields.Char(string="Tempat Lahir")
    participant_birthdate = fields.Date(string="Tanggal Lahir")
    participant_nik = fields.Char(string="No. KTP")
    participant_phone = fields.Char(string="No. Telepon")
    participant_school = fields.Char(string="Nama Sekolah / Perguruan Tinggi")
    participant_major = fields.Char(string="Jurusan")
    training_company = fields.Char(string="Perusahaan Training")
    certificate_number = fields.Char(string="No. Sertifikat", readonly=True, copy=False)
    training_batch = fields.Integer(string="Batch Training")

    training_date_start = fields.Date(string="Tanggal Mulai Training")
    training_date_end = fields.Date(string="Tanggal Selesai Training")
    training_score = fields.Char(string="Nilai Training")
    training_result = fields.Char(string="Hasil Training", readonly=True)

    certificate_type = fields.Selection([
        ('telecommunication', 'Telecommunication Training'),
        ('first_aid', 'First Aid Training'),
        ('basic_electrical', 'Basic Electrical Training')
    ], string="Certificate Type")

    company_name = fields.Char()
    location = fields.Char()
    training_date = fields.Date(string="Tanggal Training")

    valid_until = fields.Date(
        string="Tanggal Valid Sertifikat",
        tracking=True,
        help="Tanggal valid sertifikat untuk digunakan."
    )

    certificate_release_date = fields.Date(
        string="Tanggal Sertifikat Diberikan",
        tracking=True,
        help="Tanggal ketika sertifikat ini resmi diberikan ke peserta."
    )

    participant_image = fields.Binary(string="Foto")
    qr_code_url = fields.Char(string="QR Code URL", readonly=True)
    qr_image = fields.Binary("QR Code Image", compute="_compute_qr_image", store=False)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Certificate Sent')
    ], default='draft', string="Status", tracking=True)

    @api.depends('qr_code_url')
    def _compute_qr_image(self):
        for rec in self:
            if rec.qr_code_url:
                qr = qrcode.make(rec.qr_code_url)
                buffer = io.BytesIO()
                qr.save(buffer, format='PNG')
                qr_image_base64 = base64.b64encode(buffer.getvalue())
                rec.qr_image = qr_image_base64
            else:
                rec.qr_image = False

    @api.model
    def create(self, vals):
        cert_type = vals.get('certificate_type')
        seq = '/'
        prefix = 'T'  # Default prefix for telecommunication

        # --- Get sequence and define prefix
        if cert_type == 'telecommunication':
            seq = self.env['ir.sequence'].next_by_code('training.certificate') or '00000'
            prefix = 'T'  # Will be used as T0000001
        elif cert_type == 'first_aid':
            seq = self.env['ir.sequence'].next_by_code('training.certificate.first_aid')
            prefix = 'FA'
        elif cert_type == 'basic_electrical':
            seq = self.env['ir.sequence'].next_by_code('training.certificate.basic_electrical')
            prefix = 'BE'

        # --- Determine date
        training_date_start = vals.get('training_date_start')
        if training_date_start:
            dt = fields.Date.from_string(training_date_start)
        else:
            dt = datetime.today()
        date_part = dt.strftime('%d%m%y')

        # --- Determine batch
        batch_number = vals.get('training_batch') or 1
        batch_str = str(batch_number).zfill(7)

        # --- Compose certificate number
        if cert_type == 'telecommunication':
            cert_number = f"{seq}/T{batch_str}/PMT-HUP/{date_part}"
        else:
            cert_number = f"{seq}/{prefix}{batch_str}/PMT-HUP/{date_part}"

        vals['certificate_number'] = cert_number

        # --- Optional: compute result
        if vals.get('training_score'):
            vals['training_result'] = self._compute_training_result(vals['training_score'])

        return super().create(vals)

    def action_generate_and_send(self):
        for rec in self:
            # base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            rec.qr_code_url = f"https://portal.pmt.co.id/certificate/validate/{rec.id}"
            rec.certificate_release_date = fields.Date.today()
            rec._compute_qr_image()

            try:
                template = self.env.ref('training_certificate.mail_template_certificate')
                mail_id = template.send_mail(rec.id, force_send=True)

                if mail_id:
                    rec.message_post(body="✅ Sertifikat berhasil dikirim ke email peserta.")
                    _logger.info(f"[CERTIFICATE] Email sent successfully for certificate {rec.certificate_number} to {rec.participant_email}")
                else:
                    rec.message_post(body="⚠️ Gagal mengirim email sertifikat.")
                    _logger.warning(f"[CERTIFICATE] Email sending failed (no mail ID) for {rec.certificate_number} to {rec.participant_email}")

            except Exception as e:
                rec.message_post(body=f"❌ Terjadi error saat mengirim email: {str(e)}")
                _logger.error(f"[CERTIFICATE] Exception while sending email for {rec.certificate_number}: {str(e)}")

            rec.state = 'sent'

    def _compute_training_result(self, score_str):
        try:
            score = int(score_str)
        except (ValueError, TypeError):
            return "Nilai Tidak Valid"

        if 60 <= score <= 70:
            return "Cukup"
        elif 71 <= score <= 90:
            return "Baik"
        elif 91 <= score <= 100:
            return "Sangat Baik"
        return "Nilai Tidak Valid"

    def write(self, vals):
        if 'training_score' in vals:
            vals['training_result'] = self._compute_training_result(vals['training_score'])

        # vals['state'] = 'draft'

        return super().write(vals)
    

    def action_print_certificate(self):
        self.ensure_one()
        if self.certificate_type == 'telecommunication':
            report_name = 'training_certificate.report_certificate_telecom'
        elif self.certificate_type == 'first_aid':
            report_name = 'training_certificate.report_certificate_first_aid'
        elif self.certificate_type == 'basic_electrical':
            report_name = 'training_certificate.report_certificate_basic_electrical'
        else:
            raise ValidationError(_("Unknown certificate type."))

        return self.env.ref(f'training_certificate.action_report_certificate_{self.certificate_type}').report_action(self)