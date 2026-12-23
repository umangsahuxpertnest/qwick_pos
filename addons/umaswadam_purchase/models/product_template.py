# -*- coding: utf-8 -*-
from odoo import Command, api, models

TAX_FIELDS = ('taxes_id', 'supplier_taxes_id')


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def _umaswadam_chosen_taxes(self, value):
        """The taxes a create value asks for, as a recordset.

        Accepts a plain id list, a recordset, or x2many commands (set,
        link, unlink, delete, clear). Other commands add no tax.
        """
        Tax = self.env['account.tax'].sudo()
        if isinstance(value, models.BaseModel):
            return Tax.browse(value.ids)
        ids = []
        for command in value or ():
            if isinstance(command, int):
                ids.append(command)
            elif isinstance(command, (list, tuple)) and command:
                op = command[0]
                if op == Command.SET:
                    ids = list(command[2] or ())
                elif op == Command.LINK:
                    ids.append(command[1])
                elif op in (Command.UNLINK, Command.DELETE):
                    ids = [tax_id for tax_id in ids if tax_id != command[1]]
                elif op == Command.CLEAR:
                    ids = []
        return Tax.browse(ids).exists()

    @api.model_create_multi
    def create(self, vals_list):
        # hn_utility links every store's Default Sales / Purchase Tax onto a
        # new shared product, even when the product's own tax was chosen. A
        # product saved with 18 % GST then also carried the store's 5 % GST,
        # and every sale and purchase charged both. Keep hn_utility's defaults
        # only for the stores where no tax was chosen.
        chosen = [{fname: self._umaswadam_chosen_taxes(vals[fname]) for fname in TAX_FIELDS if fname in vals}
                  for vals in vals_list]
        products = super().create(vals_list)
        for product, picks in zip(products, chosen):
            unlink = {}
            for fname, taxes in picks.items():
                if not taxes:
                    continue
                extra = product.sudo()[fname].filtered(
                    lambda tax, taxes=taxes: tax.company_id in taxes.company_id and tax not in taxes)
                if extra:
                    unlink[fname] = [Command.unlink(tax.id) for tax in extra]
            if unlink:
                product.sudo().write(unlink)
        return products
