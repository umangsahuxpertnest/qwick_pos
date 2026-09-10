# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.
import pytz
from odoo.fields import Datetime as odoo_datetime
from datetime import timedelta
from odoo.exceptions import UserError
from odoo.fields import Datetime as odoo_datetime
from datetime import timedelta
import base64
import csv

from odoo import fields, models, _
from odoo.exceptions import UserError
import datetime
import csv
import base64
import xlrd
import pytz
from odoo.tools import ustr
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT




class ImportPoWizard(models.TransientModel):
    _name = "import.po.wizard"
    _description = "Import PO Order Wizard"

    import_type = fields.Selection([
        ('csv', 'CSV File'),
        ('excel', 'Excel File')
    ], default="csv", string="Import File Type", required=True)
    file = fields.Binary(string="File", required=True)
    product_by = fields.Selection([
        ('name', 'Name'),
        ('int_ref', 'Internal Reference'),
        ('barcode', 'Barcode')
    ], default="name", string="Product By", required=True)
    is_create_customer = fields.Boolean(string="Create Customer?")
    order_no_type = fields.Selection([
        ('auto', 'Auto'),
        ('as_per_sheet', 'As per sheet')
    ], default="auto", string="POS Order Number", required=True)
    sh_partner_by = fields.Selection([
        ('name', 'Name'),
        ('ref', 'Reference'),
        ('id', 'ID')
    ], default="name", string="Customer By")


    def show_success_msg(self, counter, confirm_rec, skipped_line_no):

        # to close the current active wizard
        # action = self.env.ref('sh_import_pos.sh_import_pos_action').read()[0]
        # action = {'type': 'ir.actions.act_window_close'}

        # open the new success message box

        view = self.env.ref('sh_message.sh_message_wizard')
        if not view:
            _logger.warning("sh_message_wizard view not found. Skipping success message popup.")

        # view_id = view and view.id or False
        context = dict(self._context or {})
        dic_msg = str(counter) + " Records imported successfully \n"
        dic_msg = dic_msg + str(confirm_rec) + " Records Confirm"
        if skipped_line_no:
            dic_msg = dic_msg + "\nNote:"
        for k, v in skipped_line_no.items():
            dic_msg = dic_msg + "\nRow No " + k + " " + v + " "
        context['message'] = dic_msg

        return {
            'name': 'Success',
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'sh.message.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'context': context,
        }

    def read_xls_book(self):
        book = xlrd.open_workbook(file_contents=base64.decodebytes(self.file))
        sheet = book.sheet_by_index(0)
        # emulate Sheet.get_rows for pre-0.9.4
        values_sheet = []
        for rowx, row in enumerate(map(sheet.row, range(sheet.nrows)), 1):
            values = []
            for colx, cell in enumerate(row, 1):
                if cell.ctype is xlrd.XL_CELL_NUMBER:
                    is_float = cell.value % 1 != 0.0
                    values.append(
                        str(cell.value) if is_float else str(int(cell.value)))
                elif cell.ctype is xlrd.XL_CELL_DATE:
                    is_datetime = cell.value % 1 != 0.0
                    # emulate xldate_as_datetime for pre-0.9.3
                    dt = datetime.datetime(*xlrd.xldate.xldate_as_tuple(
                        cell.value, book.datemode))
                    values.append(
                        dt.strftime(DEFAULT_SERVER_DATETIME_FORMAT
                                    ) if is_datetime else dt.
                        strftime(DEFAULT_SERVER_DATE_FORMAT))
                elif cell.ctype is xlrd.XL_CELL_BOOLEAN:
                    values.append('True' if cell.value else 'False')
                elif cell.ctype is xlrd.XL_CELL_ERROR:
                    raise ValueError(
                        _("Invalid cell value at row %(row)s, column %(col)s: %(cell_value)s"
                          ) % {
                              'row':
                              rowx,
                              'col':
                              colx,
                              'cell_value':
                              xlrd.error_text_from_code.get(
                                  cell.value,
                                  _("unknown error code %s") % cell.value)
                        })
                else:
                    values.append(cell.value)
            values_sheet.append(values)
        return values_sheet

    def import_pos_apply(self):
        po_line_obj = self.env['purchase.order.line']
        po_order_obj = self.env['purchase.order']

        if self and self.file:
            for rec in self:
                counter = 1
                skipped_line_no = {}
                created_pos_list_for_confirm = []
                created_pos_list = []
                pos_order_dict = {}

                try:
                    # Decode file and get rows
                    if self.import_type == 'csv':
                        file = base64.b64decode(self.file).decode('utf-8')
                        values = csv.reader(file.splitlines())
                    elif self.import_type == 'excel':
                        values = self.read_xls_book()
                    else:
                        raise UserError("Unsupported file format.")

                    skip_header = True
                    for row in values:
                        if skip_header:
                            skip_header = False
                            counter += 1
                            continue

                        try:
                            if not row or len(row) < 10 or not row[0] or not row[5]:
                                skipped_line_no[str(counter)] = " - Missing mandatory data."
                                counter += 1
                                continue

                            # Check for existing order by name if order_no_type is 'as_per_sheet'
                            pos_order = None
                            if rec.order_no_type == 'as_per_sheet' and row[0]:
                                existing_po = po_order_obj.search([('name', '=', row[0])], limit=1)
                                if existing_po:
                                    pos_order = existing_po

                            # If not found, check or create
                            if not pos_order:
                                pos_key = (row[0], row[1], row[2], row[4], row[3], row[5])
                                pos_order = pos_order_dict.get(pos_key)

                                if not pos_order:
                                    pos_vals = {}

                                    # Customer logic
                                    partner = False
                                    partner_domain = []
                                    if rec.sh_partner_by == 'name':
                                        partner_domain = [('name', '=', row[1])]
                                    elif rec.sh_partner_by == 'ref':
                                        partner_domain = [('ref', '=', row[1])]
                                    elif rec.sh_partner_by == 'id':
                                        partner_domain = [('id', '=', row[1])]
                                    partner = self.env['res.partner'].search(partner_domain, limit=1)

                                    if not partner and rec.is_create_customer:
                                        partner = self.env['res.partner'].create(
                                            {'name': row[1], 'company_type': 'person'})

                                    pos_vals['partner_id'] = partner.id if partner else False
                                    if row[10]:
                                        pos_vals['state'] = row[10]

                                    if row[9]:
                                        pos_vals['partner_ref'] = row[9]

                                    if row[3]:
                                        order_date = odoo_datetime.from_string(row[2]) - timedelta(hours=5, minutes=30)
                                        pos_vals['date_approve'] = odoo_datetime.to_string(order_date)

                                    if rec.order_no_type == 'as_per_sheet':
                                        pos_vals['name'] = row[0]

                                    pos_order = po_order_obj.create(pos_vals)
                                    pos_order_dict[pos_key] = pos_order
                                    created_pos_list_for_confirm.append(pos_order.id)
                                    created_pos_list.append(pos_order.id)

                            # Product search
                            field_nm = {'name': 'name', 'int_ref': 'default_code', 'barcode': 'barcode'}.get(
                                rec.product_by, 'name')
                            product = self.env['product.product'].search([(field_nm, '=', row[3])], limit=1)

                            if not product:
                                skipped_line_no[str(counter)] = " - Product not found."
                                counter += 1
                                continue

                            vals = {
                                'product_id': product.id,
                                'order_id': pos_order.id,
                                'name': row[4] or '',
                                'product_uom': product.uom_id.id,
                                'price_unit': float(row[7]) if row[7] else product.lst_price,
                            }

                            update_type = row[6].strip().upper()
                            qty = float(row[5]) if row[5] else 1.0

                            if update_type == 'U':
                                vals['product_qty'] = qty
                            elif update_type == 'C':
                                vals['product_packaging_qty'] = qty
                                pkg = self.env['product.packaging'].search([('cr_is_case', '=', True)], limit=1)
                                if pkg:
                                    vals['product_packaging_id'] = pkg.id
                            elif update_type == 'P':
                                vals['product_packaging_qty'] = qty
                                pkg = self.env['product.packaging'].search([('cr_is_case', '=', False)], limit=1)
                                if pkg:
                                    vals['product_packaging_id'] = pkg.id
                            else:
                                skipped_line_no[str(counter)] = " - Invalid update type."
                                counter += 1
                                continue

                            # Taxes
                            tax_ids = []
                            if row[8]:
                                for tax_name in row[8].split(','):
                                    tax = self.env['account.tax'].search([('name', '=', tax_name.strip())], limit=1)
                                    if tax:
                                        tax_ids.append(tax.id)
                                    else:
                                        skipped_line_no[str(counter)] = f" - Tax {tax_name} not found."
                                vals['taxes_id'] = [(6, 0, tax_ids)]

                            # Subtotal
                            qty_to_use = vals.get('product_qty', vals.get('product_packaging_qty', 1.0))
                            price = vals['price_unit']
                            subtotal = price * qty_to_use

                            if tax_ids:
                                taxes = self.env['account.tax'].browse(tax_ids)
                                tax_res = taxes.compute_all(price, product=product.product_tmpl_id)
                                vals['price_subtotal'] = tax_res['total_included'] * qty_to_use
                            else:
                                vals['price_subtotal'] = subtotal

                            po_line_obj.create(vals)
                            counter += 1

                        except Exception as line_err:
                            skipped_line_no[str(counter)] = f" - Error: {ustr(line_err)}"
                            counter += 1

                except Exception as e:
                    raise UserError("Error during import: " + ustr(e))

                # Final result message
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Import Complete',
                        'message': f'{len(created_pos_list)} Records imported.\n{len(created_pos_list_for_confirm)} Confirmed.\n'
                                   + '\n'.join(
                            [f'Row {k}: {v}' for k, v in skipped_line_no.items()]) if skipped_line_no else '',
                        'sticky': False,
                    }
                }