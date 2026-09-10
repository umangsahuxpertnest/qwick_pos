# -*- coding: utf-8 -*-
"""
Valor Paytech Wrapper API client.

Wraps the 4 core endpoints needed for POS card-present integration:
    - publish      : send a sale to the terminal
    - status       : poll for the transaction result
    - cancel       : cancel an in-flight transaction
    - device_status: check if the terminal is online

The full transaction vocabulary (all TRAN_MODE/TRAN_CODE combos and request
tags) lives alongside this client — see valor_constants.py and
doc/SPEC_REFERENCE.md (Valor POS Integration Specification v1.0.8).
"""
import logging
import uuid
import requests

from .valor_constants import (
    TranMode, TranCode, PaperReceipt, ReportType, DownloadTag,
    STATE_SUCCESS, describe_response_code, is_approved_code,
)

_logger = logging.getLogger(__name__)


# === Valor Wrapper API endpoints ===========================================
# The POST wrapper calls (publish / status / cancel) go to the securelink
# host on port 4430. The JSON body carries appid/appkey/epi.
SANDBOX_BASE_URL = "https://securelink-staging.valorpaytech.com:4430"
PRODUCTION_BASE_URL = "https://securelink.valorpaytech.com"

# Device status is a SEPARATE REST endpoint (GET, auth via headers) on a
# different host — NOT the securelink wrapper host. See:
#   https://valorapi.readme.io/reference/valor-connect-api
# NOTE: confirm the production host with Valor; the UAT/demo host is below.
SANDBOX_DEVICE_STATUS_URL = "https://demo.valorpaytech.com"
PRODUCTION_DEVICE_STATUS_URL = "https://online.valorpaytech.com"
DEVICE_STATUS_PATH = "/api/vc/devices/status"

DEFAULT_TIMEOUT = 30  # seconds for publish/cancel
STATUS_TIMEOUT = 10   # shorter for polling


class ValorAPIError(Exception):
    """Raised when the Valor API returns a non-recoverable error."""
    pass


