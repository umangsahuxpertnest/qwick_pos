# Valor POS Integration — Spec Reference (v1.0.8)

Quick-reference index of **VALOR_POS_Integration_Specification_v1.0.8.pdf** (in
this folder). The machine-readable version of these tables lives in
[`services/valor_constants.py`](../services/valor_constants.py); the client
methods that send each transaction are in
[`services/valor_client.py`](../services/valor_client.py).

> Source of truth is the PDF. If they ever disagree, the PDF wins — update the
> constants module to match and re-run the smoke test.

## Connection modes (spec p.13)

| Mode | Transport | Notes |
|---|---|---|
| TCP | Ethernet/WiFi, port **5000** | terminal shows IP + "Server is Waiting for Transaction" |
| WebSocket | Ethernet/WiFi | |
| **Valor Connect** | MQTT (TLS) via cloud | Ethernet/WiFi/GPRS. Terminal shows "Waiting for Valor Connect". Channel ID generated in portal. **This is what this module uses (via the HTTP Wrapper API front-end).** |

After sending a request, the client must **wait 90–180 seconds** for the
response (spec p.13, p.90).

## TRAN_MODE × TRAN_CODE (spec p.14)

`TRAN_MODE`: Credit `1`, Debit `2`, EBT Food `3`, EBT Cash `4`, Gift `5`,
Cash `6`, Fetch `0` (void/tip/ticket/settle/reprint/reports).

`TRAN_CODE`: Sale `1`, Void `2`, PreAuth `3`, Ticket/Completion `4`, Refund `5`,
EBT Voucher Sale `6`, Balance `8`, Settlement `9`, Reprint `11`, Reports `12`,
Tip Adjust `20`, Balance Inquiry `38`, Withdrawal `44`, Gift Activate `49`,
Gift Deactivate `50`, Gift Add Value `51`.

| Operation | mode,code | Client method |
|---|---|---|
| Credit Sale | 1,1 | `credit_sale(amount)` |
| Credit Refund | 1,5 | `credit_refund(amount)` |
| Credit PreAuth | 1,3 | `credit_preauth(amount)` |
| Ticket (Completion) | 0,4 | `ticket_completion(amount, tran_no=…)` |
| Void | 0,2 | `void(tran_no=…)` / `void(card_no=…)` |
| Tip Adjustment | 0,20 | `tip_adjustment(tip, tran_no=…)` |
| Debit Sale (+cashback) | 2,1 | `debit_sale(amount, cashback=…)` |
| Debit Refund | 2,5 | `debit_refund(amount)` |
| EBT Food Sale | 3,1 | `ebt_food_sale(amount)` |
| EBT Voucher Sale | 3,6 | `ebt_voucher_sale(amount)` |
| EBT Food Balance | 3,8 | `ebt_food_balance()` |
| EBT Food Refund | 3,5 | `ebt_food_refund(amount)` |
| EBT Cash Sale | 4,1 | `ebt_cash_sale(amount)` |
| EBT Cash Balance | 4,8 | `ebt_cash_balance()` |
| EBT Withdrawal | 4,44 | `ebt_withdrawal(amount)` |
| Cash Sale | 6,1 | `cash_sale(amount)` |
| Cash Refund | 6,5 | `cash_refund(amount)` |
| Gift Sale | 5,1 | `gift_sale(amount)` |
| Gift Add Value | 5,51 | `gift_add_value(amount)` |
| Gift Activation | 5,49 | `gift_activation()` |
| Gift Deactivation | 5,50 | `gift_deactivation()` |
| Gift Balance | 5,38 | `gift_balance()` |
| Settlement | 0,9 | `settlement(confirm=True)` |
| Reports | 0,12 | `reports(report_type)` |
| Reprint | 0,11 | `reprint()` |
| App / Param download | — | `download(DownloadTag.PARAMETER)` |

Any of these also accept `tags={...}` for the request tags below, plus
`line_items`, `discount_list`, `address_details`. Or call `transact(mode, code, …)`
directly for a combo not wrapped above.

## Request tags (spec p.14-21)

Flags are `"1"`=enable / `"0"`=disable unless noted.

`TIP_ENTRY`, `TIP_EDITABLE`, `TIP_AMOUNT` (cents), `ONLINETIP_CONFIRM`,
`SIGNATURE`, `MOBILE_ENTRY`, `MOBILE_NUMBER`, `PAPER_RECEIPT`
(`0`/`3`=TMS, `1`=e-receipt only, `2`=paper only), `VOID_CONFIRMATION`,
`TIP_CONFIRMATION`, `TICKET_CONFIRMATION`, `AMT_CONFIRM`, `TIPADJ_CONFIRM`,
`WARNING_CONFIRM`, `CANCEL_CONFIRMATION`, `SETTLE_CONFIRMATION`,
`CASHBACK_AMOUNT` (cents, debit/EBT), `SERIAL_NO`, `EMAIL`, `INVOICENUMBER`,
`INITIATOR_NAME`, `DISPLAY_ITEM`, `REPORTS` (`1`=open,`2`=close,`3`=detail,`4`=tip),
`DOWNLOAD_TAG` (`10`=app,`11`=param), `TRAN_NO`/`CARD_NO` (reference an existing txn),
`VAS_LABEL1/2`+`VAS_DATA1/2`, `lineItems`, `DISCOUNT_LIST`, `addressDetails`.

## Response tags (spec p.22-25)

`STATE` (`0`=success, `-1`=failed), `AMOUNT`, `PARTIAL`, `ISSUER`, `MASKED_PAN`,
`RRN`, `CODE` (auth code), `AUTH_RSP_TEXT`, `DATE`, `TRAN_NO`, `BATCH_NO`,
`TVR`/`TSI`/`AID` (EMV), `SERIAL_NO`, `TRAN_TYPE`, `TRAN_METHOD`, `AMOUNT_DUE`
(partial), `SURCHARGE_AMOUNT`, `ENTRY_MODE`, `EXPIRY_DATE`, `CARDHOLDER_NAME`,
`TIP_AMOUNT`, `CASHBACK_AMOUNT`, `CASH_DISCOUNT`, `TOTAL_AMOUNT`, `TXN_ID`,
`*_BAL_AMOUNT` (EBT/Gift), `DOWNLOAD_STATUS`, `TOTAL_TRAN_COUNT`. Failures add
`ERROR_CODE` + `ERROR_MSG`. Every request is first ACKed with `{"STATE":"0","MSG":"ACK"}`.

`ValorClient.normalize_response(resp)` flattens all of the above into a stable
dict (amounts converted from cents to dollars, switch code described).

## Switch response codes (spec p.81-84)

All 100+ codes are in `valor_constants.SWITCH_RESPONSE_CODES`; use
`describe_response_code(code)` / `is_approved_code(code)`. Approvals: `00, 08,
10, 11, 85`. Common declines: `05` Do not honor, `51` Insufficient funds,
`54` Expired card, `14` Invalid account, `91` Issuer unavailable.

## Channel ID (spec p.85-87)

Portal → User Management → enable **Virtual Terminal** → My Setting → **Valor
Connect** tab → **Activate** → copy the generated **Channel ID**. Goes in
Settings → Valor Paytech → Channel ID. Per-device App Keys live under the
**API Keys** tab; the device must also have Valor Connect enabled to appear in
the device-status list.
