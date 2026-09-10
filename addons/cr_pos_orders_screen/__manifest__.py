{
    'name': 'POS Orders Screen',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Default the POS Orders screen to paid orders and restyle it',
    'description': """
POS Orders Screen
=================
Two changes to the screen behind the navbar's "Orders" entry (core's
TicketScreen).

Paid orders by default
----------------------
The list opened with "All active orders" selected, which on a busy till is the
handful of parked carts that are already one tap away on the navbar order tabs.
The reason a cashier opens this screen is almost always a *finished* sale -
reprint a receipt, refund a line, check a total - so the list now opens on
**Paid**.

Only the default changes. Anything that asks for a specific filter still gets
it: the Refund control button and the Reprint Receipt button both pass their own
filter and are untouched.

A friendlier screen
-------------------
* The filter moved out of the dropdown hidden inside the search input and onto
  a row of one-tap chips - Paid, All active (with a live count of parked carts),
  Ongoing, Payment, Receipt.
* Order status is a colour-coded pill instead of bare text, and refund orders
  carry a "Refund" tag.
* Roomier rows sized for touch, a column header strip that stays put while the
  list scrolls, and a selected row marked by a wash and an accent rail rather
  than a slab of colour.
* On wide screens the order list gets the space back that the fixed-width
  detail pane no longer needs.
* The refund keypad is a compact 3x4 pad instead of core's 4x4. The keys it
  drops - ``% Disc``, ``Price``, ``+/-`` - are ones core already hands over
  disabled on this screen, and ``Qty`` is the only mode there is, so the column
  did nothing but take height from the order lines beside it. A ten-line order
  now shows most of itself instead of scrolling inside a quarter of the pane.
* Restyled search field, pagination, refund pad and empty states, and proper
  cards on phones.

Styling follows the same design language as the rest of the QwikPOS POS theme,
which is why this module depends on `bi_pos_theme`.
""",
    'author': 'Custom',
    'depends': ['point_of_sale', 'bi_pos_theme'],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_orders_screen/static/src/orders_screen.js',
            'cr_pos_orders_screen/static/src/orders_screen.xml',
            'cr_pos_orders_screen/static/src/orders_screen.scss',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
