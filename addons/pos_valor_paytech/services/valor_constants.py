# -*- coding: utf-8 -*-
"""
Constants transcribed from the official Valor POS Integration Specification
v1.0.8 (see doc/VALOR_POS_Integration_Specification_v1.0.8.pdf).

Everything the terminal understands is keyed off a (TRAN_MODE, TRAN_CODE)
pair plus a set of optional request "tags". Responses come back with a STATE
flag and a set of response tags. This module is the single source of truth
for those values so the client and models never hard-code magic strings.
"""


# === TRAN_MODE (spec p.14) =================================================
class TranMode:
    CREDIT = '1'
    DEBIT = '2'
    EBT_FOOD = '3'
    EBT_CASH = '4'
    GIFT = '5'
    CASH = '6'
    # 0 = "fetch transaction" — used for Void, Tip Adjust, Ticket, Settlement,
    # Reprint and Reports (operations on an existing/!card-present txn).
    FETCH = '0'


# === TRAN_CODE (spec p.14) =================================================
class TranCode:
    SALE = '1'
    VOID = '2'
    PREAUTH = '3'
    TICKET = '4'            # a.k.a. Completion / Post-Auth
    REFUND = '5'
    EBT_VOUCHER_SALE = '6'  # EBT FOOD only
    BALANCE = '8'           # EBT FOOD / EBT CASH balance
    SETTLEMENT = '9'
    REPRINT = '11'
    REPORTS = '12'
    TIP_ADJUSTMENT = '20'
    BALANCE_INQUIRY = '38'  # gift balance
    WITHDRAWAL = '44'       # EBT CASH only
    GIFT_ACTIVATION = '49'
    GIFT_DEACTIVATION = '50'
    GIFT_ADD_VALUE = '51'


# Valid (mode, code) combinations explicitly listed in the spec (p.14-15).
# Keyed by a friendly operation name -> (TRAN_MODE, TRAN_CODE).
TRANSACTION_COMBOS = {
    'credit_sale': (TranMode.CREDIT, TranCode.SALE),
    'credit_refund': (TranMode.CREDIT, TranCode.REFUND),
    'credit_preauth': (TranMode.CREDIT, TranCode.PREAUTH),
    'void': (TranMode.FETCH, TranCode.VOID),
    'tip_adjustment': (TranMode.FETCH, TranCode.TIP_ADJUSTMENT),
    'ticket_completion': (TranMode.FETCH, TranCode.TICKET),
    'debit_sale': (TranMode.DEBIT, TranCode.SALE),
    'debit_refund': (TranMode.DEBIT, TranCode.REFUND),
    'ebt_food_sale': (TranMode.EBT_FOOD, TranCode.SALE),
    'ebt_voucher_sale': (TranMode.EBT_FOOD, TranCode.EBT_VOUCHER_SALE),
    'ebt_food_balance': (TranMode.EBT_FOOD, TranCode.BALANCE),
    'ebt_food_refund': (TranMode.EBT_FOOD, TranCode.REFUND),
    'ebt_cash_sale': (TranMode.EBT_CASH, TranCode.SALE),
    'ebt_cash_balance': (TranMode.EBT_CASH, TranCode.BALANCE),
    'ebt_withdrawal': (TranMode.EBT_CASH, TranCode.WITHDRAWAL),
    'cash_sale': (TranMode.CASH, TranCode.SALE),
    'cash_refund': (TranMode.CASH, TranCode.REFUND),
    'gift_sale': (TranMode.GIFT, TranCode.SALE),
    'gift_activation': (TranMode.GIFT, TranCode.GIFT_ACTIVATION),
    'gift_deactivation': (TranMode.GIFT, TranCode.GIFT_DEACTIVATION),
    'gift_balance': (TranMode.GIFT, TranCode.BALANCE_INQUIRY),
    'gift_add_value': (TranMode.GIFT, TranCode.GIFT_ADD_VALUE),
    'reports': (TranMode.FETCH, TranCode.REPORTS),
    'settlement': (TranMode.FETCH, TranCode.SETTLEMENT),
    'reprint': (TranMode.FETCH, TranCode.REPRINT),
}


# === PAPER_RECEIPT values (spec p.16) ======================================
class PaperReceipt:
    TMS_DEFAULT = '0'      # follow Valor TMS configuration
    ELECTRONIC_ONLY = '1'  # SMS / e-receipt only
    PAPER_ONLY = '2'       # print only
    TMS_DEFAULT_ALT = '3'  # also follows TMS config


# === REPORTS values (spec p.21) ============================================
class ReportType:
    OPEN_SUMMARY = '1'
    CLOSE_SUMMARY = '2'
    DETAIL = '3'
    TIP = '4'


# === DOWNLOAD_TAG values (spec p.21) =======================================
class DownloadTag:
    APPLICATION = '10'
    PARAMETER = '11'


# === Response STATE (spec p.22 / p.25) =====================================
STATE_SUCCESS = '0'
STATE_FAILED = '-1'


