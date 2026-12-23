# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    # Shoppers must sign in or create an account before checkout (no guest checkout).
    # Only the UmaSwadam website: any other website keeps its own setting.
    env = api.Environment(cr, SUPERUSER_ID, {})
    websites = env['website'].search([('theme_id.name', '=', 'theme_umaswadam')])
    # auth_signup_uninvited must be b2c, or Odoo refuses sign-up from the shop.
    websites.write({'account_on_checkout': 'mandatory', 'auth_signup_uninvited': 'b2c'})
