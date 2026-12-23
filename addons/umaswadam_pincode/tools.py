# -*- coding: utf-8 -*-
"""Pincode helpers shared by the address form, the delivery charge and the product page's delivery check."""
import json
import logging
import re
import urllib.request

_logger = logging.getLogger(__name__)

PINCODE_RE = re.compile(r'^[1-9][0-9]{5}$')
POSTAL_API = 'https://api.postalpincode.in/pincode/%s'
# India Post often takes 3 to 8 seconds to answer. An answer is saved, so each pincode waits only once.
POSTAL_TIMEOUT = 10  # seconds

# The postal service and Odoo's India state list spell these differently.
STATE_ALIASES = {'odisha': 'orissa', 'chhattisgarh': 'chattisgarh'}
# Words that do not tell two state names apart: "Andaman & Nicobar Islands" is "Andaman and Nicobar".
IGNORED_STATE_WORDS = {'and', 'islands', 'the'}


def fetch_place(pincode):
    """Ask India Post where a pincode is.

    :return: {'districts': [...], 'state': str} with every district the pincode's post offices are in (the
             first office's district first); None when India Post does not know the pincode; False when it
             cannot be reached or does not answer in time.
    """
    try:
        with urllib.request.urlopen(POSTAL_API % pincode, timeout=POSTAL_TIMEOUT) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except (OSError, ValueError) as error:
        _logger.warning('Pincode lookup for %s failed: %s', pincode, error)
        return False
    entry = payload[0] if isinstance(payload, list) and payload else {}
    if not isinstance(entry, dict):
        return False
    offices = entry.get('PostOffice') or []
    if entry.get('Status') != 'Success' or not offices:
        return None
    districts = []
    for office in offices:
        district = (office.get('District') or '').strip()
        if district and district not in districts:
            districts.append(district)
    if not districts:
        return None
    return {'districts': districts, 'state': (offices[0].get('State') or '').strip()}


def squash(text):
    """Lower case with no spaces: 'Gandhi Nagar' and 'Gandhinagar' are the same place."""
    return ''.join((text or '').lower().split())


def state_words(name):
    """The words that identify a state name, so 'Odisha' matches 'Orissa' and '&' matches 'and'."""
    words = re.findall(r'[a-z]+', (name or '').lower().replace('&', ' and '))
    words = [STATE_ALIASES.get(word, word) for word in words]
    return frozenset(word for word in words if word not in IGNORED_STATE_WORDS)


def find_state(env, country, state_name):
    """The res.country.state of this country whose name matches the postal service's state name."""
    wanted = state_words(state_name)
    if not wanted:
        return env['res.country.state']
    for state in env['res.country.state'].sudo().search([('country_id', '=', country.id)]):
        if state_words(state.name) == wanted:
            return state
    return env['res.country.state']
