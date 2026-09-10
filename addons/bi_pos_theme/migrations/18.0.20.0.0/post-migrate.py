# -*- coding: utf-8 -*-
"""Move every register onto the stable-id button catalog.

Before this version a pos.button.mapping row was keyed on the caption its button
shipped with, which meant a rename broke the link and two rows differing only by
a trailing space silently fought over one button. Rows carry a `button_id` now.

This runs `_qp_sync_button_catalog(reset_placement=True)`, which:
  * writes button_id onto existing rows via the legacy caption table, so the
    labels, colours and artwork someone configured are all kept;
  * drops rows that resolved to an id another row already claimed (the
    duplicates -- they were inert, nothing could ever match them);
  * creates rows for catalog buttons the register has none for;
  * and applies the new default layout: six actions on the main pad, everything
    else in the More sheet.

That last step is the point of the release, and it does replace a hand-made
arrangement. Labels and colours are never touched -- only which pad a button
sits on and in what order -- and any of it can be put back from
POS Settings -> UI Button Settings.
"""
import logging

from odoo import SUPERUSER_ID, api

# NOTE the folder is 18.0.20.0.0, not 18.0.2.0.0: see the version comment in
# __manifest__.py. A migration folder that sorts below the recorded installed
# version is skipped without a word.

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    configs = env['pos.config'].with_context(active_test=False).search([])
    _logger.info("bi_pos_theme: syncing the button catalog on %s register(s)", len(configs))
    for config in configs:
        before = len(config.button_mapping_ids)
        config._qp_sync_button_catalog(reset_placement=True)
        after = config.button_mapping_ids
        primary = after.filtered(lambda r: not r.hide_button)
        _logger.info(
            "bi_pos_theme: %s - %s row(s) -> %s row(s), %s on the main pad",
            config.display_name, before, len(after), len(primary),
        )
