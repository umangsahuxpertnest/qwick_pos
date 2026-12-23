# -*- coding: utf-8 -*-
{
    'name': 'GSTR-1 Return (Excel)',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Localizations/Reporting',
    'summary': 'Monthly GSTR-1 workbook in the GST offline-tool layout, from till sales and invoices',
    'description': """
GSTR-1 Return (Excel)
=====================

Reports > GSTR-1 Return: pick a month and download the GSTR-1 workbook in the
GST offline-tool layout (the same sheets and columns as a TallyPrime GSTR-1
export), ready for the GST offline tool or for the accountant.

Sheets: b2b,sez,de / b2ba / b2cl / b2cla / b2cs / b2csa / cdnr / cdnra /
cdnur / cdnura / exp / expa / at / ata / atadj / atadja / exemp /
hsn(b2b) / hsn(b2c) / docs, plus a "check" sheet for review.

Where the figures come from:

* **Till sales** (POS orders that were not invoiced): B2C. Grouped by place of
  supply and rate in b2cs; nil, exempt and non-GST lines go to exemp.
* **Invoices, credit notes and debit notes** (posted, by invoice date):
  customers with a GSTIN go to b2b / cdnr; other-state customers above
  Rs 1,00,000 go to b2cl / cdnur; foreign customers go to exp; the rest to
  b2cs.
* **HSN** from the product's HS Code field, unit code (UQC) from the unit of
  measure. Supplies to customers with a GSTIN go to hsn(b2b), the rest to
  hsn(b2c).
* **Documents issued** (Table 13): one row per till session (the receipt
  number printed on the bill) and one per invoice / credit note series.
  Skipped numbers are reported as cancelled.

Lines without any tax are reported as Nil rated, and listed on the check
sheet. Tax type is read from the tax tags (CGST / SGST / IGST / CESS, NIL-RATED,
EXEMPT, NON GST SUPPLIES, ZERO-RATED), with the tax name as a fallback.

Read-only: nothing is stored or changed.
    """,
    'author': 'Yogashna',
    'license': 'LGPL-3',
    'depends': ['account', 'point_of_sale', 'stock_delivery', 'pos_reports_dashboard'],
    'data': [
        'security/ir.model.access.csv',
        'views/gstr1_wizard_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
