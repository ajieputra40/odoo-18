from odoo import models, fields

class VendorMaster(models.Model):
    _name = 'vendor.master'
    _description = 'Vendor Master'

    name = fields.Char(string='Vendor Name', required=True)
    code = fields.Char(string='Vendor Code')
    address = fields.Text(string='Address')
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')