class ValorClient:
    """Stateless HTTP client for one merchant + terminal pair."""

    def __init__(self, app_id, app_key, epi, channel_id=None,
                 isv_cert_id=None, environment='sandbox'):
        if not app_id or not app_key or not epi:
            raise ValueError("ValorClient requires app_id, app_key and epi")
        self.app_id = app_id
        self.app_key = app_key
        self.epi = epi
        self.channel_id = channel_id
        self.isv_cert_id = isv_cert_id
        self.is_production = environment == 'production'
        self.base_url = (PRODUCTION_BASE_URL if self.is_production
                         else SANDBOX_BASE_URL)
        self.device_status_url = (PRODUCTION_DEVICE_STATUS_URL
                                  if self.is_production
                                  else SANDBOX_DEVICE_STATUS_URL)

    # -- internal -----------------------------------------------------------
    @staticmethod
    def _handle_http_error(resp, url):
        """Raise ValorAPIError including the response body for diagnosis.

        Valor returns a JSON (or text) body on 4xx/5xx that explains the
        rejection — raise_for_status() alone hides it, which made 400s
        impossible to debug.
        """
        body = (resp.text or '').strip()
        _logger.error("Valor HTTP %s on %s — body: %s",
                      resp.status_code, url, body[:1000])
        raise ValorAPIError(
            "Valor returned HTTP %s: %s" % (resp.status_code, body[:500]))

    def _post(self, path, payload, timeout=DEFAULT_TIMEOUT):
        url = f"{self.base_url}{path}"
        _logger.info("Valor POST %s payload=%s", url,
                     {k: v for k, v in payload.items() if k != 'appkey'})
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            if not resp.ok:
                self._handle_http_error(resp, url)
            data = resp.json()
            _logger.info("Valor response: %s", data)
            return data
        except requests.exceptions.Timeout:
            _logger.error("Valor request timed out: %s", url)
            raise ValorAPIError("Request to Valor timed out")
        except requests.exceptions.RequestException as e:
            _logger.error("Valor request failed: %s", e)
            raise ValorAPIError(str(e))
        except ValueError:
            _logger.error("Valor returned non-JSON response")
            raise ValorAPIError("Invalid response from Valor")

    def _get(self, base_url, path, headers=None, timeout=STATUS_TIMEOUT):
        url = f"{base_url}{path}"
        _logger.info("Valor GET %s", url)
        try:
            resp = requests.get(url, headers=headers or {}, timeout=timeout)
            if not resp.ok:
                self._handle_http_error(resp, url)
            data = resp.json()
            _logger.info("Valor response: %s", data)
            return data
        except requests.exceptions.Timeout:
            _logger.error("Valor request timed out: %s", url)
            raise ValorAPIError("Request to Valor timed out")
        except requests.exceptions.RequestException as e:
            _logger.error("Valor request failed: %s", e)
            raise ValorAPIError(str(e))
        except ValueError:
            _logger.error("Valor returned non-JSON response")
            raise ValorAPIError("Invalid response from Valor")

    def _auth_payload(self):
        """Standard auth block included in every request."""
        body = {
            'appid': self.app_id,
            'appkey': self.app_key,
            'epi': self.epi,
            # "2" suppresses intermediate processing-state messages so the
            # status poll returns the final result; per Valor Publish API docs.
            'version': '2',
        }
        if self.channel_id:
            body['channel_id'] = self.channel_id
        if self.isv_cert_id:
            body['isv_cert_id'] = self.isv_cert_id
        return body

    @staticmethod
    def new_req_txn_id():
        """Generate a unique request id (max 25 chars per Valor spec)."""
        return uuid.uuid4().hex[:25]

    # -- public API ---------------------------------------------------------
    def publish(self, amount, req_txn_id=None, tran_mode='1', tran_code='1',
                invoice_number=None, extra_payload=None):
        """
        Send a sale request to the physical terminal.

        :param amount: Decimal/float amount (e.g. 10.50 for $10.50)
        :param req_txn_id: Optional unique id; auto-generated if not given
        :param tran_mode: 1 = Sale (default), see Valor docs
        :param tran_code: 1 = Credit (default), see Valor docs
        :param invoice_number: Optional invoice / POS order reference
        :param extra_payload: Dict merged into the payload (tip, surcharge…)
        :return: dict with at least 'req_txn_id' so caller can poll status
        """
        req_txn_id = req_txn_id or self.new_req_txn_id()
        # Valor expects amount in cents as a string
        amount_cents = str(int(round(float(amount) * 100)))

        payload = self._auth_payload()
        payload.update({
            'txn_type': 'vc_publish',
            'payload': {
                'TRAN_MODE': str(tran_mode),
                'TRAN_CODE': str(tran_code),
                'AMOUNT': amount_cents,
                'REQ_TXN_ID': req_txn_id,
            },
        })
        if invoice_number:
            payload['payload']['INVOICE_NUMBER'] = invoice_number
        if extra_payload:
            payload['payload'].update(extra_payload)

        result = self._post('/?publish', payload)
        result['req_txn_id'] = req_txn_id  # echo back for the caller
        return result

    def status(self, req_txn_id):
        """Poll the status of a previously-published transaction."""
        payload = self._auth_payload()
        payload.update({
            'txn_type': 'vc_status',
            'req_txn_id': req_txn_id,
        })
        return self._post('/?status', payload, timeout=STATUS_TIMEOUT)

    def cancel(self, req_txn_id):
        """Cancel an in-flight transaction."""
        payload = self._auth_payload()
        payload.update({
            'txn_type': 'vc_cancel',
            'req_txn_id': req_txn_id,
        })
        return self._post('/?cancel', payload)

    def device_status(self):
        """Check whether terminals are online and reachable.

        Unlike publish/status/cancel, this is a GET to the REST host with
        appid/appkey passed as HTTP headers (no body, no epi, no txn_type).
        Returns the raw response, e.g.::

            {"code": 200, "status": "OK", "devices": [
                {"EPI": "2319913808", "isOnline": "1", "Label": "Device1",
                 "channel_id": "...", "topic": "..."}]}

        Use device_is_online() to check this terminal's EPI specifically.
        """
        headers = {
            'appid': self.app_id,
            'appkey': self.app_key,
        }
        return self._get(self.device_status_url, DEVICE_STATUS_PATH,
                         headers=headers, timeout=STATUS_TIMEOUT)

    def device_is_online(self):
        """Return True if this client's EPI reports isOnline == '1'."""
        result = self.device_status()
        for dev in result.get('devices', []):
            if str(dev.get('EPI')) == str(self.epi):
                return str(dev.get('isOnline')) == '1'
        # EPI not present in the merchant's device list at all
        return False

    def refund(self, ref_txn_id, amount, rrn=None, auth_code=None,
               surcharge_indicator=0):
        """
        Refund a previous sale by referencing its txnid.
        Uses the Merchant API /?refund endpoint, NOT the Wrapper API.
        """
        payload = self._auth_payload()
        payload.update({
            'txn_type': 'refund',
            'amount': float(amount),
            'ref_txn_id': str(ref_txn_id),
            'sale_refund': '1',
            'surchargeIndicator': surcharge_indicator,
        })
        if rrn:
            payload['rrn'] = rrn
        if auth_code:
            payload['auth_code'] = auth_code
        return self._post('/?refund', payload)

    # == Full transaction vocabulary (Integration Spec v1.0.8) =============
    # Every terminal operation is a (TRAN_MODE, TRAN_CODE) pair plus optional
    # request tags. The wrapper carries the device-level JSON in `payload`.

    @staticmethod
    def _amount_cents(amount):
        """Spec amounts are in cents with no decimal (e.g. $10 -> "1000")."""
        return str(int(round(float(amount) * 100)))

    # Request tags that pass straight through as 0/1 flags or values.
    _PASSTHROUGH_TAGS = (
        'TIP_ENTRY', 'TIP_EDITABLE', 'TIP_AMOUNT', 'ONLINETIP_CONFIRM',
        'SIGNATURE', 'MOBILE_ENTRY', 'MOBILE_NUMBER', 'PAPER_RECEIPT',
        'VOID_CONFIRMATION', 'TIP_CONFIRMATION', 'TICKET_CONFIRMATION',
        'AMT_CONFIRM', 'TIPADJ_CONFIRM', 'WARNING_CONFIRM',
        'CANCEL_CONFIRMATION', 'SETTLE_CONFIRMATION',
        'CASHBACK_AMOUNT', 'SERIAL_NO', 'EMAIL', 'INVOICENUMBER',
        'INITIATOR_NAME', 'DISPLAY_ITEM', 'REPORTS', 'DOWNLOAD_TAG',
        'TRAN_NO', 'CARD_NO',
    )

    def transact(self, tran_mode, tran_code, amount=None, req_txn_id=None,
                 tran_no=None, card_no=None, tags=None, line_items=None,
                 discount_list=None, address_details=None):
        """
        Generic terminal transaction.

        :param tran_mode/tran_code: see valor_constants.TranMode / TranCode
        :param amount: dollar amount; converted to spec cents. Omit for
                       balance/settlement/reprint/report style calls.
        :param req_txn_id: idempotency key (auto-generated if not given)
        :param tran_no/card_no: reference an existing txn (Void/Tip/Ticket)
        :param tags: dict of any request tags (TIP_ENTRY, SIGNATURE, ...)
        :param line_items/discount_list/address_details: optional lists
        :return: raw wrapper response dict with 'req_txn_id' echoed back
        """
        req_txn_id = req_txn_id or self.new_req_txn_id()
        inner = {
            'TRAN_MODE': str(tran_mode),
            'TRAN_CODE': str(tran_code),
            'REQ_TXN_ID': req_txn_id,
        }
        if amount is not None:
            inner['AMOUNT'] = self._amount_cents(amount)
        if tran_no is not None:
            inner['TRAN_NO'] = str(tran_no)
        if card_no is not None:
            inner['CARD_NO'] = str(card_no)
        for key, val in (tags or {}).items():
            if val is not None:
                inner[key] = str(val)
        if line_items:
            inner['lineItems'] = line_items
        if discount_list:
            inner['DISCOUNT_LIST'] = discount_list
        if address_details:
            inner['addressDetails'] = address_details

        payload = self._auth_payload()
        payload.update({'txn_type': 'vc_publish', 'payload': inner})
        result = self._post('/?publish', payload)
        result['req_txn_id'] = req_txn_id
        return result

    # -- sales -------------------------------------------------------------
    def credit_sale(self, amount, **kw):
        return self.transact(TranMode.CREDIT, TranCode.SALE, amount, **kw)

    def debit_sale(self, amount, cashback=None, **kw):
        tags = kw.pop('tags', {}) or {}
        if cashback is not None:
            tags['CASHBACK_AMOUNT'] = self._amount_cents(cashback)
        return self.transact(TranMode.DEBIT, TranCode.SALE, amount,
                             tags=tags, **kw)

    def cash_sale(self, amount, **kw):
        return self.transact(TranMode.CASH, TranCode.SALE, amount, **kw)

    def ebt_food_sale(self, amount, **kw):
        return self.transact(TranMode.EBT_FOOD, TranCode.SALE, amount, **kw)

    def ebt_voucher_sale(self, amount, **kw):
        return self.transact(TranMode.EBT_FOOD, TranCode.EBT_VOUCHER_SALE,
                             amount, **kw)

    def ebt_cash_sale(self, amount, **kw):
        return self.transact(TranMode.EBT_CASH, TranCode.SALE, amount, **kw)

    def gift_sale(self, amount, **kw):
        return self.transact(TranMode.GIFT, TranCode.SALE, amount, **kw)

    # -- refunds -----------------------------------------------------------
    def credit_refund(self, amount, **kw):
        return self.transact(TranMode.CREDIT, TranCode.REFUND, amount, **kw)

    def debit_refund(self, amount, **kw):
        return self.transact(TranMode.DEBIT, TranCode.REFUND, amount, **kw)

    def cash_refund(self, amount, **kw):
        return self.transact(TranMode.CASH, TranCode.REFUND, amount, **kw)

    def ebt_food_refund(self, amount, **kw):
        return self.transact(TranMode.EBT_FOOD, TranCode.REFUND, amount, **kw)

    # -- auth / completion / void / tip ------------------------------------
    def credit_preauth(self, amount, **kw):
        return self.transact(TranMode.CREDIT, TranCode.PREAUTH, amount, **kw)

    def ticket_completion(self, amount, tran_no=None, card_no=None, **kw):
        return self.transact(TranMode.FETCH, TranCode.TICKET, amount,
                             tran_no=tran_no, card_no=card_no, **kw)

    def void(self, tran_no=None, card_no=None, **kw):
        return self.transact(TranMode.FETCH, TranCode.VOID,
                             tran_no=tran_no, card_no=card_no, **kw)

    def tip_adjustment(self, tip_amount, tran_no=None, card_no=None, **kw):
        tags = kw.pop('tags', {}) or {}
        tags['TIP_AMOUNT'] = self._amount_cents(tip_amount)
        return self.transact(TranMode.FETCH, TranCode.TIP_ADJUSTMENT,
                             tran_no=tran_no, card_no=card_no, tags=tags, **kw)

    # -- balances ----------------------------------------------------------
    def ebt_food_balance(self, **kw):
        return self.transact(TranMode.EBT_FOOD, TranCode.BALANCE, **kw)

    def ebt_cash_balance(self, **kw):
        return self.transact(TranMode.EBT_CASH, TranCode.BALANCE, **kw)

    def ebt_withdrawal(self, amount, **kw):
        return self.transact(TranMode.EBT_CASH, TranCode.WITHDRAWAL,
                             amount, **kw)

    # -- gift card lifecycle ----------------------------------------------
    def gift_add_value(self, amount, **kw):
        return self.transact(TranMode.GIFT, TranCode.GIFT_ADD_VALUE,
                             amount, **kw)

    def gift_activation(self, **kw):
        return self.transact(TranMode.GIFT, TranCode.GIFT_ACTIVATION, **kw)

    def gift_deactivation(self, **kw):
        return self.transact(TranMode.GIFT, TranCode.GIFT_DEACTIVATION, **kw)

    def gift_balance(self, **kw):
        return self.transact(TranMode.GIFT, TranCode.BALANCE_INQUIRY, **kw)

    # -- batch / housekeeping ---------------------------------------------
    def settlement(self, confirm=True, **kw):
        tags = kw.pop('tags', {}) or {}
        tags.setdefault('SETTLE_CONFIRMATION', '1' if confirm else '0')
        return self.transact(TranMode.FETCH, TranCode.SETTLEMENT,
                             tags=tags, **kw)

    def reprint(self, **kw):
        return self.transact(TranMode.FETCH, TranCode.REPRINT, **kw)

    def reports(self, report_type=ReportType.OPEN_SUMMARY, **kw):
        tags = kw.pop('tags', {}) or {}
        tags['REPORTS'] = str(report_type)
        return self.transact(TranMode.FETCH, TranCode.REPORTS, tags=tags, **kw)

    def download(self, what=DownloadTag.PARAMETER):
        """App (10) or parameter (11) download — payload is just DOWNLOAD_TAG."""
        payload = self._auth_payload()
        payload.update({'txn_type': 'vc_publish',
                        'payload': {'DOWNLOAD_TAG': str(what)}})
        return self._post('/?publish', payload)

    # == Response normalisation (Integration Spec p.22-25) =================
    @staticmethod
    def normalize_response(response):
        """
        Flatten a Valor terminal/wrapper response into a stable dict.

        Handles both the device-level spec shape (STATE/CODE/MASKED_PAN...)
        and is tolerant of the wrapper transport wrapping it under 'response'
        or 'payload'. Amount fields are converted from cents to float dollars.
        """
        data = response or {}
        # Unwrap if the wrapper nested the device JSON.
        for key in ('response', 'payload', 'data'):
            if isinstance(data.get(key), dict):
                inner = dict(data)
                inner.update(data[key])
                data = inner
                break

        def cents(v):
            try:
                return int(str(v)) / 100.0
            except (TypeError, ValueError):
                return None

        state = str(data.get('STATE', data.get('state', ''))).strip()
        code = data.get('CODE') or data.get('code')
        error_code = data.get('ERROR_CODE') or data.get('error_no')
        is_partial = str(data.get('PARTIAL', '0')).strip() == '1'

        if state == STATE_SUCCESS:
            status = 'partial' if is_partial else 'approved'
        elif state:
            status = 'declined'
        else:
            status = 'unknown'

        return {
            'status': status,                       # approved/partial/declined/unknown
            'state': state,
            'approved': state == STATE_SUCCESS,
            'is_partial': is_partial,
            'amount': cents(data.get('AMOUNT')),
            'amount_due': cents(data.get('AMOUNT_DUE')),
            'tip_amount': cents(data.get('TIP_AMOUNT')),
            'surcharge_amount': cents(data.get('SURCHARGE_AMOUNT')),
            'total_amount': cents(data.get('TOTAL_AMOUNT')),
            'cashback_amount': cents(data.get('CASHBACK_AMOUNT')),
            'masked_pan': data.get('MASKED_PAN'),
            'card_brand': data.get('ISSUER'),
            'card_holder_name': data.get('CARDHOLDER_NAME'),
            'entry_mode': data.get('ENTRY_MODE'),
            'expiry_date': data.get('EXPIRY_DATE'),
            'aid': data.get('AID'),
            'tvr': data.get('TVR'),
            'rrn': data.get('RRN'),
            'auth_code': code,
            'auth_text': data.get('AUTH_RSP_TEXT'),
            'tran_no': data.get('TRAN_NO'),
            'txn_id': data.get('TXN_ID') or data.get('txnid'),
            'batch_no': data.get('BATCH_NO'),
            'tran_type': data.get('TRAN_TYPE'),
            'tran_method': data.get('TRAN_METHOD'),
            'serial_no': data.get('SERIAL_NO'),
            'date': data.get('DATE'),
            'response_code': code or error_code,
            'response_desc': (describe_response_code(code)
                              or data.get('ERROR_MSG')
                              or data.get('AUTH_RSP_TEXT')),
            'error_code': error_code,
            'error_msg': data.get('ERROR_MSG'),
            'code_is_approval': is_approved_code(code),
            'raw': response,
        }
