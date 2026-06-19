# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.tools import formatLang


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    logo = fields.Binary(compute='_compute_logo_information',
        store=True, string='Brand Logo')

    @api.depends('order_line', 'order_line.product_id')
    def _compute_logo_information(self):
        for record in self:
            record.logo = False
            if record.order_line:
                for line in record.order_line:
                    if line.product_id.commercial_category == 'spk':
                        record.logo = line.product_id.product_tmpl_id.categ_id.logo
                        break

    def _get_spk_invoice_details(self):
        self.ensure_one()
        Tax = self.env['account.tax']

        # Inisialisasi variabel
        harga_jual_kendaraan = 0.0
        spk_quantity_str = ''
        accessories_lines = []
        total_accessories = 0.0
        discount_accessories = 0.0  # Akan menampung nilai negatif
        discount_dealer = 0.0
        bbn = 0.0

        tax_details = {}

        # Loop order lines untuk mengelompokkan
        for line in self.order_line:
            # PENTING: Menggunakan field commercial_category, bukan nama kategori
            comm_cat = line.product_id.commercial_category

            if comm_cat == 'spk':
                harga_jual_kendaraan += line.price_subtotal
                spk_quantity_str = f"{line.product_uom_qty} {line.product_uom.name}"

            elif comm_cat == 'accessories':
                # LOGIKA BARU UNTUK DISKON AKSESORIS
                # 1. Cek jika baris ini adalah diskon (harga negatif)
                if line.price_subtotal < 0:
                    discount_accessories += line.price_subtotal
                    continue  # Lanjut ke baris berikutnya, jangan tampilkan di list aksesoris

                # Jika bukan diskon, tambahkan sebagai aksesoris normal
                accessories_lines.append({
                    'name': line.name,
                    'quantity': f"{line.product_uom_qty} {line.product_uom.name}",
                    'price_subtotal': self.format_no_symbol(line.price_subtotal)
                })
                total_accessories += line.price_subtotal

                # 2. Cek jika ada diskon persentase di baris aksesoris ini
                if line.discount > 0:
                    line_discount_amount = (line.price_unit * line.product_uom_qty) * (line.discount / 100.0)
                    discount_accessories -= line_discount_amount  # Kurangi total diskon

            elif comm_cat == 'discount_dealer':
                discount_dealer += line.price_subtotal

            elif comm_cat == 'pkb':
                bbn += line.price_subtotal

            # New dynamic tax calculation logic
            tax_calculation = line.tax_id.compute_all(
                line.price_unit,
                line.order_id.currency_id,
                line.product_uom_qty,
                product=line.product_id,
                partner=line.order_id.partner_shipping_id,
            )

            for tax in tax_calculation.get('taxes', []):
                tax_name = Tax.browse(tax.get('id')).invoice_label or 'Pajak'
                # Aggregate amounts by tax name
                tax_details[tax_name] = tax_details.get(tax_name, 0.0) + tax.get('amount', 0.0)

        # Hitung Dasar Pengenaan Pajak (DPP) sesuai formula
        dpp = harga_jual_kendaraan + total_accessories + discount_accessories + discount_dealer

        # Convert the tax dictionary into a list for QWeb
        dynamic_tax_lines = []
        for name, amount in tax_details.items():
            dynamic_tax_lines.append({
                'name': name,
                'amount': self.format_no_symbol(amount)
            })

        # Kembalikan dictionary dengan nilai yang SUDAH DIFORMAT
        return {
            'spk_quantity_str': spk_quantity_str,
            'accessories_lines': accessories_lines,

            # Format semua nilai numerik di sini
            'harga_jual_kendaraan': self.format_no_symbol(harga_jual_kendaraan),
            'discount_accessories': self.format_no_symbol(discount_accessories),
            'discount_dealer': self.format_no_symbol(discount_dealer),
            'dpp': self.format_no_symbol(dpp),
            'tax_lines': dynamic_tax_lines,
            'bbn': self.format_no_symbol(bbn),
            'total_faktur': self.format_no_symbol(self.amount_total),
        }

    def format_no_symbol(self, value):
        currency = self.currency_id

        # 1. Format angka seperti biasa, ini akan menghasilkan string seperti "Rp 1.234,56"
        formatted_string = formatLang(self.env, value, currency_obj=currency)
        # 2. Hapus simbol mata uang ('Rp') dan spasi berlebih
        return formatted_string.replace(currency.symbol, '').strip()
