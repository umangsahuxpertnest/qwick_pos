{
    'name': 'POS Refund State Fix',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Fix "Converting circular structure to JSON" when caching orders in IndexedDB',
    'description': """
POS Refund State Fix
====================
Core POS stores a `PosOrderLineRefund` instance in `order.uiState.lineToRefund`
as soon as a cashier types a refund quantity in the Orders screen. That instance
keeps a direct reference to the whole models registry (`this.models`), so the
`JSON.stringify(uiState)` done by `PosData.syncDataWithIndexedDB` hits a circular
structure and throws:

    TypeError: Converting circular structure to JSON
        property 'pos.session' -> 'orderedRecords' -> index 0 -> 'models'

The throw aborts the whole IndexedDB sync, so no order, orderline or payment is
cached locally any more for the rest of the session.

This module serializes the refund details as plain data and rebuilds real
`PosOrderLineRefund` instances when the state is read back from IndexedDB.
""",
    'author': 'Custom',
    'depends': ['point_of_sale'],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_refund_state_fix/static/src/pos_order_refund_state.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
