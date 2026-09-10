from odoo import fields, models, _ ,api


class PosOrder(models.Model):
    _inherit = 'pos.order'


    is_reserved = fields.Boolean(string='Reserved', tracking=True)


    @api.model
    def set_reserved_state(self, order_uuid):
        orders = self.search([('pos_reference', '=', order_uuid)])
        for order in orders:
             order.write({
                    'is_reserved': True,
                })
             order.onchange_state()
        if not orders:
            pass
        return True







   
    def action_pos_order_cancel(self):
        res = super(PosOrder, self).action_pos_order_cancel()
        for order in self:
            if order.state == 'cancel':
                data = self.env['stock.move'].search([('pos_order_id', '=', order.id)])
                order.is_reserved = False
                for rec in data:
                    rec.quantity = 0
                    rec._action_cancel()

                    rec.unlink()
        return res


    def _create_order_picking(self):
        self.ensure_one()

        # if not self.is_reserved == False:
        if self.shipping_date:
            self.sudo().lines._launch_stock_rule_from_pos_order_lines()
        else:
            if self.is_reserved == True and self.state != 'draft':
                self.is_reserved = False
                self.onchange_state()
            if self._should_create_picking_real_time():
                picking_type = self.config_id.picking_type_id
                if self.partner_id.property_stock_customer:
                    destination_id = self.partner_id.property_stock_customer.id
                elif not picking_type or not picking_type.default_location_dest_id:
                    destination_id = self.env['stock.warehouse']._get_partner_locations()[0].id
                else:
                    destination_id = picking_type.default_location_dest_id.id

                pickings = self.env['stock.picking']._create_picking_from_pos_order_lines(destination_id, self.lines, picking_type, self.partner_id)
                pickings.write({'pos_session_id': self.session_id.id, 'pos_order_id': self.id, 'origin': self.name})


    def onchange_state(self):
        location_id = self.env.ref('stock.stock_location_stock', raise_if_not_found=False)
        current_location_id = self.env.ref('stock.stock_location_locations_virtual', raise_if_not_found=False)

        if self.is_reserved == True:
            for rec in self.lines:
                move_data_id = self.env['stock.move'].create({
                    'product_id': rec.product_id.id,
                    'name': self.name,
                    'reference': self.name,
                    'product_uom': rec.product_id.uom_id.id,
                    'location_id': location_id.id,
                    'product_uom_qty': rec.qty,
                    'quantity': rec.qty,
                    'location_dest_id': current_location_id.id,
                    'pos_order_id': self.id,
                })

                move_data_id._action_confirm()
                move_data_id._action_assign()
        if self.state == 'cancel'  or self.state == 'paid' or self.state == 'in_house':
            data = self.env['stock.move'].search([('pos_order_id', '=', self.id)])
            for rec in data:
                rec._action_cancel()



class StockMove(models.Model):
    _inherit = 'stock.move'

    pos_order_id = fields.Many2one('pos.order', string='Pos Order ID')

    @api.depends('pos_order_id')
    def update_pos_order_id(self):
        if self.pos_order_id.is_reserved  == False:
            # self.pos_order_id.is_reserved = False
            self.pos_order_id = False



