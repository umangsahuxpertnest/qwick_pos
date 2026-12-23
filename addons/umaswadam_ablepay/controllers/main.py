# -*- coding: utf-8 -*-
from odoo import http
from odoo.exceptions import UserError
from odoo.http import request


class UmaAblepayShop(http.Controller):

    # The Pay button on the shop's payment step. Builds the signed form and sends the customer to AblePay.
    @http.route('/shop/ablepay/pay', type='http', auth='public', website=True, methods=['POST'], sitemap=False)
    def ablepay_pay(self, **post):
        config = request.env['umaswadam.ablepay.config'].sudo()
        order = request.website.sale_get_order()
        if not order or not order.amount_total or order.state not in ('draft', 'sent') \
                or not config._show_button(request.env.user):
            return request.redirect('/shop/payment')
        try:
            attempt, action, form_fields = request.env['umaswadam.ablepay.transaction'].sudo()._start_payment(order)
        except UserError as error:
            return request.render('umaswadam_ablepay.ablepay_pay_error', {'message': error.args[0]})
        return request.render('umaswadam_ablepay.ablepay_redirect_form', {
            'action': action,
            'redirect_fields': form_fields,
        })

    # AblePay sends the customer back here with a POST. The customer's session cookie is usually not
    # sent with it, so the attempt is found by its reference and checked by hash, never by the session.
    # A GET is the customer coming back from AblePay (for example its Back button), not an answer: it used to
    # get "405 Method Not Allowed". A GET never settles a payment, and it sends the customer to the payment step
    # unless the payment is settled or needs checking.
    @http.route('/shop/ablepay/return', type='http', auth='public', methods=['GET', 'POST'], csrf=False, sitemap=False)
    def ablepay_return(self, **data):
        is_back = request.httprequest.method == 'GET'
        attempt = request.env['umaswadam.ablepay.transaction']._find_by_reference(data.get('order_id'))
        if not attempt:
            return request.redirect('/shop/payment' if is_back else '/shop')
        attempt._receive_answer(data, 'return')
        if is_back and attempt.state not in ('paid', 'needs_review'):
            return request.redirect('/shop/payment')
        return request.redirect(f'/shop/ablepay/result/{attempt.reference}?token={attempt.access_token}', code=303)

    # Server-to-server notification. Replies OK so AblePay does not retry an answer we have already read.
    @http.route('/shop/ablepay/webhook', type='http', auth='public', methods=['GET', 'POST'], csrf=False, sitemap=False)
    def ablepay_webhook(self, **data):
        if request.httprequest.method == 'POST':
            attempt = request.env['umaswadam.ablepay.transaction']._find_by_reference(data.get('order_id'))
            if attempt:
                attempt._receive_answer(data, 'webhook')
        return 'OK'

    # Where the customer lands after AblePay. Shows the state, or the confirmed order once it is paid.
    @http.route('/shop/ablepay/result/<string:reference>', type='http', auth='public', website=True, sitemap=False)
    def ablepay_result(self, reference, token='', **kw):
        attempt = request.env['umaswadam.ablepay.transaction']._find_by_reference(reference)
        if not attempt or not attempt._token_matches(token):
            return request.redirect('/shop')
        if attempt.state == 'paid' and attempt.order_id.sudo().state in ('sale', 'done'):
            request.session['sale_last_order_id'] = attempt.order_id.id
            request.website.sale_reset()
            return request.redirect('/shop/confirmation')
        if attempt.state == 'cancelled':
            # The customer went back from AblePay without paying: the order is still open, so show the payment step.
            return request.redirect('/shop/payment')
        return request.render('umaswadam_ablepay.ablepay_result', {'attempt': attempt})