# === Switch response codes (spec p.81-84) ==================================
# CODE -> human description. Used to explain declines on receipts / audit log.
SWITCH_RESPONSE_CODES = {
    '00': 'Approved',
    '01': 'Refer to issuer',
    '02': 'Refer to issuer - Special condition',
    '03': 'Invalid Merchant ID',
    '04': 'Pick up card (no fraud)',
    '05': 'Do not honor',
    '06': 'General error',
    '07': 'Pick up card, special condition (fraud account)',
    '08': 'Honor Mastercard with ID',
    '10': 'Approve for partial amount',
    '11': 'Approve VIP',
    '12': 'Invalid transaction',
    '13': 'Invalid amount',
    '14': 'Invalid account number',
    '15': 'No such issuer',
    '19': 'Re-enter transaction',
    '21': 'Unable to back out transaction',
    '25': 'Unable to locate the account number',
    '28': 'File is temporarily unavailable',
    '30': 'Format error',
    '33': 'Unmatched card expiry date',
    '34': 'Suspected counterfeit card',
    '39': 'No credit account',
    '41': 'Lost card, pick up (fraud account)',
    '43': 'Stolen card, pick up (fraud account)',
    '51': 'Insufficient funds',
    '52': 'No checking account',
    '53': 'No savings account',
    '54': 'Expired card',
    '55': 'Incorrect PIN or PIN length error',
    '56': 'No card record',
    '57': 'Transaction not permitted to cardholder',
    '58': 'Transaction not permitted to terminal',
    '61': 'Exceeds withdrawal limit',
    '62': 'Invalid service code, restricted',
    '63': 'Security violation',
    '65': 'Activity limit exceeded',
    '75': 'PIN tries exceeded',
    '76': 'Unable to locate, no match',
    '77': 'Inconsistent, reversed, or repeat data',
    '78': 'No account',
    '79': 'Already reversed at switch',
    '80': 'No financial impact (reversal of declined original)',
    '81': 'Cryptographic error',
    '82': 'CVV data is not correct',
    '83': 'Cannot verify PIN',
    '85': 'No reason to decline',
    '86': 'Cannot verify PIN',
    '91': 'Issuer unavailable or switch inoperative',
    '92': 'Destination not found',
    '93': 'Violation, cannot complete',
    '94': 'Unable to locate, no match',
    '96': 'System malfunction',
    'A1': 'POS device authentication successful',
    'A2': 'POS device authentication not successful',
    'A3': 'POS device deactivation successful',
    'B1': 'Surcharge amount not permitted on debit cards or EBT food stamps',
    'B2': 'Surcharge amount not supported by debit network issuer',
    'CV': 'Card Type Verification Error',
    'D3': 'Transaction failure due to missing or invalid 3D-Secure cryptogram',
    'E1': 'Encryption is not configured',
    'E2': 'Terminal is not authenticated',
    'E3': 'Data could not be decrypted',
    'EA': 'Verification error',
    'EB': 'Verification error',
    'EC': 'Verification error',
    'HV': 'Hierarchy Verification Error',
    'K0': 'Token request was processed',
    'K1': 'Tokenization is not configured',
    'K2': 'Terminal is not authenticated',
    'K3': 'Data could not be de-tokenized',
    'M0': 'Mastercard: Canada region-issued Domestic Debit not allowed',
    'N3': 'Cash back service not available',
    'N4': 'Exceeds issuer withdrawal limit',
    'N7': 'CVV2 value supplied is invalid',
    'P0': 'Contact Merchant Services/Technical Support',
    'P1': 'Contact Merchant Services/Technical Support',
    'P2': 'Contact Merchant Services/Technical Support',
    'P3': 'Contact Merchant Services/Technical Support',
    'P4': 'Contact Merchant Services/Technical Support',
    'P5': 'Contact Merchant Services/Technical Support',
    'P6': 'Contact Merchant Services/Technical Support',
    'Q1': 'Card authentication failed',
    'R0': 'Customer requested stop of specific recurring payment',
    'R1': 'Customer requested stop of all recurring payments from merchant',
    'R3': 'All recurring payments cancelled for the card number',
    'S0': 'The PAN used in the transaction is inactive',
    'S1': 'The Mod-10 check failed',
    'S5': 'Decline - no preauthorization found',
    'S9': 'Maximum working balance exceeded',
    'SA': 'The Authorization Server is shut down',
    'SB': 'Invalid card status - status is other than active',
    'SC': 'Unknown dealer/store code - special edit',
    'SD': 'Maximum number of recharges is exceeded',
    'SE': 'Card was already used',
    'SF': 'Manual transactions not allowed',
    'SH': 'Transaction type was unknown',
    'SJ': 'An invalid tender type was submitted',
    'SK': 'Invalid customer type / PIN was locked',
    'SL': 'The maximum number of redemptions was exceeded',
    'SM': 'The maximum number of PAN tries was exceeded',
    'SP': 'The card was already issued',
    'SR': 'The card was not issued',
    'SS': 'First check is okay and has been converted',
    'T0': 'The check is okay but cannot be converted',
    'T1': 'This is a declined transaction',
    'T2': 'Invalid ABA number, not an ACH participant',
    'T3': 'Amount greater than the limit',
    'V1': 'Daily threshold exceeded',
}

# Codes that mean "approved" (full or partial).
APPROVAL_CODES = {'00', '08', '10', '11', '85'}


def describe_response_code(code):
    """Return the human description for a switch response code, or a fallback."""
    if not code:
        return ''
    return SWITCH_RESPONSE_CODES.get(str(code).strip().upper(),
                                     'Unknown response code %s' % code)


def is_approved_code(code):
    """True if the given switch response CODE represents an approval."""
    return str(code or '').strip().upper() in APPROVAL_CODES
