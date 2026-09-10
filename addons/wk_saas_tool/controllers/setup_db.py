# -*- coding: utf-8 -*-
#################################################################################
# Author      : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2015-Present Webkul Software Pvt. Ltd.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <https://store.webkul.com/license.html/>
#################################################################################

from odoo.http import Request
from odoo.http import root, get_default_session, db_filter, db_list
import logging
import base64

_logger = logging.getLogger(__name__)


def _get_session_and_dbname(self):
    sid = (self.httprequest.args.get('session_id') or self.httprequest.headers.get("X-Openerp-Session-Id"))
    if sid:
        is_explicit = True
    else:
        sid = self.httprequest.cookies.get('session_id')
        is_explicit = False

    # Restored from core (odoo/http.py): an absent *or malformed* sid must
    # start a fresh session. Handing an invalid key straight to the session
    # store is what core's `is_valid_key` guard exists to prevent.
    if not sid or not root.session_store.is_valid_key(sid):
        session = root.session_store.new()
    else:
        session = root.session_store.get(sid)
        session.sid = sid  # in case the session was not persisted
    session.is_explicit = is_explicit

    for key, val in get_default_session().items():
        session.setdefault(key, val)
    if not session.context.get('lang'):
        session.context['lang'] = self.default_lang()

    dbname = None
    host = self.httprequest.environ['HTTP_HOST']
    if session.db and db_filter([session.db], host=host):
        dbname = session.db
    else:
        all_dbs = db_list(force=True, host=host)
        if len(all_dbs) == 1:
            dbname = all_dbs[0]  # monodb

    if session.db != dbname:
        if session.db:
            _logger.warning("Logged into database %r, but dbfilter rejects it; logging session out.", session.db)
            session.logout(keep_db=False)
        session.db = dbname
    
    session.is_dirty = False

    # Fall back to the database named on the request itself.
    #
    # `args` alone is not enough: Odoo's own login form posts `db` in the body
    # and its action carries no query string, so on a multi-database host the
    # credentials arrived with no database resolved and `ensure_db` bounced
    # them to /web/database/selector - no database on this server could be
    # logged into from a fresh browser session.
    #
    # Two details matter here:
    #  * `is_dirty` is reset *above*, not after. The db resolved below comes
    #    from the request, so the session has to be written out for it to
    #    survive to the next one - clearing the flag afterwards is what stopped
    #    the session cookie from ever being issued.
    #  * the form is only read for real form posts, so a JSON-RPC request body
    #    is never consumed by the form parser.
    if not session.db:
        dbname = self.httprequest.args.get('db')
        if not dbname and self.httprequest.mimetype in (
            'application/x-www-form-urlencoded',
            'multipart/form-data',
        ):
            dbname = self.httprequest.form.get('db')
        # Same check core's ensure_db applies, to avoid db forging.
        if dbname and db_filter([dbname], host=host):
            session.db = dbname
        else:
            dbname = None

    return session, dbname

Request._get_session_and_dbname = _get_session_and_dbname
