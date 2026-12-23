# -*- coding: utf-8 -*-
from werkzeug.urls import url_encode

from odoo import http
from odoo.http import request

from ..models.uma_review import extract_youtube_id

FILTERS = ('all', 'video', 'written')
# Where sign-in sends the customer back to. The shop's sign-in form is sent in the background and drops a
# #fragment, so ?write=1 tells the page to scroll to the form (reviews.js).
FORM_ANCHOR = '/reviews?write=1#write-review'


class UmaReviews(http.Controller):

    @http.route('/reviews', type='http', auth='public', website=True, sitemap=True)
    def reviews_page(self, type='all', submitted=None, product=None, **kw):
        values = self._page_values(type if type in FILTERS else 'all')
        # ?product=<id> picks that product in the form, when it is one the customer may review.
        form_values = {'product_id': product} if product and product.isdigit() else {}
        values.update(submitted=bool(submitted), form_errors={}, form_values=form_values)
        return request.render('umaswadam_reviews.reviews_page', values)

    @http.route('/reviews/submit', type='http', auth='public', website=True, methods=['POST'])
    def reviews_submit(self, **post):
        if post.get('nickname_check'):
            # The hidden field is filled in only by bots. They get the thank-you page and nothing is saved.
            return request.redirect('/reviews?submitted=1')
        # Only customers who bought the product may review it, so a review needs a signed-in account.
        if request.env.user._is_public():
            return request.redirect(self._login_url())
        partner = request.env.user.partner_id
        allowed = self._reviewable_products(partner)
        vals, errors = self._validate(post, allowed)
        if errors:
            values = self._page_values('all')
            values.update(submitted=False, form_errors=errors, form_values=post)
            return request.render('umaswadam_reviews.reviews_page', values)
        vals.update(
            partner_id=partner.id,
            customer_email=partner.email or request.env.user.login,
            purchase_reference=allowed[request.env['product.template'].browse(vals['product_id'])],
        )
        # Saved as "Waiting for approval". Only approved reviews are shown (see _page_values).
        request.env['uma.review'].sudo().create(vals)
        return request.redirect('/reviews?submitted=1#write-review')

    @http.route('/uma/review/<int:review_id>/photo', type='http', auth='public', website=True)
    def review_photo(self, review_id, width=0, height=0, **kw):
        # The public cannot read uma.review, so the photo is served here, and only for an approved review.
        review = request.env['uma.review'].sudo().browse(review_id).exists()
        if not review or review.state != 'approved' or not review.photo:
            raise request.not_found()
        stream = request.env['ir.binary'].sudo()._get_image_stream_from(
            review, 'photo', width=int(width), height=int(height))
        return stream.get_response()

    def _page_values(self, filter_type):
        Review = request.env['uma.review'].sudo()
        approved = Review.search([('state', '=', 'approved')])
        videos = approved.filtered(lambda r: r.review_type == 'video')
        written = approved.filtered(lambda r: r.review_type == 'written')
        count = len(approved)
        average = sum(approved.mapped('rating')) / float(count) if count else 0.0
        values = {
            'filter_type': filter_type,
            'reviews': written,
            'videos': videos,
            'counts': {'all': count, 'video': len(videos), 'written': len(written)},
            'count': count,
            'average': average,
            'average_stars': int(round(average)),
        }
        values.update(self._form_access())
        return values

    def _form_access(self):
        """What the "Share your experience" column shows: a sign-in button, a note that reviews come from
        buyers only, a note that everything bought is already reviewed, or the form with the products
        this customer bought and has not reviewed yet."""
        products = request.env['product.template']
        if request.env.user._is_public():
            return {'form_access': 'signed_out', 'login_url': self._login_url(), 'products': products}
        partner = request.env.user.partner_id
        bought = request.env['uma.review']._uma_bought_products(partner)
        if not bought:
            return {'form_access': 'not_bought', 'products': products}
        allowed = self._reviewable_products(partner, bought)
        if not allowed:
            return {'form_access': 'all_reviewed', 'products': products}
        products = products.browse([product.id for product in allowed]).sorted('name')
        return {'form_access': 'form', 'products': products, 'customer_name': partner.name or ''}

    @staticmethod
    def _login_url():
        return '/account/login?' + url_encode({'redirect': FORM_ANCHOR})

    @staticmethod
    def _reviewable_products(partner, bought=None):
        """{product.template: order reference} for the products this customer bought and has not reviewed yet."""
        Review = request.env['uma.review']
        if bought is None:
            bought = Review._uma_bought_products(partner)
        reviewed = Review._uma_reviewed_products(partner)
        return {product: ref for product, ref in bought.items() if product not in reviewed}

    def _validate(self, post, allowed):
        errors = {}
        name = (post.get('customer_name') or '').strip()[:80]
        review_type = post.get('review_type') or ''
        rating = post.get('rating') or ''
        text = (post.get('review_text') or '').strip()[:2000]
        url = (post.get('youtube_url') or '').strip()[:300]
        product_id = post.get('product_id') or ''

        product = request.env['product.template']
        if product_id.isdigit():
            product = next((p for p in allowed if p.id == int(product_id)), product)
        if not product:
            errors['product_id'] = 'Please choose a product you have bought. Only customers who bought a product can review it.'
        if not name:
            errors['customer_name'] = 'Please enter your name.'
        if review_type not in ('written', 'video'):
            errors['review_type'] = 'Please choose a review type.'
        if rating not in ('1', '2', '3', '4', '5'):
            errors['rating'] = 'Please choose a rating from 1 to 5 stars.'
        if review_type == 'video' and not extract_youtube_id(url):
            errors['youtube_url'] = 'Please paste a YouTube link, for example https://youtu.be/XXXXXXXXXXX.'
        if review_type == 'written' and len(text) < 20:
            errors['review_text'] = 'Please write at least 20 characters.'
        if not post.get('consent_publish'):
            errors['consent_publish'] = 'Please confirm that we may publish your review.'
        if errors:
            return None, errors
        return {
            'customer_name': name,
            'review_type': review_type,
            'rating': int(rating),
            'product_id': product.id,
            'review_text': text or False,
            'youtube_url': url if review_type == 'video' else False,
            'consent_publish': True,
        }, errors
