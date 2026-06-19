# -*- coding: utf-8 -*-

import csv
import io
import logging
import base64
import tempfile
import binascii
from datetime import datetime

from odoo.exceptions import UserError
from odoo import models, fields, _

_logger = logging.getLogger(__name__)

try:
    import xlrd
except ImportError:
    _logger.debug("Cannot `import xlrd`.")


class OperationsImportWizard(models.TransientModel):
    _name = "operations.import.wizard"
    _description = "Operation Import Wizard"

    upload_file = fields.Binary("File", attachment=False)
    filename = fields.Char("")
    move_id = fields.Many2one(
        "stock.move",
        string="Operations",
        default=lambda self: self._default_stock_move_id(),
    )

    # Method untuk get id stock move pop-up detailed operations
    def _default_stock_move_id(self):
        return self.env.context.get("active_id")

    def import_file(self):
        file_format = self.filename.split(".")[-1]
        if file_format == "csv":
            # keys = Header nama kolom, bisa diubah
            keys = [
                "Package",
                "Receipt_Number",
                "Receipt_Line",
                "Generate_LotSN",
                "First_SN",
                "Quantity",
            ]

            try:
                csv_data = base64.b64decode(self.upload_file)
                data_file = io.StringIO(csv_data.decode("utf-8"))
                data_file.seek(0)
                file_reader = []
                values = {}
                csv_reader = csv.reader(data_file, delimiter=",")
                file_reader.extend(csv_reader)

            except:
                raise UserError(_("Invalid file!"))

            for i in range(len(file_reader)):
                field = list(map(str, file_reader[i]))
                values = dict(zip(keys, field))
                if values:
                    if i == 0:
                        continue
                    else:
                        values.update(
                            {
                                "Package": field[0],
                                "Receipt_Number": field[1],
                                "Receipt_Line": field[2],
                                "Generate_LotSN": field[3],
                                "First_SN": field[4],
                                "Quantity": field[5],
                            }
                        )
                        res = self.create_serial_import_operations(values)

        elif file_format == "xls" or file_format == "xlsx":
            try:
                fp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
                fp.write(binascii.a2b_base64(self.upload_file))
                fp.seek(0)
                values = {}
                workbook = xlrd.open_workbook(fp.name)
                sheet = workbook.sheet_by_index(0)
            except:
                raise UserError(_("Invalid file!"))

            for row_no in range(sheet.nrows):
                if row_no <= 0:
                    fields = map(
                        lambda row: row.value.encode("utf-8"), sheet.row(row_no)
                    )
                else:
                    line = list(
                        map(
                            lambda row: isinstance(row.value, bytes)
                            and row.value.encode("utf-8")
                            or str(row.value),
                            sheet.row(row_no),
                        )
                    )

                    values.update(
                        {
                            "Package": line[0],
                            "Receipt_Number": line[1],
                            "Receipt_Line": line[2],
                            "Generate_LotSN": line[3],
                            "First_SN": line[4],
                            "Quantity": line[5],
                        }
                    )
                    res = self.create_serial_import_operations(values)
        else:
            raise UserError(_("Please select any one from xls or xlsx or csv format!"))

        return res

    # Method untuk cek package
    def get_package(self, name):
        package = (
            self.sudo()
            .env["stock.quant.package"]
            .search([("name", "=", name)], limit=1)
        )
        if package:
            return package
        else:
            created_package = (
                self.sudo().env["stock.quant.package"].create({"name": name})
            )
            return created_package

    # Method untuk cek picking
    def get_picking(self, name):
        picking = (
            self.sudo().env["stock.picking"].search([("name", "=", name)], limit=1)
        )
        if picking:
            return picking
        else:
            return _('"%s" Receipt Number is not found in system !') % name

    # Method untuk cek stock move yang produk dan pickingnya memiliki nama sesuai yang diimport
    def get_picking_line(self, name, picking):
        picking_line = (
            self.sudo()
            .env["stock.move"]
            .search(
                [("product_id.name", "=", name), ("picking_id", "=", picking)], limit=1
            )
        )
        if picking_line:
            return picking_line
        else:
            return _('"%s" Receipt Line is not found in system !') % name

    # Method create record lot.sn.import hasil import
    def create_serial_import_operations(self, values):
        error_messages = []
        package = self.get_package(values.get("Package"))
        picking = self.get_picking(values.get("Receipt_Number"))
        picking_line = self.get_picking_line(
            values.get("Receipt_Line"), values.get("Receipt_Number")
        )

        if isinstance(package, str):
            error_messages.append(package)

        if isinstance(picking, str):
            error_messages.append(picking)

        if isinstance(picking_line, str):
            error_messages.append(picking_line)

        data = {
            "package_reference": package.id if isinstance(package, models.Model) else False,
            "picking": picking.id if isinstance(picking, models.Model) else False,
            "picking_line": picking_line.id if isinstance(picking_line, models.Model) else False,
            "product_id": picking_line.product_id.id if isinstance(picking_line, models.Model) else False,
            "is_generate": values.get("Generate_LotSN"),
            "next_serial_count": values.get("Quantity"),
        }
        created_serial_import_operations = self.env["lot.sn.import"].create(data)
        if error_messages:
            created_serial_import_operations["response_message"] = "\n".join(
                error_messages
            )
            created_serial_import_operations["state"] = "error"
        else:
            created_serial_import_operations["response_message"] = "Success!"
            created_serial_import_operations["next_serial"] = False
            created_serial_import_operations["next_serial"] = values.get("First_SN")
            created_serial_import_operations.assign_generate_serial_numbers()
        action_ref = "ics_stock_lot_sn_import.lot_sn_import_action"
        action = self.env["ir.actions.act_window"]._for_xml_id(action_ref)
        return action

    # Method Import Serial Number di Details Operations
    def import_serial_numbers(self):
        file_format = self.filename.split(".")[-1]
        total_imported_qty = 0
        if file_format == "csv":
            # keys = Header nama kolom, bisa diubah
            keys = ["Package", "Serial_Number", "Quantity", "Expiration_Date"]

            try:
                csv_data = base64.b64decode(self.upload_file)
                data_file = io.StringIO(csv_data.decode("utf-8"))
                data_file.seek(0)
                file_reader = []
                values = {}
                csv_reader = csv.reader(data_file, delimiter=",")
                file_reader.extend(csv_reader)

            except Exception as e:
                raise UserError(_("Invalid file! Error details: %s") % str(e))

            serial_import=[]
            values.update(
                {
                    "Package": [],
                    "Serial_Number": [],
                    "Quantity": [],
                    "Expiration_Date": [],
                }
            )

            for i in range(len(file_reader)):
                field = list(map(str, file_reader[i]))
                record = dict(zip(keys, field))

                if record:
                    if i == 0:
                        continue
                    else:

                        values["Package"].append(field[0])
                        values["Serial_Number"].append(str(field[1]).replace('.0', '').replace(',0', ''))
                        values["Quantity"].append(field[2])
                        values["Expiration_Date"].append(field[3])

            total_imported_qty = sum(map(float, values.get("Quantity")))
            res = self.import_serial_to_sml(values)
            serial_import = values.get("Serial_Number")
            clear_serial_import = list(filter(None, serial_import))
            stock_quant_record = self.env['stock.quant'].search([
                ('lot_id.name', 'in', clear_serial_import)
            ])
            if self.move_id.picking_code == 'incoming':
                if stock_quant_record :
                    raise UserError(
                        "Serial number '(%s)' already existed. Please create a new Serial Number." % ','.join(stock_quant_record.mapped('lot_id.name'))
                    )
            elif self.move_id.picking_code == 'outgoing':
                if not stock_quant_record :
                    raise UserError(
                        "Serial number '(%s)' has not been inputted yet. Please choose an existing serial number.." % ','.join(stock_quant_record.mapped('lot_id.name'))
                    )

        elif file_format == "xls" or file_format == "xlsx":
            try:
                fp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
                fp.write(binascii.a2b_base64(self.upload_file))
                fp.seek(0)
                values = {}
                workbook = xlrd.open_workbook(fp.name)
                sheet = workbook.sheet_by_index(0)
            except:
                raise UserError(_("Invalid file!"))

            #define keys for store in array
            values.update(
                {
                    "Package": [],
                    "Serial_Number": [],
                    "Quantity": [],
                    "Expiration_Date": [],
                }
            )

            for row_no in range(sheet.nrows):
                if row_no <= 0:
                    fields = map(
                        lambda row: row.value.encode("utf-8"), sheet.row(row_no)
                    )
                else:
                    line = list(
                        map(
                            lambda row: isinstance(row.value, bytes)
                            and row.value.encode("utf-8")
                            or str(row.value),
                            sheet.row(row_no),
                        )
                    )

                    #improvement store in array first
                    values["Package"].append(line[0])
                    values["Serial_Number"].append(str(line[1]).replace('.0', '').replace(',0', ''))
                    values["Quantity"].append(line[2])
                    values["Expiration_Date"].append(line[3])

            total_imported_qty = sum(map(float, values.get("Quantity")))
            res = self.import_serial_to_sml(values)

            # clear_lines = list(filter(None, all_existing))
            serial_import =  values.get("Serial_Number")
            clear_serial_import = list(filter(None, serial_import))
            stock_quant_record =self.env['stock.quant'].search([
                ('lot_id.name','in', clear_serial_import )
            ])
            if self.move_id.picking_code == 'incoming':
                if stock_quant_record :
                    raise UserError(
                        "Serial number '(%s)' already existed. Please create a new Serial Number." % ','.join(stock_quant_record.mapped('lot_id.name'))
                    )
            elif self.move_id.picking_code == 'outgoing':
                if not stock_quant_record :
                    raise UserError(
                        "Serial number '(%s)' has not been inputted yet. Please choose an existing serial number.." % ','.join(stock_quant_record.mapped('lot_id.name'))
                    )

        else:
            raise UserError(_("Please select any one from xls or xlsx or csv format!"))

        self._constraint_imported_qty(total_imported_qty)
        return res

    # Method untuk cek total imported qty tidak boleh melebihi demand qty
    def _constraint_imported_qty(self, total_imported_qty):
        if total_imported_qty > self.move_id.product_uom_qty:
            raise UserError("Can't Import Qty greater than Demand Qty please check!")

    def get_datetime_from_str(self, values):
        if not values:
            return False
        else:
            return datetime.strptime(str(values), "%d/%m/%Y")

    def import_serial_to_sml(self, values):
        # get lot_names and quantities, then build commands for Odoo Detailed Operations
        lot_names = values.get("Serial_Number") or []
        lot_filter = list(filter(None, lot_names))

        # quantities come as strings; coerce to float, default 1 when blank/invalid
        raw_qties = values.get("Quantity") or []
        def _to_qty(x):
            try:
                return float(x)
            except Exception:
                return 1.0
        quantities = list(map(_to_qty, raw_qties))

        # if lengths mismatch, pad/truncate quantities to match lots safely
        if len(quantities) < len(lot_filter):
            quantities += [1.0] * (len(lot_filter) - len(quantities))
        elif len(quantities) > len(lot_filter):
            quantities = quantities[:len(lot_filter)]

        move_lines_commands = self.move_id._generate_serial_move_line_ics_custom_commands(
            lot_names=lot_filter,
            quantities=quantities,
        )
        self.move_id.write({"move_line_ids": move_lines_commands})
        return self.move_id.action_show_details()
