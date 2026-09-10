# -*- coding: utf-8 -*-
# Part of Creyox Technologies
from odoo import http
from odoo.http import request, Response
import json
from datetime import datetime


class MainController(http.Controller):

    @http.route("/product/search_barcode", csrf=False, auth="public", methods=['POST'])
    def fetch_product(self):
        """Find products by barcode"""
        raw_data = request.httprequest.get_data()
        try:
            data = json.loads(raw_data)
            barcode = data.get('barcode')
            if barcode:

                entries = []
                seen = set()

                # Multi-barcode records carry the packaging (pack size) info.
                barcode_recs = request.env['product.barcode'].sudo().search([
                    ('barcode', '=', barcode)
                ])
                for rec in barcode_recs:
                    product = rec.product_id
                    if not product:
                        continue
                    packaging = rec.packaging_id
                    key = (product.id, packaging.id or 0)
                    if key in seen:
                        continue
                    seen.add(key)
                    entries.append({
                        'id': product.id,
                        'name': product.name,
                        'packaging_id': packaging.id or False,
                        'packaging_name': packaging.name or False,
                        'packaging_qty': packaging.qty or 0.0,
                    })

                # Fall back to / include plain product barcode matches.
                products = request.env['product.product'].sudo().search([
                    ('barcode', '=', barcode)
                ])
                for product in products:
                    key = (product.id, 0)
                    if key in seen:
                        continue
                    seen.add(key)
                    entries.append({
                        'id': product.id,
                        'name': product.name,
                        'packaging_id': False,
                        'packaging_name': False,
                        'packaging_qty': 0.0,
                    })

                return Response(
                    json.dumps({'products': entries}),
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

    # @http.route('/product/process_product', csrf=False, auth="public")
    # def process_product(self):
    #     raw_data = request.httprequest.get_data()
    #     data = json.loads(raw_data)
    #     products = data.get('selectedProductData',)
    #     record_id = data.get('record_id')
    #
    #     if not products or not record_id:
    #         return json.dumps({'status': 'error', 'message': 'Products or record_id is missing.'})
    #
    #     session = request.env['setu.inventory.count.session'].sudo().search([
    #         ('id', '=', record_id)
    #     ])
    #     if not session:
    #         return json.dumps({'status': 'error', 'message': 'Session not found.'})
    #
    #     for product in products:
    #         product_id = product.get('id')
    #         product_name = product.get('name')
    #         product_quantity = product.get('quantity')
    #
    #         if not product_id or not product_name:
    #             continue
    #         product_record = request.env['product.product'].sudo().search([
    #             ('id', '=', product_id)
    #         ])
    #         quants = request.env['stock.quant'].sudo().search(
    #             [('location_id', '=', session.location_id.id),
    #              ('product_id', '=', int(product_id))])
    #         print("\n\n\n\n quants",quants,session.location_id,type(product_id))
    #         qty_available = sum([x.quantity for x in quants])
    #         existing_line = False
    #         for line in session.session_line_ids:
    #             if line.product_id.id == product_id:
    #                 existing_line = line
    #                 break
    #         if existing_line:
    #             existing_line.write({
    #                 'inventory_count_id': session.inventory_count_id.id,
    #                 'theoretical_qty': qty_available,
    #                 'scanned_qty': existing_line.scanned_qty + product_quantity
    #             })
    #         else:
    #             session_line = {
    #                 'product_id': product_id,
    #                 'location_id': session.location_id.id,
    #                 'session_id': session.id,
    #                 'date_of_scanning': datetime.now(),
    #                 'inventory_count_id': session.inventory_count_id.id,
    #                 'theoretical_qty': qty_available,
    #                 'scanned_qty': product_quantity
    #             }
    #             session.write({'session_line_ids': [(0, 0, session_line)]})
    #         # if product_record.tracking == 'lot':
    #         #     quants_lot = request.env['stock.lot'].sudo().search(
    #         #         [('location_id', '=', session.location_id.id),
    #         #          ('product_id', '=', product_id)])
    #         #     for quant in quants_lot:
    #         #         existing_line = False
    #         #         for line in session.session_line_ids:
    #         #             if line.product_id.id == product_id and line.lot_id.id == quant.id:
    #         #                 existing_line = line
    #         #                 break
    #         #         quantity = request.env['stock.quant'].sudo().search(
    #         #             [('location_id', '=', session.location_id.id),
    #         #              ('lot_id', '=', quant.id),
    #         #              ('product_id', '=',  product_id)]
    #         #         )
    #         #         if existing_line:
    #         #             existing_line.write({
    #         #                 'inventory_count_id': session.inventory_count_id.id,
    #         #                 'theoretical_qty': sum([x.quantity for x in quantity]),
    #         #                 'scanned_qty': existing_line.scanned_qty + product_quantity,
    #         #                 'lot_id': quant.id,
    #         #             })
    #         #         else:
    #         #             session_line = {
    #         #                 'product_id': product_id,
    #         #                 'location_id': session.location_id.id,
    #         #                 'session_id': session.id,
    #         #                 'date_of_scanning': datetime.now(),
    #         #                 'inventory_count_id': session.inventory_count_id.id,
    #         #                 'theoretical_qty': sum([x.quantity for x in quantity]),
    #         #                 'scanned_qty': product_quantity,
    #         #                 'lot_id': quant.id,
    #         #             }
    #         #             session.write({'session_line_ids': [(0, 0, session_line)]})
    #         #
    #         # elif product_record.tracking == 'serial':
    #         #
    #         #     quants_serial = request.env['stock.quant'].sudo().search(
    #         #         [('location_id', '=', session.location_id.id),
    #         #          ('product_id', '=', product_id),
    #         #          ])
    #         #     quants_lot = request.env['stock.lot'].sudo().search(
    #         #         [('location_id', '=', session.location_id.id),
    #         #          ('product_id', '=', product_id)])
    #         #     for quant in quants_serial:
    #         #         existing_line = False
    #         #         for line in session.session_line_ids:
    #         #             if line.product_id.id == product_id and quants_lot in [serial.id for serial in line.serial_number_ids]:
    #         #                 existing_line = line
    #         #                 break
    #         #
    #         #         if existing_line:
    #         #             existing_line.write({
    #         #                 'theoretical_qty': quant.quantity,
    #         #                 'scanned_qty': existing_line.scanned_qty + product_quantity,
    #         #                 'serial_number_ids': [(4, quants_lot)],
    #         #             })
    #         #         else:
    #         #             session_line = {
    #         #                 'product_id': product_id,
    #         #                 'location_id': session.location_id.id,
    #         #                 'session_id': session.id,
    #         #                 'date_of_scanning': datetime.now(),
    #         #                 'inventory_count_id': session.inventory_count_id.id,
    #         #                 'theoretical_qty': quant.quantity,
    #         #                 'scanned_qty': product_quantity,
    #         #                 'serial_number_ids': [(4, quant.lot_id.id)],
    #         #             }
    #         #             session.write({'session_line_ids': [(0, 0, session_line)]})
    #         # else:
    #
    #
    #     return json.dumps({'status': 'success', 'message': f"Products attached to session {record_id}"})
    @http.route('/product/process_product', csrf=False, auth="public")
    def process_product(self):
        raw_data = request.httprequest.get_data()
        data = json.loads(raw_data)
        products = data.get('selectedProductData', [])
        record_id = data.get('record_id')

        if not products or not record_id:
            return json.dumps({'status': 'error', 'message': 'Products or record_id is missing.'})

        session = request.env['setu.inventory.count.session'].sudo().search([
            ('id', '=', record_id)
        ])
        if not session:
            return json.dumps({'status': 'error', 'message': 'Session not found.'})



        for product in products:
            product_id = product.get('id')
            product_name = product.get('name')
            product_quantity = product.get('quantity')

            if not product_id or not product_name:

                continue



            product_record = request.env['product.product'].sudo().search([
                ('id', '=', product_id)
            ])

            quants = request.env['stock.quant'].sudo().search(
                [('location_id', '=', session.location_id.id),
                 ('product_id', '=', int(product_id))]
            )
            qty_available = sum([x.quantity for x in quants])




            existing_line = session.session_line_ids.filtered(lambda line: line.product_id.id == product_record.id)

            if existing_line:


                existing_line.write({
                    'inventory_count_id': session.inventory_count_id.id,
                    'theoretical_qty': qty_available,
                    'scanned_qty': existing_line.scanned_qty + product_quantity
                })

            else:

                session_line = {
                    'product_id': product_id,
                    'location_id': session.location_id.id,
                    'session_id': session.id,
                    'date_of_scanning': datetime.now(),
                    'inventory_count_id': session.inventory_count_id.id,
                    'theoretical_qty': qty_available,
                    'scanned_qty': product_quantity
                }
                session.write({'session_line_ids': [(0, 0, session_line)]})



        return json.dumps({'status': 'success', 'message': f"Products attached to session {record_id}"})