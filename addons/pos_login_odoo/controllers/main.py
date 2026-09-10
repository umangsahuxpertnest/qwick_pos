# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import http, _
import logging
from odoo.http import request
from odoo.exceptions import AccessError
from odoo.addons.website.controllers.main import Website
from odoo.addons.web.controllers.home import ensure_db, Home, SIGN_UP_REQUEST_PARAMS, LOGIN_SUCCESSFUL_PARAMS


_logger = logging.getLogger(__name__)


class PosWebsiteLogin(Website):
    
    @http.route()
    def web_login(self, redirect=None, *args, **kw):
        login = request.params.get('login')
        password = request.params.get('password')
        db = request.db

        # _logger.info("PRINGING")

        # Preliminary check before actual login
        if login and password:
            user = request.env['res.users'].sudo().search([('login', '=', login)], limit=1)
            # _logger.info("USER")
            # _logger.info(user)
            if user and user.has_group('base.group_user'):
                pos_config = user.pos_config

                pos_config_id = str(user.pos_config.id) if user.pos_config else ''
                # _logger.info("USER POS")
                # _logger.info(pos_config_id)
                if pos_config:
                    # Check if the user has an open POS session
                    session_id = request.env['pos.session'].sudo().search([
                        ('state', '=', 'opened'),
                    ])
                    if session_id:
                        # Allow login if the current user is already logged in with an open POS session
                        if session_id.user_id.id != user.id:
                            values = {
                                'error': _("Another session is already opened for this point of sale!")
                            }
                            return request.render('web.login', values)
                        else:
                            # _logger.info("USER REDIRECT")
                            redirect = '/pos/ui?config_id='+pos_config_id
                            # _logger.info(redirect)
                            # redirect = '/web#cids=1&action=point_of_sale.action_pos_config_kanban&model=pos.config&view_type=kanban'
                    else:
                        # _logger.info("USER REDIRECT 2")
                        redirect = '/pos/ui?config_id='+pos_config_id
                        # _logger.info(redirect)
                        # redirect = '/web#cids=1&action=point_of_sale.action_pos_config_kanban&model=pos.config&view_type=kanban'
                # else:
                #     redirect = '/odoo/point-of-sale'
                #     return request.redirect(redirect)

        response = super().web_login(*args, **kw)

        # If the user has successfully logged in, handle POS redirection
        if request.session.uid:
            user = request.env['res.users'].browse(request.uid)
            if user.has_group('base.group_user') and user.pos_config:
                session_id = request.env['pos.session'].sudo().search([
                    ('state', '=', 'opened'), ('user_id', '=', request.uid)
                ])

                if session_id:
                    user.pos_config.open_existing_session_cb()
                    # _logger.info("USER REDIRECT 3")
                    pos_config_id = str(user.pos_config.id) if user.pos_config else ''
                    # redirect = '/pos/ui?config_id='+pos_config_id+'&from_backend=True'
                    redirect = '/pos/ui?config_id='+pos_config_id
                    # redirect = '/web#cids=1&action=point_of_sale.action_pos_config_kanban&model=pos.config&view_type=kanban'
                    _logger.info(redirect)
                else:
                    user.pos_config.open_ui()
                    pos_config_id = str(user.pos_config.id) if user.pos_config else ''
                    # _logger.info("USER REDIRECT 4")
                    # redirect = '/pos/ui?config_id='+pos_config_id+'&from_backend=True'
                    redirect = '/pos/ui?config_id='+pos_config_id
                    # redirect = '/web#cids=1&action=point_of_sale.action_pos_config_kanban&model=pos.config&view_type=kanban'
                    _logger.info(redirect)

                return request.redirect(redirect)
        # _logger.info("BLANK REDIRECT")
        return response


    # @http.route('/web/session/logout', type='http', auth="none")
    # def logout(self, redirect='/web'):
    #     """ Hook into the logout route """
    #     user = request.env.user
    #     if user.pos_config:
    #         open_session = request.env['pos.session'].search([
    #             ('config_id', '=', user.pos_config.id),
    #             ('state', '=', 'opened'),
    #             ('user_id', '=', user.id)
    #         ], limit=1)
            
    #         if open_session:
    #             open_session.action_pos_session_closing_control()
        
    #     # Call original logout
    #     return request.redirect('/web/session/logout?redirect=' + redirect, 303)
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
