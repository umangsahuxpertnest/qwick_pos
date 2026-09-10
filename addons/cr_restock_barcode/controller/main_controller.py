# -*- coding: utf-8 -*-
# Part of Creyox Technologies
from odoo import http
from odoo.http import request, Response
import json


class MainController(http.Controller):

    @http.route("/restock/process_barcode",  type="json", csrf=False, auth="public", methods=['POST'])
    def search_barcode(self):
        """Find products by barcode"""
        raw_data = request.httprequest.get_data()
        try:
            data = json.loads(raw_data)

            barcode = data.get('barcode')


            products = request.env['product.template'].search([
                '|',
                ('product_barcode.barcode', '=', barcode),
                ('barcode', '=', barcode)
            ])


            if products:

                return {
                    'product_ids': products.ids
                }
            else:

                return {'error': 'No products found'}
        except Exception as e:
            return Response(
                json.dumps({'error': f'Failed to parse JSON: {str(e)}'}),
                content_type='application/json',
                status=400
            )

    @http.route("/restock/product_barcode", csrf=False, auth="public", methods=['POST'])
    def fetch_product(self):
        """Find products by barcode"""
        raw_data = request.httprequest.get_data()
        try:
            data = json.loads(raw_data)
            barcode = data.get('barcode')
            if barcode:

                products = request.env['product.product'].search([
                    '|',
                    ('product_barcode.barcode', '=', barcode),
                    ('barcode', '=', barcode)
                ])

                product_data = products.read(['name', 'id'])
                return Response(
                    json.dumps({'products': product_data}),
                    content_type='application/json',
                    status=200
                )
            else:
                return Response(
                    json.dumps({'error': 'No barcode provided'}),
                    content_type='application/json',
                    status=400
                )
        except Exception as e:
            return Response(
                json.dumps({'error': f'Failed to parse JSON: {str(e)}'}),
                content_type='application/json',
                status=400
            )

    @http.route('/restock/process_product', csrf=False, auth="public")
    def process_product(self):
        raw_data = request.httprequest.get_data()
        data = json.loads(raw_data)

        products = data.get('selectedProductData', [])

        if not products :
            return json.dumps({'status': 'error', 'message': 'Products missing.'})

        created_records = []

        for product in products:
            product_id = product.get('id')
            product_name = product.get('name')
            product_quantity = product.get('quantity')

            if not product_id or not product_name:

                continue
            product_record = request.env['product.product'].sudo().search([
                ('id', '=', product_id)
            ])
            restock_entry = request.env['cr.product.restock'].sudo().create({
                'cr_product_id': product_record.id,
                'cr_name': product_name,
                'cr_quantity': product_quantity,
                'cr_state': 'draft'
            })
            created_records.append(restock_entry.id)

        return  json.dumps({'status': 'success', 'message': 'Restock records created.', 'record_ids': created_records})
