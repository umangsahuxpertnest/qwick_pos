# -*- coding: utf-8 -*-
import re

from odoo import http
from odoo.http import request

from ..models.uma_review import extract_youtube_id

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
FILTERS = ('all', 'video', 'written')


class UmaReviews(http.Controller):

    @http.route('/reviews', type='http', auth='public', website=True, sitemap=True)
    def reviews_page(self, type='all', submitted=None, **kw):
        values = self._page_values(type if type in FILTERS else 'all')
        values.update(submitted=bool(submitted), form_errors={}, form_values={})
        return request.render('umaswadam_reviews.reviews_page', values)

    @http.route('/reviews/submit', type='http', auth='public', website=True, methods=['POST'])
    def reviews_submit(self, **post):
        if post.get('nickname_check'):
            # The hidden field is filled in only by bots. They get the thank-you page and nothing is saved.
            return request.redirect('/reviews?submitted=1')
        vals, errors = self._validate(post)
        if errors:
            values = self._page_values('all')
            values.update(submitted=False, form_errors=errors, form_values=post)
            return request.render('umaswadam_reviews.reviews_page', values)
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
        return {
            'filter_type': filter_type,
            'reviews': written,
            'videos': videos,
            'counts': {'all': count, 'video': len(videos), 'written': len(written)},
            'count': count,
            'average': average,
            'average_stars': int(round(average)),
            'products': request.env['product.template'].sudo().search(
                [('website_published', '=', True)], order='name'),
        }

    def _validate(self, post):
        errors = {}
        name = (post.get('customer_name') or '').strip()[:80]
        email = (post.get('customer_email') or '').strip()[:120]
        review_type = post.get('review_type') or ''
        rating = post.get('rating') or ''
        text = (post.get('review_text') or '').strip()[:2000]
        url = (post.get('youtube_url') or '').strip()[:300]
        product_id = post.get('product_id') or ''

        if not name:
            errors['customer_name'] = 'Please enter your name.'
        if not EMAIL_RE.match(email):
            errors['customer_email'] = 'Please enter a valid email address.'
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

        product = False
        if product_id.isdigit():
            product = request.env['product.template'].sudo().search(
                [('id', '=', int(product_id)), ('website_published', '=', True)], limit=1)
        return {
            'customer_name': name,
            'customer_email': email,
            'review_type': review_type,
            'rating': int(rating),
            'product_id': product.id if product else False,
            'review_text': text or False,
            'youtube_url': url if review_type == 'video' else False,
            'consent_publish': True,
        }, errors
