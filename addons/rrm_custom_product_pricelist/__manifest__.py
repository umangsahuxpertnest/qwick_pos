# -*- coding: utf-8 -*-

{
    "name":  "Custom Product Pricelist",
    "summary":  """A dedicated window in the product form allows selecting and modifying pricelists, while displaying the corresponding prices for the product.""",
    "category":  "Sales",
    "version":  "18.0.1.0.0",
    "sequence":  1,
    "author":  "RRM Consultoria",
    "license": "Other proprietary",
    "website":  "https://www.rrmconsultoria.es/",
    "description":  """Custom Product Pricelist Module""",
    "depends":  ['sale_management'],
    "data":  [
        'security/ir.model.access.csv',
        'views/product.xml',
    ],
    "images":  ['static/description/main_screenshot.gif'],
    "application":  True,
    "installable":  True,
    "auto_install":  False,
    "support": 'soporteodoo@rrmconsultoria.es',
    "price": 49,
    "currency":  "EUR",
}
