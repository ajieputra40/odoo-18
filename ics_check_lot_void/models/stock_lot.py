from odoo import models, fields, api

class StockLot(models.Model):
    _inherit = 'stock.lot'

    atpm_warranty_lot_cek = fields.Selection(
        [('void', 'Void')],
        string='ATPM Warranty',
        readonly=True,
        compute='_compute_atpm_warranty_lot_cek',
        store=True
    )

    def _compute_atpm_warranty_lot_cek(self):
        for lot in self:
            move_lines = self.env['stock.move.line'].search([('lot_id', '=', lot.id)])
            purchase_orders = move_lines.mapped('move_id.purchase_line_id.order_id')

            if any(po.atpm_warranty for po in purchase_orders):
                lot.atpm_warranty_lot_cek = 'void'
            else:
                lot.atpm_warranty_lot_cek = False
