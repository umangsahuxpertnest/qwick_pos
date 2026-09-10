from odoo import http
from odoo.http import request

class PosShortcutController(http.Controller):

    @http.route('/pos/show_shortcut_menu', type='json', auth='user')
    def show_shortcut_menu(self):
        # Example: Search partners with name 'Demo'
        shortcut_id = request.env['pos.shortcut.screen'].sudo().search([])
        # names = [p.key_string for p in shortcut_id]

        # Example: Update comment
        # partners.write({'comment': 'Updated via POS shortcut'})

        return {
            'message': f"Found and updated partner(s)"
        }
