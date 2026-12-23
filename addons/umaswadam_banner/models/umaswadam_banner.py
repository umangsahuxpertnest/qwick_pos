# -*- coding: utf-8 -*-
import base64

from odoo import api, fields, models
from odoo.tools.image import image_process

# Every picture is cropped from the centre to a fixed shape when it is saved, and scaled to that
# size if it is smaller. The theme shows each one in a box of that shape, so the slide never
# jumps or cuts off a designed banner at a different screen width.
BANNER_IMAGE_SIZE = (1000, 1000)    # square picture beside the headline
WIDE_IMAGE_SIZE = (1920, 600)       # full-width banner (computers and tablets)
MOBILE_IMAGE_SIZE = (800, 800)      # full-width banner on phones
PICTURE_SIZES = {
    'image': BANNER_IMAGE_SIZE,
    'wide_image': WIDE_IMAGE_SIZE,
    'mobile_image': MOBILE_IMAGE_SIZE,
}


class UmaswadamBanner(models.Model):
    _name = 'umaswadam.banner'
    _description = 'UmaSwadam homepage banner'
    _order = 'sequence, id'

    name = fields.Char('Name', required=True, help='For this list only. Not shown on the site.')
    sequence = fields.Integer('Order', default=10, help='Smaller numbers come first. Drag the rows to change it.')
    active = fields.Boolean('Shown on the site', default=True,
                            help='Untick to hide this slide without deleting it.')
    image = fields.Binary(
        'Picture', attachment=True,
        help='Shown in a square beside the headline. Cropped to a %d x %d px square from the centre '
             'when saved, and scaled to that size if it is smaller.' % BANNER_IMAGE_SIZE,
    )
    wide_image = fields.Binary(
        'Full-width picture', attachment=True,
        help='A finished banner design, %d x %d px. When set, it fills the whole slide and replaces the '
             'headline, sub-headline, button and square picture; the whole slide opens the button link. '
             'Other sizes are cropped from the centre to that shape.' % WIDE_IMAGE_SIZE,
    )
    mobile_image = fields.Binary(
        'Phone picture', attachment=True,
        help='Optional. Used instead of the full-width picture on phones. %d x %d px; other sizes are '
             'cropped from the centre to a square.' % MOBILE_IMAGE_SIZE,
    )
    title = fields.Char(
        'Headline', required=True,
        help='Shown on the slide. With a full-width picture it is not drawn: it describes the picture '
             'for screen readers and search engines.',
    )
    subtitle = fields.Char('Sub-headline')
    button_text = fields.Char('Button text', help='Leave empty for no button.')
    button_url = fields.Char(
        'Button link', default='/shop',
        help='A page of this website, for example /shop or /shop/category/namkeen-6.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._crop_pictures(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._crop_pictures(vals)
        return super().write(vals)

    @api.model
    def _crop_pictures(self, vals):
        # Binary values are base64; image_process works on the raw bytes (as fields.Image does).
        # Two steps: the centre crop never enlarges, so a crop smaller than the target is then
        # scaled up to exactly that size.
        for field_name, size in PICTURE_SIZES.items():
            if vals.get(field_name):
                raw = base64.b64decode(vals[field_name])
                cropped = image_process(raw, size=size, crop='center')
                vals[field_name] = base64.b64encode(image_process(cropped, size=size, expand=True))
