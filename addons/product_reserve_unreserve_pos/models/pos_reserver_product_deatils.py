from odoo import fields, models, api
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
import pytz
import  datetime
import  logging

_logger = logging.getLogger(__name__)


class POSReseverProductDeatils(models.Model):
    _name = 'pos.reserver.product.details'
    _description = 'POS Resaver Product Details'
    _rec_name = 'partner_id'


    product_id = fields.Many2one('product.product',string="Product")
    product_name = fields.Char(related='product_id.display_name',store=True)
    partner_id = fields.Many2one('res.partner',string="Customer")
    partner_name = fields.Char(related='partner_id.display_name',store=True)
    reserver_qty = fields.Integer('Reserver Qty')
    location_id = fields.Many2one('stock.location',string="Location")

    @api.model
    def search_read_user_timezone(self):
        """Fetch and adjust all records' datetime fields to the user's timezone."""
        # Search and read all records
        records = self.search_read([], ['product_id', 'product_name', 'partner_id', 'partner_name', 'reserver_qty',
                                        'create_date', 'write_date'])
        user_tz = pytz.timezone(self.env.user.tz or 'UTC')  # Get user timezone or default to UTC

        for record in records:
            # Adjust datetime fields to user's timezone
            for field_name in ["create_date", "write_date"]:
                if field_name in record and record[field_name]:
                    try:
                        # Convert to user's timezone directly
                        utc_time = record[field_name]  # Already a datetime object
                        local_time = pytz.utc.localize(utc_time).astimezone(user_tz)
                        record[field_name] = local_time.strftime(DEFAULT_SERVER_DATETIME_FORMAT)
                    except Exception as e:
                        # Log if there's an error in conversion
                        _logger.warning(f"Failed to convert {field_name}: {e}")

        return records

    @api.model
    def update_reserve_quantity(self, data):
        """
        Update reserved quantities for multiple records.
        :param data: List of dictionaries with `id` and `new_qty`.
        :return: Success status and errors (if any).
        """
        errors = []
        for entry in data:
            record = self.browse(entry.get('id'))

            if not record:
                errors.append({'id': entry.get('id'), 'error': 'Record not found'})
                continue

            old_qty = record.reserver_qty
            new_qty = entry.get('new_qty', 0.0)
            if new_qty == None:
                pass
            else:
            # Ensure new quantity is valid
                if new_qty < 0:
                    errors.append({'id': entry.id, 'error': 'Invalid quantity'})
                    continue

                # Adjust stock quantities
                product = record.product_id
                if product:
                    product_qty_change =  old_qty - new_qty

                    product.pos_reserver_qty -= new_qty

                    # Update the record
                    available_quantity, in_date = self.env['stock.quant']._update_available_quantity(
                            product, record.location_id, new_qty
                        )
                    record.write({'reserver_qty': product_qty_change})

        # Return success with errors if any
        return {
            'success': len(errors) == 0,
            'errors': errors
        }
