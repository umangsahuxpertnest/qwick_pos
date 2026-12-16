# -*- coding: utf-8 -*-
import json

import werkzeug.exceptions

from odoo import http
from odoo.http import content_disposition, request
from odoo.tools.misc import html_escape

XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


class DailyPaymentReportController(http.Controller):

    @http.route('/pos_daily_payment_report/xlsx', type='http', auth='user', methods=['POST'])
    def download_xlsx(self, date_from=None, date_to=None, company_ids='', config_ids='',
                      include_website='1', **kwargs):
        """The day-wise Excel file."""
        include = include_website not in ('0', 'false', 'False', '')
        return self._xlsx_download(
            company_ids, config_ids,
            lambda report, configs: report.get_xlsx(date_from, date_to, configs, include))

    @http.route('/pos_daily_payment_report/bills_xlsx', type='http', auth='user', methods=['POST'])
    def download_bills_xlsx(self, date_from=None, date_to=None, company_ids='', config_ids='', **kwargs):
        """The bill-wise Excel file (Daily Sale Report)."""
        return self._xlsx_download(
            company_ids, config_ids,
            lambda report, configs: report.get_bills_xlsx(date_from, date_to, configs))

    def _xlsx_download(self, company_ids, config_ids, build):
        """``build(report, config_ids)`` returns (bytes, file name); it is sent as a download.

        The page sends the stores it shows. Only stores the user may open are
        kept (``allowed_company_ids`` outside the user's companies raises);
        anything else falls back to the user's current store.
        """
        try:
            allowed = request.env.user._get_company_ids()
            wanted = [int(cid) for cid in str(company_ids).split(',') if cid.strip().isdigit()]
            wanted = [cid for cid in wanted if cid in allowed] or [request.env.company.id]
            configs = [int(cid) for cid in str(config_ids).split(',') if cid.strip().isdigit()]
            report = request.env['pos.daily.payment.report'].with_context(allowed_company_ids=wanted)
            content, filename = build(report, configs)
        except Exception as error:
            # Same error shape as Odoo's report download: the client's
            # download helper turns it into a normal error dialog.
            payload = {
                'code': 200,
                'message': 'Odoo Server Error',
                'data': http.serialize_exception(error),
            }
            response = request.make_response(html_escape(json.dumps(payload)))
            raise werkzeug.exceptions.InternalServerError(response=response) from error
        return request.make_response(content, headers=[
            ('Content-Type', XLSX_MIME),
            ('Content-Disposition', content_disposition(filename)),
        ])
