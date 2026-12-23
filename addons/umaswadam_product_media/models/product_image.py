# -*- coding: utf-8 -*-
from odoo import _, api, models
from odoo.exceptions import ValidationError

from odoo.addons.web_editor.tools import get_video_source_data


class ProductImage(models.Model):
    _inherit = 'product.image'

    @api.constrains('video_url', 'product_tmpl_id', 'product_variant_id')
    def _check_umaswadam_video(self):
        """ Only YouTube links, and one video per product.

            The shop shows the template's media together with its variant's media, so
            the count covers both. A video on the template plus one on a variant would be
            two videos on the same product page.
        """
        for image in self:
            if not image.video_url:
                continue
            source = get_video_source_data(image.video_url)
            if not source or source[0] != 'youtube':
                raise ValidationError(_(
                    "The product video must be a YouTube link. '%s' is not one.", image.video_url,
                ))
            template = image.product_tmpl_id or image.product_variant_id.product_tmpl_id
            if not template:
                continue
            video_count = self.search_count([
                ('video_url', '!=', False),
                '|',
                ('product_tmpl_id', '=', template.id),
                ('product_variant_id', 'in', template.product_variant_ids.ids),
            ])
            if video_count > 1:
                raise ValidationError(_(
                    "'%s' already has a video. A product can have one video: remove the other one first.",
                    template.display_name,
                ))
