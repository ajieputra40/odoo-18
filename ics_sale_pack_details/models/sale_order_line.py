# -*- coding: utf-8 -*-

from odoo import models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _create_procurements(self, product_qty, procurement_uom, origin, values):
        """
        Override to handle product packs. Instead of creating a procurement for the pack itself,
        this method will create procurements for each of its component products.
        """
        self.ensure_one()

        # Check if the product on the line is a pack
        if not self.product_id.is_pack:
            # If it's not a pack, use the standard Odoo behavior
            return super()._create_procurements(product_qty, procurement_uom, origin, values)

        # If it IS a pack, create procurements for its components
        procurements = []
        for pack_line in self.product_id.pack_products_ids:
            component_product = pack_line.product_id
            component_qty = pack_line.quantity * product_qty  # Multiply component qty by pack qty

            # Create a new procurement for the component product
            procurements.append(self.env['procurement.group'].Procurement(
                component_product,
                component_qty,
                component_product.uom_id,  # Use the component's UoM
                self._get_location_final(),
                component_product.display_name,
                origin,
                self.order_id.company_id,
                values  # Use the values prepared by the original flow
            ))

        # Return the list of procurements for the components
        return procurements
