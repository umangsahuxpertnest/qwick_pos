# -*- coding: utf-8 -*-
import math

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

# One PDF page per sticker. A guard against a typo like 10000 in the quantity.
MAX_STICKERS = 2000


class StickerWizard(models.TransientModel):
    _name = 'umaswadam.sticker.wizard'
    _description = 'Print product stickers'

    source = fields.Char(string='For', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)
    line_ids = fields.One2many('umaswadam.sticker.wizard.line', 'wizard_id', string='Stickers')
    total_stickers = fields.Integer(string='Stickers in total', compute='_compute_total_stickers')

    @api.depends('line_ids.quantity')
    def _compute_total_stickers(self):
        for wizard in self:
            wizard.total_stickers = sum(max(line.quantity, 0) for line in wizard.line_ids)

    @api.model
    def _open_for(self, entries, source='', mfg_date=False):
        """Open the print window. ``entries`` is a list of (product.product, quantity, batch);
        the same product and batch are added up into one row, quantities rounded up."""
        quantities = {}
        for product, quantity, batch in entries:
            key = (product.id, batch or '')
            quantities[key] = quantities.get(key, 0.0) + (quantity or 0.0)
        lines = []
        for (product_id, batch), quantity in quantities.items():
            if quantity <= 0:
                continue
            values = {'product_id': product_id, 'quantity': int(math.ceil(quantity - 1e-6)), 'batch_no': batch}
            if mfg_date:
                values['mfg_date'] = mfg_date
            lines.append(Command.create(values))
        if not lines:
            raise UserError(_('There is no product to print a sticker for.'))
        wizard = self.create({'source': source, 'line_ids': lines})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Print Stickers'),
            'res_model': self._name,
            'res_id': wizard.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }

    def action_print(self):
        self.ensure_one()
        lines = self.line_ids.filtered(lambda line: line.quantity > 0)
        if not lines:
            raise UserError(_('Set the number of stickers on at least one row.'))
        if self.total_stickers > MAX_STICKERS:
            raise UserError(_('%(count)s stickers in one go is more than the limit of %(limit)s. '
                              'Print them in smaller batches.', count=self.total_stickers, limit=MAX_STICKERS))
        report = self.env.ref('umaswadam_product_label.action_report_sticker')
        # config=False: a sticker has no letterhead, so never stop at the "Configure your document
        # layout" step Odoo shows on a company's first PDF (core's label printing does the same).
        action = report.report_action(self, config=False)
        action['close_on_report_download'] = True
        return action


class StickerWizardLine(models.TransientModel):
    _name = 'umaswadam.sticker.wizard.line'
    _description = 'Product stickers to print: one product'

    wizard_id = fields.Many2one('umaswadam.sticker.wizard', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Integer(string='Stickers', default=1)
    mfg_date = fields.Date(string='Mfg. Date', required=True, default=fields.Date.context_today)
    exp_date = fields.Date(string='Exp. Date', compute='_compute_exp_date', store=True, readonly=False)
    batch_no = fields.Char(string='Batch No.')
    mrp = fields.Float(string='MRP (Rs.)', digits=(12, 2), compute='_compute_mrp', store=True, readonly=False)
    net_label = fields.Char(string='Net wt.', compute='_compute_sticker_texts')
    usp = fields.Char(string='USP (Rs.)', compute='_compute_sticker_texts')
    barcode = fields.Char(related='product_id.barcode', string='Barcode')
    missing = fields.Char(string='Not set on the product', compute='_compute_sticker_texts')

    @api.depends('product_id', 'mfg_date')
    def _compute_exp_date(self):
        for line in self:
            line.exp_date = line.product_id.product_tmpl_id._uma_sticker_exp_date(line.mfg_date) \
                if line.product_id else False

    @api.depends('product_id')
    def _compute_mrp(self):
        for line in self:
            line.mrp = line.product_id._uma_sticker_mrp() if line.product_id else 0.0

    @api.depends('product_id', 'mrp')
    def _compute_sticker_texts(self):
        for line in self:
            product = line.product_id
            if not product:
                line.net_label = line.usp = line.missing = False
                continue
            line.net_label = product.product_tmpl_id._uma_sticker_net_label()
            line.usp = product._uma_sticker_usp(line.mrp)
            missing = product.product_tmpl_id._uma_sticker_missing()
            if not product.barcode:
                missing.append('barcode')
            line.missing = ', '.join(missing)

    def _uma_sticker_values(self):
        """Everything one sticker prints, as plain strings (the report repeats it `quantity` times)."""
        self.ensure_one()
        product = self.product_id
        template = product.product_tmpl_id
        barcode_src = ''
        if product.barcode:
            barcode_src = self.env['report.umaswadam_product_label.report_sticker']._barcode_data_uri(product.barcode)
        date_format = '%d/%m/%Y'
        return {
            'name': product.with_context(display_default_code=False).display_name,
            'veg': template.uma_veg_mark,
            'ingredients': (template.uma_ingredients or '').strip(),
            'nutrition': template._uma_sticker_nutrition_rows(),
            'minerals': template._uma_sticker_minerals(),
            'net': template._uma_sticker_net_label(),
            'mrp': '%.2f' % self.mrp if self.mrp > 0 else '',
            'usp': product._uma_sticker_usp(self.mrp),
            'mfg': self.mfg_date.strftime(date_format) if self.mfg_date else '',
            'exp': self.exp_date.strftime(date_format) if self.exp_date else '',
            'batch': (self.batch_no or '').strip(),
            'barcode': product.barcode or '',
            'barcode_src': barcode_src,
        }
