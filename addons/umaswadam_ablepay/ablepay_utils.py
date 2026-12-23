# -*- coding: utf-8 -*-
"""AblePay hash rules, from the Payment Gateway Integration Guide v2.0.1, appendix 2.

Requests: take every field except 'hash', sort them by name, keep the values that are not empty
(after trimming), join them with '|' after the salt, SHA-512, upper case.

Responses: the same rule over every field except 'hash'.

A JSON answer (payment status) is hashed as the salt followed by the JSON text of the answer
without its 'hash' field. That is how the guide's PHP sample reads, but it is not yet confirmed
against a live AblePay answer.
"""
import hashlib
import hmac
import json

ABLEPAY_COUNTRY = 'IND'


def clean(value):
    """AblePay hashes trimmed values, so we trim before signing and before sending."""
    if value is None:
        return ''
    return str(value).strip()


def sign_fields(salt, fields):
    parts = [salt]
    for name in sorted(fields):
        if name == 'hash':
            continue
        value = clean(fields[name])
        if value:
            parts.append(value)
    return hashlib.sha512('|'.join(parts).encode('utf-8')).hexdigest().upper()


def sign_json(salt, body):
    payload = {key: value for key, value in body.items() if key != 'hash'}
    text = json.dumps(payload, separators=(',', ':'))
    return hashlib.sha512((salt + text).encode('utf-8')).hexdigest().upper()


def hash_matches(received, expected):
    received = clean(received).upper()
    return bool(received) and hmac.compare_digest(received, expected)


def money(amount):
    return '%.2f' % (amount or 0.0)
