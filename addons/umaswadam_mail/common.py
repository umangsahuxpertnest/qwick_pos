# -*- coding: utf-8 -*-
from markupsafe import Markup

from odoo.tools import format_amount


def uma_money(env, amount, currency):
    """An amount with its symbol, as HTML for the mails and the PDF. The PDF renderer garbles raw
    non-ASCII characters, so the rupee sign and the no-break space are written as HTML references."""
    text = format_amount(env, amount, currency)
    return Markup(text.replace('₹', '&#8377;').replace('\xa0', '&#160;'))
