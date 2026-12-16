# Daily Payment Report (`pos_daily_payment_report`)

**Where:** Reports › Daily Payment Report. Only POS administrators see this menu.

One row per day for the chosen From / To dates:

| Date | Cash | Card | Online | Total Collection | On credit* | Bills |
|------|------|------|--------|------------------|------------|-------|

\* Only shown when the period has sales put on a customer's account. That money has not been received yet, so it is not
part of Total Collection.

Filters: From, To, the shortcuts Today / Yesterday / This Month / Last Month / This Financial Year, Counter, and
"Include website shop". There is also an **Excel** download and a **Print** button.

## What each column counts

- Every POS payment line of a paid, posted or invoiced order goes on the store-local day it was taken.
- Lines carry their sign. Change given back and refunds paid out are negative, so each figure is the money that stayed.
- These are the lines Odoo posts to the cash and bank journals at session close. Cash therefore matches the cash journal
  and each counter's expected cash.
- **Online** also counts website shop payments made through a real payment provider (state *done*). Card-saving checks,
  wire transfer and cash-on-delivery providers, the demo provider, providers in test mode, and payments of POS orders are
  not counted. When a counter is picked, website payments are left out, because they belong to no counter.

## Bill-wise view (Daily Sale Report)

The **Day-wise | Bill-wise** switch under the filters shows one row per counter bill:

| Date | Bill No. | Customer Name | Total Bill Amount | CGST | SGST | Payment Mode | Items Purchased |
|------|----------|---------------|-------------------|------|------|--------------|-----------------|

IGST and Other tax columns are added only when the period has such amounts.

- **Which bills:** the same bills the day-wise "Bills" count adds up. Orders that are paid, posted or invoiced, placed on
  the store-local day of their first payment. A refund is its own bill with a negative total. Website shop orders are
  not listed.
- **Bill No.** runs on from 1 through the store's financial year (Accounting settings; 1 April to 31 March on
  umaswadam), in the order the bills were paid, across all counters of the store, and starts again at 1 when a new
  financial year begins. Bills are counted from the first day of the financial year and before the counter filter, so a
  bill has the same number whatever From / To dates or counter are picked (one counter's view can have gaps).
  The printed receipt number (e.g. `00025-004-0010`) is shown under it on screen and can be searched.
- **Customer Name:** the bill's customer, or "Walk-in Customer".
- **Total Bill Amount:** the bill total, tax included.
- **CGST / SGST / IGST:** each line's taxes are computed, sorted into GST parts by the tax's account tag (CGST, SGST,
  UTGST, IGST, CESS), falling back to the tax name, then scaled to the tax the line carries. So the parts of a bill add
  up to its tax. This is the same split as the GSTR-1 return (`umaswadam_gstr1`); the code is copied here, not imported.
  Cess or untagged tax goes to Other tax.
- **Payment Mode:** the bill's payment lines netted per report column (change given back included), then the non-zero
  columns joined in the order Cash, Card, Online, On credit, e.g. "Cash + Card". Same column rule as the day-wise view.
- **Items Purchased:** product names as on the receipt (they already carry the pack size), repeated lines merged,
  ` × qty` added when the quantity is not 1.

On screen at most 2,000 rows are drawn; the footer totals and the Excel file always cover every bill.

**Excel** (the Excel button while Bill-wise is open, `POST /pos_daily_payment_report/bills_xlsx`): row 1 holds the column
names with a filter on each, the header row is frozen, dates are real dates (`dd-mm-yyyy`), and the totals row under the
data uses `SUBTOTAL(109, …)` so it follows the filter. A second sheet, Notes, holds store, period, counter and how the
numbers are made.

## Which method goes in which column

Each POS payment method has a **Daily Payment Report column** field (Point of Sale › Configuration › Payment Methods).
When it is left empty, the column is chosen automatically:

1. Odoo's own "Online Payment" methods (the Online Payment box, from `pos_online_payment`): **Online**
1. Customer account (split transactions, or no journal): **On credit**
1. Cash journal or cash-counted: **Cash**
1. QR-code integration, or a name containing UPI, Online, QR, Paytm, PhonePe, GPay, Google Pay, BHIM, NEFT, IMPS, RTGS,
   Net banking, Bank transfer, Razorpay or Wallet: **Online**
1. Any other bank method: **Card**

The "By payment method" table on the page shows where each method went and marks the automatic ones.

## Design

- The report is read-only. It stores nothing and runs no cron. Figures come from `pos_payment` and
  `payment_transaction`.
- The figures model is the AbstractModel `pos.daily.payment.report`. The page calls `get_filters`, `get_report` and
  `get_bills`. The Excel files come from `get_xlsx` / `get_bills_xlsx` through the `/pos_daily_payment_report/xlsx` and
  `/pos_daily_payment_report/bills_xlsx` routes (POST, user auth).
- Access is POS administrator only. This is checked in every RPC, because the queries are raw SQL.
- The report is scoped to the stores ticked in the company switcher. Stores with different currencies are refused,
  never added together.
- Timezone names are resolved through `_pg_timezone`, so `Asia/Calcutta` users work on PostgreSQL servers whose tzdata
  dropped the alias.
- A period can be at most 366 days long.
