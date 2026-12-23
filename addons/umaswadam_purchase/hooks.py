# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Turn Round Off on for purchase orders and vendor bills.

    * The rounding posts to the chart's "Round off Expense" / "Round off Income"
      accounts. A company without them is left without rounding (a bill could
      not post its rounding line) and a warning is logged.
    * Purchase orders that already exist (not cancelled) get the rounding and
      their totals are recomputed. Vendor bills that already exist are NOT
      changed here: see addons/_ops/umaswadam_purchase_cleanup.py.
    """
    rounding = env.ref('umaswadam_purchase.cash_rounding_round_off')
    Account = env['account.account']
    for company in env['res.company'].search([]):
        domain = Account._check_company_domain(company)
        loss = Account.with_company(company).search(domain + [('name', '=ilike', 'round off expense')], limit=1)
        profit = Account.with_company(company).search(domain + [('name', '=ilike', 'round off income')], limit=1)
        if not (loss and profit):
            _logger.warning('umaswadam_purchase: %s has no "Round off Expense"/"Round off Income" account; '
                            'Round Off left off for it.', company.name)
            continue
        rounding.with_company(company).write({'loss_account_id': loss.id, 'profit_account_id': profit.id})
        company.purchase_cash_rounding_id = rounding

        orders = env['purchase.order'].search([('company_id', '=', company.id), ('state', '!=', 'cancel')])
        before = {o.id: o.amount_total for o in orders}
        orders.write({'cash_rounding_id': rounding.id})
        orders._amount_all()
        orders.flush_recordset()
        for o in orders:
            if before[o.id] != o.amount_total:
                _logger.info('umaswadam_purchase: %s total %.2f -> %.2f', o.name, before[o.id], o.amount_total)
        _logger.info('umaswadam_purchase: Round Off on for %s (loss %s, profit %s), %d orders',
                     company.name, loss.code, profit.code, len(orders))
