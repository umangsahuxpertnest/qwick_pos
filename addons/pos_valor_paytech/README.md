# POS Valor Paytech Integration (Odoo 18)

Custom Odoo 18 module that integrates Valor Paytech card payment terminals
with the Point of Sale, using the Valor Connect Wrapper API.

---

## What this module does

1. Cashier rings up an order in Odoo POS and taps **Card**.
2. Odoo sends the sale amount to the linked Valor terminal.
3. The terminal shows the amount and prompts the customer.
4. Customer taps / inserts / swipes their card.
5. Terminal processes the payment and returns the result.
6. Odoo POS marks the payment **Done** (or shows the decline reason).
7. Full transaction details are logged in **Valor > Transactions** for audit and refunds.

## What's included

| Component | File | Purpose |
|---|---|---|
| Manifest | `__manifest__.py` | Module declaration |
| Valor HTTP client | `services/valor_client.py` | Wraps Publish / Status / Cancel / Device Status / Refund |
| Terminal model | `models/valor_terminal.py` | One record per physical device |
| Transaction model | `models/valor_transaction.py` | Audit log of every Valor txn |
| Payment method extension | `models/pos_payment_method.py` | Adds `valor` integration type |
| POS payment extension | `models/pos_payment.py` | Links pos.payment → valor.transaction |
| Settings | `models/res_config_settings.py` | APP ID / Key / Channel ID / env |
| HTTP controller | `controllers/valor_controller.py` | POS JS → Odoo → Valor proxy |
| JS PaymentInterface | `static/src/js/valor_payment.js` | Drives the terminal from POS UI |
| Backend views | `views/*.xml` | List/form/settings UI |
| Cron job | `data/valor_data.xml` | Optional device-status pinger |
| ACL | `security/ir.model.access.csv` | Access rights |

## Installation

1. Copy `pos_valor_paytech/` into your Odoo `addons/` folder.
2. Install the Python dependency on the Odoo server:
   ```bash
   pip install requests
   ```
3. Restart Odoo with `--update=all` or update the apps list.
4. Search for **POS Valor Paytech Integration** in **Apps** and install.

## Configuration

### Step 1 — Set global credentials

**Point of Sale → Configuration → Settings → Valor Paytech**

Fill in:

- **Environment**: Sandbox (for testing) or Production
- **APP ID** (32 chars, from Valor portal)
- **APP Key** (32 chars, from Valor portal)
- **Channel ID** (32 chars)
- **ISV Certificate ID** (production only)

Save.

### Step 2 — Add a terminal

**Point of Sale → Valor Paytech → Terminals → New**

- **Terminal Name**: e.g. "Counter 1"
- **EPI**: the 10-digit number on the device (starts with 2)
- **Device Model**: VP500 / VL110 / etc.

Click **Check Status** to verify connectivity.

### Step 3 — Create a payment method

**Point of Sale → Configuration → Payment Methods → New**

- **Name**: e.g. "Card (Valor)"
- **Journal**: a Bank journal
- **Use a Payment Terminal**: choose **Valor Paytech**
- **Valor Terminal**: pick the terminal you created in Step 2
- **Partial Approval Handling**:
  - **Auto-reverse** (recommended for retail) — declines partial approvals
  - **Split tender** — accepts partial, keeps order open for second tender
- **Poll Interval (ms)**: 2000 (default)
- **Transaction Timeout (s)**: 90 (default)

### Step 4 — Add to your POS config

In your `pos.config`, add the new payment method to the **Payment Methods** list.

## Testing

Use Valor's test cards (sandbox only):

| Card | PAN | Exp | CVV |
|---|---|---|---|
| Visa | 4111111111111111 | 1227 | 999 |
| Mastercard | 5499740000000057 | 1227 | 998 |
| Amex | 371449635392376 | 1227 | 9997 |

**Test cases to run before go-live:**

- Approved sale (happy path)
- Declined sale (use a card that triggers decline)
- Partial approval (use a low-balance test card)
- Cancel mid-transaction
- Terminal offline
- Network timeout

## Specification

The full official spec is bundled in [`doc/`](doc/):

