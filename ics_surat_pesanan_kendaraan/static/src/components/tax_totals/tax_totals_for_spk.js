/** @odoo-module **/
import { registry } from "@web/core/registry";
import { TaxTotalsComponent } from "@account/components/tax_totals/tax_totals";
import {
  toRaw,
} from "@odoo/owl";

/**
 * Tax totals component specific to withholds.
 * In withholds, the base is not included in the total.
 * The base may be displayed to keep accountants happy, for example as part of the formatted values.
 */
export class TaxTotalsComponentForWithSpk extends TaxTotalsComponent {
  static template = "ics_surat_pesanan_kendaraan.TaxTotalsField";

  setup() {
    super.setup();
    this.sales_discount = null;
    this.untaxed_amount_before_disc = null;
  }

  formatData(props) {
    // Prevents super's formatting method from running
    // (its logic is not compatible with withholds)

    let sales_discount = props.record.data["sales_discount"];
    this.untaxed_amount_before_disc =
      props.record.data["amount_untaxed"] + sales_discount;

    this.sales_discount = -sales_discount;

    let totals = JSON.parse(
      JSON.stringify(toRaw(props.record.data[this.props.name]))
    );
    if (!totals) {
      return;
    }

    if (sales_discount > 0) {
      totals.subtotals.forEach((subtotal) => {
        if (subtotal.name === "Untaxed Amount") {
          subtotal.name = "Untaxed Amount (After Disc.)";
        }
      });
    }
    this.totals = totals;
  }
}

registry.category("fields").add("account-tax-totals-field-for-spk", {
  component: TaxTotalsComponentForWithSpk,
});
