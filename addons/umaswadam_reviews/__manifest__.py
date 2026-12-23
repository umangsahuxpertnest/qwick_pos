# -*- coding: utf-8 -*-
{
    'name': 'UmaPrasad Customer Reviews',
    'summary': 'Customer reviews page: star ratings, written reviews, YouTube video reviews, admin approval.',
    'description': """
UmaPrasad customer reviews (/reviews).

- Shows only reviews an administrator has approved. Nothing is published before approval.
- Categories: All Reviews, Video Reviews, Written Reviews.
- Average star rating and the number of approved reviews. No ratings are shown until there are real ones.
- Video reviews: YouTube links are shown as a video carousel. A video plays only when the visitor presses play.
- Only customers who bought a product can review it: the visitor must be signed in, and the product must be
  on one of their confirmed (paid) website orders or paid shop bills. One review per product per customer
  (a rejected review can be sent again). Signed-out visitors see a sign-in button instead of the form.
- Submit a written or video review (name, rating, product bought, text or YouTube link, consent).
  Spam guard: a hidden field, and nothing is published without approval.
- Backend: Website > Customer Reviews. Approve, reject or reset each review.
- Optional customer photo, added by staff in the back end. Shown with the review once it is approved.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.2.0',
    'license': 'LGPL-3',
    'depends': ['website_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/uma_review_views.xml',
        'views/reviews_page.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'umaswadam_reviews/static/src/scss/reviews.scss',
            'umaswadam_reviews/static/src/js/reviews.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
