from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class PurchaseQuickProductWizard(models.TransientModel):
    _name = "purchase.quick.product.wizard"
    _description = "Quick Add Product to Purchase Order"

    def _default_order(self):
        if self.env.context.get("active_model") == "purchase.order":
            return self.env.context.get("active_id")
        return False

    def _default_categ(self):
        return self.env.ref("product.product_category_all", raise_if_not_found=False)

    def _default_uom(self):
        return self.env.ref("uom.product_uom_unit", raise_if_not_found=False)

    order_id = fields.Many2one(
        "purchase.order", string="Purchase Order", required=True, default=_default_order
    )
    name = fields.Char(string="Product Name", required=True)
    default_code = fields.Char(string="Internal Reference")
    barcode = fields.Char(string="Barcode")
    categ_id = fields.Many2one(
        "product.category", string="Product Category", required=True, default=_default_categ
    )
    pos_categ_ids = fields.Many2many("pos.category", string="POS Category")
    is_storable = fields.Boolean(string="Track Inventory", default=True)
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure", required=True, default=_default_uom)

    list_price = fields.Float(string="Sales Price", digits="Product Price")
    standard_price = fields.Float(string="Cost", digits="Product Price")
    taxes_id = fields.Many2many(
        "account.tax", "pqpw_sale_tax_rel", string="Customer Taxes",
        domain=[("type_tax_use", "=", "sale")],
    )
    supplier_taxes_id = fields.Many2many(
        "account.tax", "pqpw_pur_tax_rel", string="Vendor Taxes",
        domain=[("type_tax_use", "=", "purchase")],
    )

    product_qty = fields.Float(string="Quantity", default=1.0, required=True, digits="Product Unit of Measure")
    price_unit = fields.Float(string="Unit Price", digits="Product Price")
    add_vendor = fields.Boolean(string="Set this order's vendor on the product", default=True)

    @api.onchange("standard_price")
    def _onchange_standard_price(self):
        # Convenience: default the purchase unit price to the entered cost.
        for wiz in self:
            if not wiz.price_unit:
                wiz.price_unit = wiz.standard_price

    def action_add_product(self):
        self.ensure_one()
        if not self.order_id:
            raise UserError("Please save the purchase order before adding a new product.")

        tmpl_vals = {
            "name": self.name,
            "default_code": self.default_code or False,
            "barcode": self.barcode or False,
            "categ_id": self.categ_id.id,
            "is_storable": self.is_storable,
            "uom_id": self.uom_id.id,
            "uom_po_id": self.uom_id.id,
            "list_price": self.list_price,
            "standard_price": self.standard_price,
            "purchase_ok": True,
            "sale_ok": True,
            "available_in_pos": True,
            "taxes_id": [Command.set(self.taxes_id.ids)],
            "supplier_taxes_id": [Command.set(self.supplier_taxes_id.ids)],
            "pos_categ_ids": [Command.set(self.pos_categ_ids.ids)],
        }
        template = self.env["product.template"].create(tmpl_vals)

        price = self.price_unit or self.standard_price
        if self.add_vendor and self.order_id.partner_id:
            self.env["product.supplierinfo"].create({
                "product_tmpl_id": template.id,
                "partner_id": self.order_id.partner_id.id,
                "price": price,
                "min_qty": 0.0,
            })

        variant = template.product_variant_id
        self.order_id.write({
            "order_line": [Command.create({
                "product_id": variant.id,
                "name": self.name,
                "product_qty": self.product_qty,
                "price_unit": price,
                "product_uom": self.uom_id.id,
            })],
        })
        return {"type": "ir.actions.act_window_close"}
