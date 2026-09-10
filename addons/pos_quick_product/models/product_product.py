# -*- coding: utf-8 -*-
"""Server side of the POS quick-create dialog.

Everything here is scoped to the ``pos_quick_product`` context key that the two
POS actions set, so the regular product forms keep behaving exactly as before.
"""

from odoo import Command, api, fields, models

# Boolean bi_pos_theme puts on ``pos.category`` to mark a category as a Qwik
# one: the Qwik Items picker on the product screen lists exactly the products
# sitting in a flagged category. Looked up by name rather than imported - see
# ``_pqp_qwik_categ`` for why this module does not depend on that one.
QWIK_CATEG_FLAG = "qwik_items"

# Explicit override, set it when the automatic pick below chooses the wrong
# category:  Settings > Technical > System Parameters, value = a pos.category id.
QWIK_CATEG_PARAM = "pos_quick_product.qwik_pos_categ_id"


class ProductProduct(models.Model):
    _inherit = "product.product"

    # ------------------------------------------------------------------
    # Qwik Item toggle
    # ------------------------------------------------------------------
    pqp_is_qwik_item = fields.Boolean(
        string="Qwik Item",
        compute="_compute_pqp_is_qwik_item",
        inverse="_inverse_pqp_is_qwik_item",
        help="Puts this product in the Qwik POS category, which is what the "
             "Qwik Items button on the product screen lists by.",
    )
    # Drives the toggle's `invisible` in the dialog: hidden where no Qwik
    # category resolves, since there would be nothing to set. Computed apart
    # from the toggle, and on a dependency, because a compute with no depends
    # at all is never run for a record that does not exist yet - the toggle can
    # live with that (False is the right start for a new product), this cannot:
    # it would read as "no Qwik category" and the web client refuses to write a
    # field it believes is invisible.
    pqp_qwik_available = fields.Boolean(compute="_compute_pqp_qwik_available")

    @api.model
    def _pqp_qwik_categ(self):
        """The single POS category this toggle adds and removes.

        Several categories can carry bi_pos_theme's ``qwik_items`` flag - on
        this database LIQUOR does - and the toggle must own exactly one of them,
        or switching it off would strip a category the cashier never meant to
        touch. Resolved in this order:

        1. the ``pos_quick_product.qwik_pos_categ_id`` system parameter, when it
           points at a category that still exists - the way to override
           everything below;
        2. the flagged category named after Qwik ("Qwik Items"), which is the
           one stores create for this;
        3. the only flagged category, where the store has just one.

        Empty when nothing resolves - and also when ``qwik_items`` does not
        exist at all: bi_pos_theme is installed on some of the databases this
        container serves and not others (the same reason it does not depend on
        pos_product_master), so the field is looked up instead of depended on.
        Empty means the toggle is hidden, which is the right answer in both
        cases: there is nothing for it to set.
        """
        pos_category = self.env["pos.category"]
        param = self.env["ir.config_parameter"].sudo().get_param(QWIK_CATEG_PARAM)
        if param:
            try:
                forced = pos_category.browse(int(param)).exists()
            except ValueError:
                forced = pos_category.browse()
            if forced:
                return forced

        if QWIK_CATEG_FLAG not in pos_category._fields:
            return pos_category.browse()

        flagged = pos_category.search([(QWIK_CATEG_FLAG, "=", True)])
        named = flagged.filtered(lambda categ: "qwik" in (categ.name or "").lower())
        if named:
            return named[0]
        return flagged[0] if len(flagged) == 1 else pos_category.browse()

    @api.depends()
    def _compute_pqp_is_qwik_item(self):
        """Where the toggle starts from: the POS Category field, read once.

        So a product put in the Qwik category from anywhere else - the Product
        Master page, the picker's own New Item form - opens here with the toggle
        already on, and nothing is stored for it.

        The empty ``depends`` is deliberate. Depending on ``pos_categ_ids``
        looks right and breaks switching *off*: the onchange below drops the
        category, that marks this field dirty, the compute reads the categories
        back and turns the toggle on again - the switch simply would not move.
        With no dependency the compute only runs when the field is read without
        a value, which is exactly the moment the form is opened.
        """
        qwik_categ = self._pqp_qwik_categ()
        for product in self:
            product.pqp_is_qwik_item = product._pqp_has_qwik_categ(qwik_categ)

    @api.depends("pos_categ_ids")
    def _compute_pqp_qwik_available(self):
        available = bool(self._pqp_qwik_categ())
        for product in self:
            product.pqp_qwik_available = available

    def _inverse_pqp_is_qwik_item(self):
        qwik_categ = self._pqp_qwik_categ()
        for product in self:
            product._pqp_apply_qwik_categ(qwik_categ)

    @api.onchange("pqp_is_qwik_item")
    def _onchange_pqp_is_qwik_item(self):
        """Move the tag in the POS Category field while the dialog is still open.

        The inverse alone would only do it on save, and the cashier would have
        no way of telling what the toggle did.
        """
        qwik_categ = self._pqp_qwik_categ()
        for product in self:
            product._pqp_apply_qwik_categ(qwik_categ)

    def _pqp_has_qwik_categ(self, qwik_categ):
        """Is the Qwik category on this product?

        Compared through ``_origin`` rather than with ``qwik_categ in
        self.pos_categ_ids``. In an onchange the record is a ``NewId`` one and
        so are the categories hanging off it, so the plain membership test is
        always False - which read as "not a Qwik item" no matter what the form
        showed, and left the switch unable to turn itself off. ``_origin`` is
        the recordset itself on a saved product, so one expression covers the
        onchange and the write.
        """
        self.ensure_one()
        return bool(qwik_categ) and qwik_categ.id in self.pos_categ_ids._origin.ids

    def _pqp_apply_qwik_categ(self, qwik_categ):
        """Add or drop the Qwik category, and only it.

        Every other POS category the product carries is left alone, including
        the other flagged ones: an item filed under LIQUOR stays LIQUOR
        whichever way the toggle goes.
        """
        self.ensure_one()
        if not qwik_categ:
            return
        categories = self.pos_categ_ids
        has_qwik = self._pqp_has_qwik_categ(qwik_categ)
        if self.pqp_is_qwik_item and not has_qwik:
            self.pos_categ_ids = categories | qwik_categ
        elif not self.pqp_is_qwik_item and has_qwik:
            self.pos_categ_ids = categories.filtered(
                lambda categ: categ._origin.id != qwik_categ.id
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _pqp_first_barcode(commands):
        """First barcode typed into the dialog's Barcodes list, if any.

        ``commands`` is the raw x2many payload the web client posts for
        ``product_barcode`` - a list of ``(0, 0, vals)`` style tuples.
        """
        for command in commands or []:
            if not isinstance(command, (list, tuple)) or len(command) != 3:
                continue
            if command[0] not in (Command.CREATE, Command.UPDATE):
                continue
            barcode = (command[2] or {}).get("barcode")
            if barcode:
                return barcode
        return False

    @staticmethod
    def _pqp_pack_prices(commands):
        """Sale price typed for each *new* Pack Sizes row, in row order."""
        prices = []
        for command in commands or []:
            if not isinstance(command, (list, tuple)) or len(command) != 3:
                continue
            if command[0] != Command.CREATE:
                continue
            prices.append((command[2] or {}).get("list_price") or 0.0)
        return prices

    def _pqp_restore_pack_prices(self, packagings, prices):
        """Re-apply the pack prices the dialog posted.

        ``product.packaging.compute_cost`` (hn_utility) calls its own
        ``onchange_cost_markup_percentage`` from inside a *stored compute*, so
        every freshly created packaging has ``list_price`` rebuilt from cost and
        markup the moment it is written - and on a product created at the till,
        where cost is still 0, that branch zeroes it. The price the cashier
        typed would silently be lost.

        Writing it back afterwards is enough and changes nothing else: the
        compute only re-runs when ``qty`` or the product's cost changes.
        """
        for packaging, price in zip(packagings.sorted("id"), prices):
            if price and packaging.list_price != price:
                packaging.list_price = price

    # ------------------------------------------------------------------
    # Overrides
    # ------------------------------------------------------------------
    @api.model
    def default_get(self, fields_list):
        """Seed the Barcodes list with the code that opened the dialog.

        Scanning an unknown code opens this dialog with ``default_barcode``
        (see ``cr_product_barcode_scanner``). The single Barcode input is gone
        from the form, so put that code in the first row of the multi-barcode
        list instead of letting it disappear from view.
        """
        res = super().default_get(fields_list)
        if not self.env.context.get("pos_quick_product"):
            return res

        barcode = res.get("barcode") or self.env.context.get("default_barcode")
        if barcode and "product_barcode" in fields_list and not res.get("product_barcode"):
            res["product_barcode"] = [Command.create({"barcode": barcode})]
        return res

    @api.model_create_multi
    def create(self, vals_list):
        """Keep ``barcode`` in step with the first row of the Barcodes list.

        ``product.product.barcode`` is what the backend, receipts, purchase and
        the Barcode app read; only the POS reads ``product.barcode`` rows. A
        product created here with extra barcodes but no main one would look
        barcode-less everywhere outside the POS, so promote the first row.

        ``product.template._sync_barcode_record`` (bi_multi_barcode_for_product)
        then de-duplicates: it only registers ``barcode`` as a
        ``product.barcode`` row when that row does not exist yet.
        """
        if not self.env.context.get("pos_quick_product"):
            return super().create(vals_list)

        pack_prices = []
        for vals in vals_list:
            if not vals.get("barcode"):
                barcode = self._pqp_first_barcode(vals.get("product_barcode"))
                if barcode:
                    vals["barcode"] = barcode
            pack_prices.append(self._pqp_pack_prices(vals.get("packaging_ids")))

        products = super().create(vals_list)
        for product, prices in zip(products, pack_prices):
            product._pqp_restore_pack_prices(product.packaging_ids, prices)
        return products

    def write(self, vals):
        """Same pack-price rescue as :meth:`create`, for rows added while editing."""
        if not self.env.context.get("pos_quick_product") or "packaging_ids" not in vals:
            return super().write(vals)

        prices = self._pqp_pack_prices(vals.get("packaging_ids"))
        known = {product.id: set(product.packaging_ids.ids) for product in self}
        res = super().write(vals)
        if prices:
            for product in self:
                added = product.packaging_ids.filtered(
                    lambda packaging: packaging.id not in known[product.id]
                )
                product._pqp_restore_pack_prices(added, prices)
        return res

    # ------------------------------------------------------------------
    # Called over RPC by the POS after the dialog saved
    # ------------------------------------------------------------------
    @api.model
    def pos_quick_product_related(self, product_id):
        """Ids the running POS session must pull in after this dialog saved.

        ``PosStore.editProduct`` only re-reads ``product.product``. The
        packagings and barcodes created alongside it are separate POS models -
        ``product.packaging`` backs the pack-size selector, ``product.barcode``
        backs multi-barcode scanning - so without this they would stay
        invisible until the session is reloaded.
        """
        product = self.browse(product_id).exists()
        if not product:
            return {}
        return {
            "product.packaging": product.packaging_ids.ids,
            "product.barcode": product.product_tmpl_id.product_barcode.ids,
        }
