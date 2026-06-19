from odoo import http
from odoo.http import request

class CertificateController(http.Controller):

    @http.route('/certificate/download/<int:certificate_id>', type='http', auth='public', website=True)
    def download_certificate_pdf(self, certificate_id, **kwargs):
        certificate = request.env['training.certificate'].sudo().browse(certificate_id)
        if not certificate.exists():
            return request.make_response(
                "<h1>404 - Sertifikat tidak ditemukan</h1><p>Mohon periksa kembali tautan atau hubungi admin.</p>",
                headers=[('Content-Type', 'text/html')]
            )

        try:
            # Select report based on certificate_type
            report_mapping = {
                'telecommunication': 'training_certificate.action_report_certificate_telecommunication',
                'first_aid': 'training_certificate.action_report_certificate_first_aid',
                'basic_electrical': 'training_certificate.action_report_certificate_basic_electrical',
            }

            report_xml_id = report_mapping.get(certificate.certificate_type)

            if not report_xml_id:
                return request.make_response(
                    f"<h1>Jenis sertifikat tidak dikenali</h1><p>certificate_type: {certificate.certificate_type}</p>",
                    headers=[('Content-Type', 'text/html')]
                )

            # Render selected report
            pdf, _ = request.env['ir.actions.report']._render_qweb_pdf(report_xml_id, [certificate.id])
            filename = f"Certificate-{certificate.certificate_number or certificate.id}.pdf"

            return request.make_response(pdf, [
                ('Content-Type', 'application/pdf'),
                ('Content-Disposition', f'attachment; filename="{filename}"')
            ])
        except Exception as e:
            return request.make_response(
                f"<h1>Gagal mengunduh sertifikat</h1><p>{str(e)}</p>",
                headers=[('Content-Type', 'text/html')]
            )