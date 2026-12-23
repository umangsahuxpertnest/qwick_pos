# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged

from odoo.addons.umaswadam_pincode.controllers.main import PINCODE_RE, find_state, squash, state_words


@tagged('post_install', '-at_install')
class TestPincode(TransactionCase):

    def test_pincode_format(self):
        for valid in ('382721', '110001'):
            self.assertTrue(PINCODE_RE.match(valid), valid)
        for invalid in ('38272', '0827210', '082721', '38272A', ''):
            self.assertFalse(PINCODE_RE.match(invalid), invalid)

    def test_state_names_match_across_spelling(self):
        self.assertEqual(state_words('Andaman & Nicobar Islands'), state_words('Andaman and Nicobar'))
        self.assertEqual(state_words('Odisha'), state_words('Orissa'))
        self.assertEqual(state_words('Chhattisgarh'), state_words('Chattisgarh'))
        self.assertNotEqual(state_words('Gujarat'), state_words('Goa'))
        self.assertFalse(state_words(''))

    def test_find_state_in_india(self):
        india = self.env['res.country'].search([('code', '=', 'IN')], limit=1)
        self.assertTrue(india)
        self.assertEqual(find_state(self.env, india, 'Gujarat').code, 'GJ')
        self.assertFalse(find_state(self.env, india, 'Unknown Place'))

    def test_city_spacing_is_the_same_city(self):
        # The postal service says 'Gandhi Nagar'; the company's city is 'Gandhinagar'. Same city for delivery.
        self.assertEqual(squash('Gandhi Nagar'), squash('Gandhinagar'))
        self.assertEqual(squash(' Gandhinagar '), squash('gandhinagar'))
        self.assertNotEqual(squash('Ahmedabad'), squash('Gandhinagar'))


@tagged('post_install', '-at_install')
class TestPincodePlace(TransactionCase):
    """The saved India Post answers and the checkout's pincode rule. No network: India Post is replaced."""

    def setUp(self):
        super().setUp()
        from odoo.addons.umaswadam_pincode.models import pincode_place
        pincode_place._not_found.clear()
        self.Place = self.env['umaswadam.pincode.place']
        self.Place.search([]).unlink()  # start from no saved answers (the database may hold real ones)
        self.india = self.env['res.country'].search([('code', '=', 'IN')], limit=1)
        self.usa = self.env['res.country'].search([('code', '=', 'US')], limit=1)

    def _patch_fetch(self, answer):
        from unittest.mock import patch
        return patch('odoo.addons.umaswadam_pincode.models.pincode_place.fetch_place', return_value=answer)

    def test_saved_answer_is_used_without_asking(self):
        self.Place.create({'pincode': '380001', 'districts': 'Ahmedabad', 'state_name': 'Gujarat'})
        with self._patch_fetch(False) as fetch:
            place = self.Place._uma_place('380001')
        fetch.assert_not_called()
        self.assertEqual(place, {'districts': ['Ahmedabad'], 'state': 'Gujarat'})

    def test_new_answer_is_saved(self):
        answer = {'districts': ['Ahmedabad', 'Gandhi Nagar'], 'state': 'Gujarat'}
        with self._patch_fetch(answer):
            self.assertEqual(self.Place._uma_place('382424'), answer)
        saved = self.Place.search([('pincode', '=', '382424')])
        self.assertEqual(saved.districts, 'Ahmedabad, Gandhi Nagar')
        self.assertEqual(saved.state_name, 'Gujarat')
        with self._patch_fetch(False) as fetch:
            self.assertEqual(self.Place._uma_place('382424'), answer)
        fetch.assert_not_called()

    def test_unknown_pincode_is_asked_once_an_hour(self):
        with self._patch_fetch(None) as fetch:
            self.assertIsNone(self.Place._uma_place('387622'))
            self.assertIsNone(self.Place._uma_place('387622'))
        self.assertEqual(fetch.call_count, 1)
        self.assertFalse(self.Place.search([('pincode', '=', '387622')]))

    def test_unreachable_postal_service_is_not_saved(self):
        with self._patch_fetch(False) as fetch:
            self.assertIs(self.Place._uma_place('380015'), False)
            self.assertIs(self.Place._uma_place('380015'), False)
        self.assertEqual(fetch.call_count, 2)
        self.assertFalse(self.Place.search([('pincode', '=', '380015')]))

    def test_checkout_pincode_rule(self):
        self.Place.create({'pincode': '380001', 'districts': 'Ahmedabad', 'state_name': 'Gujarat'})
        problem = self.Place._uma_pincode_problem
        self.assertFalse(problem('380001', self.india))
        self.assertIn('6-digit', problem('38000', self.india))
        with self._patch_fetch(None):
            self.assertIn('387622', problem('387622', self.india))
        with self._patch_fetch(False):
            self.assertFalse(problem('380015', self.india), 'India Post down: accepted, never blocks a sale')
        self.assertFalse(problem('', self.india), 'an empty pincode is left to the required-field check')
        self.assertFalse(problem('90210', self.usa), 'other countries are not changed')

    def test_postal_answer_parsing(self):
        import io
        import json
        from unittest.mock import patch
        from odoo.addons.umaswadam_pincode.tools import fetch_place

        def answer(payload):
            return patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(payload).encode()))

        offices = [{'District': 'Ahmedabad', 'State': 'Gujarat'}, {'District': 'Gandhi Nagar', 'State': 'Gujarat'},
                   {'District': 'Ahmedabad', 'State': 'Gujarat'}]
        with answer([{'Status': 'Success', 'PostOffice': offices}]):
            self.assertEqual(fetch_place('382424'), {'districts': ['Ahmedabad', 'Gandhi Nagar'], 'state': 'Gujarat'})
        with answer([{'Status': 'Error', 'PostOffice': None}]):
            self.assertIsNone(fetch_place('387622'))
        with patch('urllib.request.urlopen', side_effect=TimeoutError('timed out')):
            self.assertIs(fetch_place('382721'), False)
