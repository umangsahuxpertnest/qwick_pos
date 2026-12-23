# -*- coding: utf-8 -*-
import base64
import io

from PIL import Image

from odoo.tests import TransactionCase, tagged


def _png(width, height):
    buffer = io.BytesIO()
    Image.new('RGB', (width, height), (169, 0, 22)).save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue())


def _size(value):
    return Image.open(io.BytesIO(base64.b64decode(value))).size


@tagged('post_install', '-at_install')
class TestBannerPictures(TransactionCase):

    def test_pictures_take_their_fixed_shape(self):
        banner = self.env['umaswadam.banner'].create({
            'name': 'Test slide',
            'title': 'Test headline',
            'image': _png(1600, 900),          # wider than square: cropped, then scaled up
            'wide_image': _png(1200, 900),     # too tall for 1920 x 600: cropped, then scaled up
            'mobile_image': _png(500, 700),    # smaller than 800: cropped to square, scaled up
        })
        self.assertEqual(_size(banner.image), (1000, 1000))
        self.assertEqual(_size(banner.wide_image), (1920, 600))
        self.assertEqual(_size(banner.mobile_image), (800, 800))

    def test_write_crops_and_clearing_works(self):
        banner = self.env['umaswadam.banner'].create({'name': 'Test slide', 'title': 'Test headline'})
        banner.write({'wide_image': _png(3840, 1200)})
        self.assertEqual(_size(banner.wide_image), (1920, 600))
        banner.write({'wide_image': False})
        self.assertFalse(banner.wide_image)