- `VALOR_POS_Integration_Specification_v1.0.8.pdf` — source of truth.
- [`doc/SPEC_REFERENCE.md`](doc/SPEC_REFERENCE.md) — quick-reference index of
  every TRAN_MODE/TRAN_CODE, request/response tag and switch code, mapped to the
  client method that sends it.

`services/valor_constants.py` encodes those tables; `services/valor_client.py`
exposes the full transaction vocabulary (sale/refund/preauth/void/ticket/tip,
debit, EBT food+cash, cash, gift lifecycle, settlement, reports, reprint,
download) plus `normalize_response()`.

## Endpoints (confirmed)

- **publish / status / cancel** — POST to `securelink[-staging].valorpaytech.com:4430`.
- **device status** — GET to `online.valorpaytech.com/api/vc/devices/status`
  (prod) with `appid`/`appkey` headers. Demo host is `demo.valorpaytech.com`.

`environment = production` routes to the live hosts; `sandbox` to the staging/
demo hosts. App ID is account-wide; **App Key is per-device** (per EPI).

## ⚠️ Before production

- After sending a sale, **wait 90–180 s** for the terminal response (spec p.13).
- The device must have **Valor Connect enabled** in the portal (not just an API
  key) to appear in device-status and accept transactions.
- The publish path (`/?publish` vs `/?status`) and the per-transaction request
  tags should be validated with a small live test, then **certified** with Valor.

## Architecture

```
┌──────────────────┐         ┌──────────────────┐         ┌──────────────┐
│  Odoo POS (JS)   │ ──RPC──>│  Odoo Backend    │ ──HTTPS─>│  Valor Cloud │
│  PaymentInterface│         │  Controller +    │         │              │
│  - publish       │ <──────┤  ValorClient     │ <───────│              │
│  - status (poll) │         │                  │         │              │
│  - cancel        │         │                  │         └──────┬───────┘
└──────────────────┘         └──────────────────┘                │
                                     │                          push
                                     │ writes audit log         ▼
                                     ▼                  ┌──────────────┐
                             ┌──────────────────┐       │  Physical    │
                             │ valor.transaction │       │  Terminal    │
                             │ (audit log)       │       │  (VP500 etc) │
                             └──────────────────┘       └──────────────┘
```

## Choosing PAX vs Valor (coexistence)

This module and `pos_pax` are fully independent. Each adds its own option to
the native **Use a Payment Terminal** dropdown on a Payment Method and registers
its own POS driver:

- Pick **PAX Terminal** → the existing PAX logic runs, unchanged.
- Pick **Valor Paytech** → this module's logic runs.

Create one Payment Method per tender. For Valor, set **Valor Transaction Mode**
(Credit / Debit / EBT Food / EBT Cash / Gift / Cash) on each method — that drives
the `TRAN_MODE` sent to the terminal. A negative amount (refund order) is sent as
a REFUND automatically.

## What's wired to the POS cashier flow

- **Sale** for any tran mode (credit/debit/EBT/gift/cash) via per-method config.
- **Refund** — ring a refund order; the negative amount is sent as a card refund.
- **Void / reversal** — removing a `done` Valor line voids it on the terminal
  (`/pos_valor/void`); also available as a **Void** button on the transaction.
- **Tip on terminal** — enable *Prompt Tip on Terminal* on the method; the
  approved `TIP_AMOUNT` is read back (folded into the order via `set_tip()` when
  the restaurant tip flow is present).
- **Partial approval** — auto-reverse or split-tender per method config.

## Terminal housekeeping (backend)

Batch-level operations run against the whole terminal (typically a manager at
end of day), so they're buttons on **Valor Paytech → Terminals**:
**Settle Batch**, **Open Report**, **Close Report**, **Reprint Last**,
**Download Params**. The full vocabulary (EBT balance/withdrawal, gift
lifecycle, etc.) is available in `services/valor_client.py` for further wiring.

## Limitations / TODO

- Not yet certified against a live terminal — the publish path, request tags and
  tip-to-order math should be validated with a small live test, then certified
  with Valor before production.
- Receipt printing of approval code / RRN / last 4 needs a receipt template override.
- Tip write-back sets the payment line to the terminal-charged total; full
  order-line tip integration depends on `pos_restaurant` being installed.
- Bank reconciliation via `/?txnfetch` is a future enhancement.

## License

LGPL-3
