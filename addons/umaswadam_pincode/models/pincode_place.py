# -*- coding: utf-8 -*-
import logging
import time

from odoo import _, api, fields, models

from odoo.addons.umaswadam_pincode.tools import PINCODE_RE, fetch_place

_logger = logging.getLogger(__name__)

# A pincode India Post does not know is asked again after an hour (it may be new), and only kept in memory.
NOT_FOUND_TTL = 3600  # seconds
_not_found = {}


class PincodePlace(models.Model):
    """Where each Indian pincode is, as India Post answered. Postal districts do not change from one visit to
    the next, so each pincode is asked once and the answer is kept here."""
    _name = 'umaswadam.pincode.place'
    _description = 'Pincode place (India Post answer)'
    _order = 'pincode'
    _rec_name = 'pincode'

    pincode = fields.Char(required=True, index=True)
    districts = fields.Char(help="The pincode's postal districts, comma-separated. The first is the main one.")
    state_name = fields.Char(string='State')

    _sql_constraints = [
        ('pincode_uniq', 'unique(pincode)', 'Each pincode is saved once.'),
    ]

    @api.model
    def _uma_place(self, pincode):
        """Where an Indian pincode is.

        :return: {'districts': [...], 'state': str}; None when the pincode is not 6 digits or India Post does
                 not know it; False when India Post cannot be reached (callers then use the typed city).
        """
        pincode = (pincode or '').strip()
        if not PINCODE_RE.match(pincode):
            return None
        saved = self.sudo().search([('pincode', '=', pincode)], limit=1)
        if saved:
            return {
                'districts': [name.strip() for name in (saved.districts or '').split(',') if name.strip()],
                'state': saved.state_name or '',
            }
        asked_at = _not_found.get(pincode)
        if asked_at and time.monotonic() - asked_at < NOT_FOUND_TTL:
            return None
        place = fetch_place(pincode)
        if place is None:
            if len(_not_found) >= 5000:
                _not_found.clear()
            _not_found[pincode] = time.monotonic()
        elif place:
            self._uma_save(pincode, place)
        return place

    @api.model
    def _uma_save(self, pincode, place):
        """Save an answer. Two workers saving the same pincode at once do not clash: the second one is skipped,
        and a failed save never breaks the page that asked (the next visit asks India Post again)."""
        try:
            with self.env.cr.savepoint(flush=False):
                self.env.cr.execute("""
                    INSERT INTO umaswadam_pincode_place (pincode, districts, state_name, create_date, write_date)
                    VALUES (%s, %s, %s, now() at time zone 'UTC', now() at time zone 'UTC')
                    ON CONFLICT (pincode) DO NOTHING
                """, (pincode, ', '.join(place['districts']), place['state']))
        except Exception as error:  # noqa: BLE001 - saving is only a shortcut for the next visit
            _logger.warning('Could not save the place of pincode %s: %s', pincode, error)

    @api.model
    def _uma_pincode_problem(self, pincode, country):
        """Why an Indian address's pincode cannot be used, or '' when it can.

        The checkout refuses a pincode that is not 6 digits or that India Post does not know. When India Post
        cannot be reached the pincode is accepted, so a sale is never blocked by the postal service.
        """
        pincode = (pincode or '').strip()
        if not pincode or country.code != 'IN':
            return ''
        if not PINCODE_RE.match(pincode):
            return _('Enter a 6-digit pincode.')
        if self._uma_place(pincode) is None:
            return _('We could not find pincode %s. Please check the number.', pincode)
        return ''
