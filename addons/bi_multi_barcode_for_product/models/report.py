from collections import defaultdict

from odoo import _, models
from odoo.exceptions import UserError

class CustomProductLabelReportMixin:
    def _prepare_data(self, env, docids, data):
        layout_wizard = env['product.label.layout'].browse(data.get('layout_wizard'))
        
        if not layout_wizard:
            return {}

        # Get the correct product model based on data
        if data.get('active_model') == 'product.template':
            Product = env['product.template'].with_context(display_default_code=False)
        elif data.get('active_model') == 'product.product':
            Product = env['product.product'].with_context(display_default_code=False)
        else:
            raise UserError(_('Product model not defined, Please contact your administrator.'))

        total = 0
        qty_by_product_in = data.get('quantity_by_product', {})
        
        # Get the product records ordered by name
        products = Product.search([('id', 'in', [int(p) for p in qty_by_product_in.keys()])], order='name desc')
        
        quantity_by_product = defaultdict(list)
        
        # Loop through products and get barcodes from the one2many field
        for product in products:
            q = qty_by_product_in.get(str(product.id), 0)
            for line in product.product_barcode:  # Access the one2many field
                quantity_by_product[product].append((line.barcode, q))  # Append barcode with quantity
            total += q

        # Handle custom barcodes if provided
        if data.get('custom_barcodes'):
            for product, barcodes_qtys in data.get('custom_barcodes').items():
                quantity_by_product[Product.browse(int(product))] += barcodes_qtys
                total += sum(qty for _, qty in barcodes_qtys)

        return {
            'quantity': quantity_by_product,
            'page_numbers': (total - 1) // (layout_wizard.rows * layout_wizard.columns) + 1,
            'price_included': data.get('price_included'),
            'extra_html': layout_wizard.extra_html,
            'pricelist': layout_wizard.pricelist_id,
        }


class ReportProductTemplateLabel2x7(models.AbstractModel):
    _inherit = 'report.product.report_producttemplatelabel2x7'
    _description = 'Product Label Report 2x7'

    def _get_report_values(self, docids, data):
        return CustomProductLabelReportMixin()._prepare_data(self.env, docids, data)


class ReportProductTemplateLabel4x7(models.AbstractModel):
    _inherit = 'report.product.report_producttemplatelabel4x7'
    _description = 'Product Label Report 4x7'

    def _get_report_values(self, docids, data):
        return CustomProductLabelReportMixin()._prepare_data(self.env, docids, data)


class ReportProductTemplateLabel4x12(models.AbstractModel):
    _inherit = 'report.product.report_producttemplatelabel4x12'
    _description = 'Product Label Report 4x12'

    def _get_report_values(self, docids, data):
        return CustomProductLabelReportMixin()._prepare_data(self.env, docids, data)


class ReportProductTemplateLabel4x12NoPrice(models.AbstractModel):
    _inherit = 'report.product.report_producttemplatelabel4x12noprice'
    _description = 'Product Label Report 4x12 No Price'

    def _get_report_values(self, docids, data):
        return CustomProductLabelReportMixin()._prepare_data(self.env, docids, data)


class ReportProductTemplateLabelDymo(models.AbstractModel):
    _inherit = 'report.product.report_producttemplatelabel_dymo'
    _description = 'Product Label Report'

    def _get_report_values(self, docids, data):
        return CustomProductLabelReportMixin()._prepare_data(self.env, docids, data)

