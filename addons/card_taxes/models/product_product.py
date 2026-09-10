from odoo import models, fields, api



#
class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_the_card_price = fields.Boolean(
        string="Allow the Card Price Percentage",
        config_parameter="cr_pos_packging_price.allow_the_card_price"
    )

    card_percentage = fields.Float(
        string="Card Percentage",
        config_parameter="cr_pos_packging_price.card_percentage"
    )
    without_tax_price = fields.Boolean(string="Sale Price Without Tax Price", config_parameter="cr_pos_packging_price.without_tax_price" ,help='Unit price with tax')



    def set_values(self):
        super().set_values()

        # ✅ force zero if disabled
        if not self.allow_the_card_price:
            self.env['ir.config_parameter'].sudo().set_param(
                'cr_pos_packging_price.card_percentage', 0.0
            )

        self.env['pos.config'].search([]).update_the_card_percentage_pos()
        self.env['pos.config'].search([]).update_the_without_tax_price()
        self.env['pos.payment.method'].search([]).update_the_card_payment_percentage_pos()



class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_the_card_price = fields.Boolean(string="Allow the Card Price Percentage")
    card_percentage = fields.Float(string="Card Percentage")
    without_tax_price = fields.Boolean(string="Sale Price Without Tax Price",help='Unit price with tax')

    def update_the_without_tax_price(self):
        icp = self.env['ir.config_parameter'].sudo()

        allow = icp.get_param(
            'cr_pos_packging_price.without_tax_price'
        ) == 'True'
        for rec in self:
            rec.without_tax_price = allow

    def update_the_card_percentage_pos(self):
        icp = self.env['ir.config_parameter'].sudo()

        allow = icp.get_param(
            'cr_pos_packging_price.allow_the_card_price'
        ) == 'True'

        percentage = float(
            icp.get_param('cr_pos_packging_price.card_percentage', 0.0)
        )

        for rec in self:
            rec.allow_the_card_price = allow
            rec.card_percentage = percentage

class POSProductTemplate(models.Model):
    _inherit = 'product.template'


    card_price = fields.Float(string="Card Price", compute='_compute_card_price', store=False)

    def _compute_card_price(self):
        icp = self.env['ir.config_parameter'].sudo()
        percentage = float(icp.get_param(
            'cr_pos_packging_price.card_percentage', 0.0
        ))

        for product in self:
            product.card_price = product.list_price * (1 + percentage / 100)

class POSProduct(models.Model):
    _inherit = 'product.product'

    card_price = fields.Float(string="Card Price", compute='_compute_card_price', store=False)

    def _compute_card_price(self):
        icp = self.env['ir.config_parameter'].sudo()
        percentage = float(icp.get_param(
            'cr_pos_packging_price.card_percentage', 0.0
        ))

        for product in self:
            product.card_price = product.list_price * (1 + percentage / 100)

    @api.model
    def _load_pos_data_fields(self, config_id):
        data = super()._load_pos_data_fields(config_id)
        data += ['packaging_ids']
        return data
