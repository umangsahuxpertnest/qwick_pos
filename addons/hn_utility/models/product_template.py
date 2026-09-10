from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    cost_markup_percentage = fields.Float(
        string='Markup %',
        store=True
    )
    sale_markup_percentage = fields.Float(
        string='Margin %',
        compute='cr_compute_sale_markup_percentage',
        store=True,
        readonly=True
    )
    list_price = fields.Float(
        string='Sale Price',
        compute='cr_compute_list_price',
        inverse='cr_inverse_list_price',
        store=True
    )
    is_manual_price = fields.Boolean(
        string="Manual Sale Price",
        default=False
    )
    is_ebt = fields.Boolean(string="Is EBT payment method", store=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        data = super()._load_pos_data_fields(config_id)
        data += ['is_ebt']
        return data

    @api.depends('standard_price', 'cost_markup_percentage')
    def cr_compute_list_price(self):
        """
        Automatically computes the sale price based on the standard price and cost markup percentage.
        """
        for rec in self:
            if not rec.is_manual_price:  # Only compute if not manually set
                standard_price = rec.standard_price or 0
                markup = rec.cost_markup_percentage or 0
                rec.list_price = standard_price * (1 + (markup / 100)) if standard_price > 0 else 0

    def cr_inverse_list_price(self):
        """
        Updates the cost markup percentage when the list price changes.
        """
        for rec in self:
            rec.is_manual_price = True  # Mark as manually set
            standard_price = rec.standard_price or 0
            if standard_price > 0:
                rec.cost_markup_percentage = ((rec.list_price - standard_price) / standard_price) * 100

    @api.depends('standard_price', 'list_price')
    def cr_compute_sale_markup_percentage(self):
        """
        Automatically computes the margin % based on list price and standard price.
        """
        for rec in self:
            standard_price = rec.standard_price or 0
            list_price = rec.list_price or 0
            if list_price > 0 and standard_price > 0:
                rec.sale_markup_percentage = ((list_price - standard_price) / list_price) * 100
            else:
                rec.sale_markup_percentage = 0

    @api.onchange('list_price')
    def cr_onchange_list_price(self):
        """
        Recomputes markup percentage and margin when list price is manually updated.
        """
        for rec in self:
            standard_price = rec.standard_price or 0
            if standard_price > 0:
                rec.is_manual_price = True  # Mark price as manually set
                rec.cost_markup_percentage = ((rec.list_price - standard_price) / standard_price) * 100
                rec.sale_markup_percentage = ((rec.list_price - standard_price) / rec.list_price) * 100 \
                    if rec.list_price > 0 else 0
            else:
                rec.cost_markup_percentage = 0
                rec.sale_markup_percentage = 0

    @api.onchange('cost_markup_percentage')
    def cr_onchange_cost_markup_percentage(self):
        """
        Recomputes the list price and margin when markup percentage changes.
        """
        for rec in self:
            rec.is_manual_price = False  # Reset manual flag
            standard_price = rec.standard_price or 0
            if standard_price > 0:
                rec.list_price = standard_price * (1 + (rec.cost_markup_percentage / 100))
                rec.sale_markup_percentage = ((rec.list_price - standard_price) / rec.list_price) * 100
            else:
                rec.list_price = 0
                rec.sale_markup_percentage = 0

    @api.onchange('standard_price')
    def cr_onchange_standard_price(self):
        """
        Recomputes dependent fields when the standard price changes.
        """
        for rec in self:
            standard_price = rec.standard_price or 0
            if not rec.is_manual_price:  # Automatically compute if price is not manual
                if standard_price > 0 and rec.cost_markup_percentage > 0:
                    rec.list_price = standard_price * (1 + (rec.cost_markup_percentage / 100))
                if rec.list_price > 0:
                    rec.sale_markup_percentage = ((rec.list_price - standard_price) / rec.list_price) * 100
            else:
                rec.sale_markup_percentage = ((rec.list_price - rec.standard_price) / rec.list_price) * 100 \
                    if rec.list_price > 0 and rec.standard_price > 0 else 0


    @api.constrains('packaging_ids')
    def _check_unique_package_type(self):
        for template in self:
            package_type_ids = [pack.package_type_id.id for pack in template.packaging_ids if pack.package_type_id]
            if len(package_type_ids) != len(set(package_type_ids)):
                raise ValidationError("The package type must be unique within the product's packaging!")