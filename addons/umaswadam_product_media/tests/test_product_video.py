# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

YOUTUBE_WATCH = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
YOUTUBE_SHORT = 'https://youtu.be/dQw4w9WgXcQ'
YOUTUBE_SHORTS = 'https://www.youtube.com/shorts/dQw4w9WgXcQ'
VIMEO = 'https://vimeo.com/76979871'


@tagged('post_install', '-at_install')
class TestProductVideo(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Image = self.env['product.image']
        self.template = self.env['product.template'].create({'name': 'Test product'})

    def _media(self, template=None, **vals):
        vals.setdefault('name', 'Media')
        vals['product_tmpl_id'] = (template or self.template).id
        return self.Image.create(vals)

    def test_youtube_links_are_accepted(self):
        for url in (YOUTUBE_WATCH, YOUTUBE_SHORT, YOUTUBE_SHORTS):
            with self.subTest(url=url):
                template = self.env['product.template'].create({'name': 'Video product'})
                self.assertTrue(self._media(template, video_url=url).embed_code)

    def test_photos_have_no_limit(self):
        for number in range(3):
            self._media(name=f'Photo {number}')
        self.assertEqual(len(self.template.product_template_image_ids), 3)

    def test_second_video_is_refused(self):
        self._media(video_url=YOUTUBE_WATCH)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self._media(video_url=YOUTUBE_SHORT)

    def test_variant_video_next_to_template_video_is_refused(self):
        self._media(video_url=YOUTUBE_WATCH)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.Image.create({
                'name': 'Variant video',
                'product_variant_id': self.template.product_variant_id.id,
                'video_url': YOUTUBE_SHORT,
            })

    def test_template_video_next_to_variant_video_is_refused(self):
        self.Image.create({
            'name': 'Variant video',
            'product_variant_id': self.template.product_variant_id.id,
            'video_url': YOUTUBE_WATCH,
        })
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self._media(video_url=YOUTUBE_SHORT)

    def test_editing_the_only_video_is_allowed(self):
        video = self._media(video_url=YOUTUBE_WATCH)
        video.video_url = YOUTUBE_SHORTS
        self.assertEqual(video.video_url, YOUTUBE_SHORTS)

    def test_other_services_are_refused(self):
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self._media(video_url=VIMEO)

    def test_video_on_another_product_is_independent(self):
        self._media(video_url=YOUTUBE_WATCH)
        other = self.env['product.template'].create({'name': 'Other product'})
        self._media(other, video_url=YOUTUBE_SHORT)
        self.assertEqual(len(other.product_template_image_ids.filtered('video_url')), 1)

    def test_copy_keeps_one_video(self):
        self._media(video_url=YOUTUBE_WATCH)
        copy = self.template.copy()
        self.assertEqual(len(copy.product_template_image_ids.filtered('video_url')), 1)
