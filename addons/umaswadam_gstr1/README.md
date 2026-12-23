# umaswadam_gstr1: GSTR-1 Return (Excel)

Reports › **GSTR-1 Return**: pick month and year and click **Download Excel**. You get the GSTR-1 workbook in the
GST offline-tool layout. Sheet names, row-1 titles and row-4 headers match the TallyPrime GSTR-1 export the client
used ("GST Report Nov-26.xlsx"), with data from row 5.

Visible to POS administrators and accounting managers (menu groups plus a check in the wizard).
It is read-only: no stored fields, no data changes.

## Sheets

| Sheet | Filled from |
|---|---|
| b2b,sez,de | Posted customer invoices to a customer with a valid GSTIN. One row per invoice and rate. SEZ (tax name "(SZ/EX…)") → "SEZ supplies with/without payment" |
| b2cl | Invoices to unregistered customers in another state, invoice value above ₹1,00,000 |
| b2cs | Till sales (not invoiced) plus other B2C invoices, by place of supply and rate, net of refunds. Type OE |
| cdnr / cdnur | Credit notes (`out_refund`) and debit notes (`debit_origin_id`). cdnur only for B2CL and exports; other B2C notes net into b2cs |
| exp | Customers outside India. WPAY if IGST was charged, else WOPAY. Port code and shipping bill are left for the offline tool |
| exemp | Nil (tag NIL-RATED, or **no tax at all**, the client's decision of 2026-12-11), exempt (EXEMPT), non-GST (NON GST SUPPLIES). Domestic ZERO-RATED ("0% IGST") is inter-state nil |
| hsn(b2b) / hsn(b2c) | One row per HSN + UQC + rate. HSN = `product.template.hs_code` (stock_delivery). Missing or invalid codes give a row "HSN MISSING: <product>" with an empty HSN, so totals still tie and the offline tool rejects it until the code is fixed |
| docs | One row per till session (receipt number = `pos_reference` without the leading word, as qwik_pos_receipt prints it; it restarts every session), and one per invoice / credit-note series (`journal` + `sequence_prefix`). Skipped numbers count as cancelled |
| b2ba, b2cla, b2csa, cdnra, cdnura, expa, at, ata, atadj, atadja | Headers only (entered by the accountant when needed) |
| check | Not read by the offline tool. Totals; tax compared with the books (sale journals + the POS journal, which is type *general* here); open till sessions; missing HS codes; untaxed products; GSTIN customers sold at the till without invoice; place-of-supply/tax mismatches; skipped numbers; bad document numbers; confirmed sales orders not invoiced; negative b2cs rows; unrecognised taxes; exports |

## Rules worth knowing

* **Tax type comes from each computed tax line's own tags** (IGST / CGST / SGST / CESS), name as fallback. Export
  "(SZ/EX)" taxes post +IGST (tagged) and an untagged −IGST offset. Classifying by tax instead of by line nets
  them to zero and turns WPAY into WOPAY.
* Per-line tax is split with `compute_all` and **scaled to the stored line totals** (POS `price_subtotal_incl`,
  invoice `price_total`), so the return equals what was billed.
* Place of supply: till sale → company state, unless IGST was charged (then the customer's state). Invoice → the
  shipping address state, else the customer state, else the GSTIN prefix. SEZ is always inter-state.
* Invoiced till orders are reported once, from their invoice.
* The period is the user's local month (pytz; `Asia/Calcutta` is fine in Python, unlike in the live Postgres).
* `_check_access` is an ORM method name in Odoo 18. The wizard's own check is `_gstr1_check_access`.
* The company must have a valid 15-character GSTIN (`res.company.vat`), or the wizard stops with a message.

## Verified 2026-12-11

On a scratch copy of the 2026-12-11 live dump, with the live IGST fix applied:

* 34 checks passed in total. December 2026 real data was compared with an independent SQL recompute: b2cs 5% ₹44,979.04, nil ₹17,420.00,
  CGST = SGST ₹1,125.48, return = books ₹1,105.21 + open session ₹20.27, 287 bills in docs.
* Synthetic January 2027 cases: intra and inter B2B, B2CL, other-state B2CS, exempt, export WPAY, SEZ LUT, credit
  notes (cdnr, cdnur B2CL), cancelled invoice in docs, HSN B2B/B2C split, books match.
* Browser: Reports top-bar entry → wizard → download, no console or server errors. The downloaded file is identical to the
  shell result.
* Headers and titles are identical to the Tally export for every sheet.
