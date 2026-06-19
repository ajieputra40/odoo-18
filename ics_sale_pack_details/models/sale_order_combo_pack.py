from odoo import models

# Import the specific class from the module you want to bypass.
# You need to know the module name and the class name defined within it.
# Let's assume the other module is 'other_custom_module_name' and its class is 'SaleOrder'.
try:
    from odoo.addons.product_combo_pack.models.sale_order import SaleOrder as SaleOrderToBypass
except ImportError:
    SaleOrderToBypass = None


class SaleOrder(models.Model):
   _inherit = 'sale.order'

   def action_confirm(self):
      """
      This override bypasses the action_confirm logic from 'product_combo_pack'
      and calls its parent method directly, effectively disabling the faulty logic.
      The actual logic for creating pack moves should be handled in the
      _create_procurements method on SaleOrderLine as previously suggested.
      """
      if SaleOrderToBypass:
         # This is the key: call super() on the class we want to skip.
         # This executes the "grandparent" method in the inheritance chain.
         return super(SaleOrderToBypass, self).action_confirm()
      else:
         # Fallback to standard super() if the other module is not installed
         return super().action_confirm()