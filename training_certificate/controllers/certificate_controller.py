from odoo import http
from odoo.http import request

class CertificateController(http.Controller):

    @http.route('/certificate/validate/<int:certificate_id>', auth='public', website=True)
    def certificate_validate(self, certificate_id, **kw):
        cert = request.env['training.certificate'].sudo().browse(certificate_id)
        if not cert.exists():
            return request.not_found()
        return request.render('training_certificate.template_certificate_validation', {
            'certificate': cert
        })