# -*- coding: utf-8 -*-
import re
from urllib.parse import parse_qs, urlparse

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

YOUTUBE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
YOUTUBE_HOSTS = ('youtube.com', 'm.youtube.com', 'youtube-nocookie.com', 'youtu.be')


def extract_youtube_id(url):
    """Return the 11-character video id of a YouTube watch, youtu.be, shorts, live or embed link, else False."""
    value = (url or '').strip()
    if not value:
        return False
    if '://' not in value:
        value = 'https://' + value
    parsed = urlparse(value)
    host = (parsed.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    if host not in YOUTUBE_HOSTS:
        return False
    if host == 'youtu.be':
        video_id = parsed.path.strip('/').split('/')[0]
    elif parsed.path == '/watch':
        video_id = parse_qs(parsed.query).get('v', [''])[0]
    else:
        parts = [part for part in parsed.path.split('/') if part]
        video_id = parts[1] if len(parts) >= 2 and parts[0] in ('shorts', 'live', 'embed') else ''
    return video_id if YOUTUBE_ID.match(video_id or '') else False


class UmaReview(models.Model):
    _name = 'uma.review'
    _description = 'Customer review (website)'
    _order = 'approved_date desc, submitted_date desc, id desc'
    _rec_name = 'customer_name'

    customer_name = fields.Char(string='Name shown on the website', required=True)
    customer_email = fields.Char(string='Email (never shown)', required=True)
    review_type = fields.Selection(
        [('written', 'Written review'), ('video', 'Video review')],
        string='Type', required=True, default='written')
    rating = fields.Integer(string='Stars (1 to 5)', required=True, default=5)
    product_id = fields.Many2one('product.template', string='Product reviewed')
    review_text = fields.Text(string='Review')
    photo = fields.Image(
        string='Photo (optional)', max_width=1024, max_height=1024,
        help='Added by staff from the back end. Shown with the review once it is approved.')
    youtube_url = fields.Char(string='YouTube link')
    youtube_id = fields.Char(string='YouTube video id', compute='_compute_youtube_id', store=True)
    consent_publish = fields.Boolean(string='Agreed to publication', default=False)
    state = fields.Selection(
        [('submitted', 'Waiting for approval'), ('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Status', required=True, default='submitted', copy=False, index=True)
    submitted_date = fields.Datetime(string='Submitted on', default=fields.Datetime.now, readonly=True)
    approved_date = fields.Datetime(string='Approved on', readonly=True, copy=False)
    approved_by = fields.Many2one('res.users', string='Approved by', readonly=True, copy=False)

    @api.depends('youtube_url')
    def _compute_youtube_id(self):
        for review in self:
            review.youtube_id = extract_youtube_id(review.youtube_url) or False

    @api.constrains('rating')
    def _check_rating(self):
        for review in self:
            if not 1 <= review.rating <= 5:
                raise ValidationError(_('The rating must be from 1 to 5 stars.'))

    @api.constrains('review_type', 'youtube_id', 'review_text')
    def _check_content(self):
        for review in self:
            if review.review_type == 'video' and not review.youtube_id:
                raise ValidationError(_('A video review needs a YouTube link, for example https://youtu.be/XXXXXXXXXXX.'))
            if review.review_type == 'written' and len((review.review_text or '').strip()) < 20:
                raise ValidationError(_('A written review needs at least 20 characters.'))

    def action_approve(self):
        self.write({'state': 'approved', 'approved_date': fields.Datetime.now(), 'approved_by': self.env.user.id})

    def action_reject(self):
        self.write({'state': 'rejected', 'approved_date': False, 'approved_by': False})

    def action_reset(self):
        self.write({'state': 'submitted', 'approved_date': False, 'approved_by': False})
