from odoo import models, fields, api
from psycopg2.extras import Json
from psycopg2.extensions import AsIs

class PosDailyReport(models.TransientModel):
    _name = "pos.daily.sales.report"
    _description = "POS Daily Sales Report"

    date_1 = fields.Date(string="Date 1", required=True)
    date_2 = fields.Date(string="Date 2", required=True)
    
    # Main categories
    product_category_ids = fields.Many2many(
        "pos.category",
        'pos_report_category_rel',
        'report_id',
        'category_id',
        string="Product Categories"
    )
    
    # Subcategories
    subcategory_ids = fields.Many2many(
        "pos.category",
        'pos_report_subcategory_rel',
        'report_id',
        'category_id',
        string="Subcategories"
    )
    
    # Sub-subcategories
    subsubcategory_ids = fields.Many2many(
        "pos.category",
        'pos_report_subsubcategory_rel',
        'report_id',
        'category_id',
        string="Sub-Subcategories"
    )
    
    # Vendors
    vendor_ids = fields.Many2many(
        "res.partner",
        'pos_report_vendor_rel',
        'report_id',
        'partner_id',
        string="Vendors"
    )
    @api.model
    def compute_daily_sales(self, filters):
        categories = filters.get("product_category_ids", [])
        group_by = filters.get("group_by", "none")
        category_ids = categories
        subcategory_ids = filters.get("selectedSubCategories", [])
        vendor_ids = filters.get("vendor_ids", [])
        date_1 = filters.get("date_1")
        date_2 = filters.get("date_2")

        print(category_ids,group_by,vendor_ids,date_1,date_2)

        # Define the GROUP BY clause based on the selection
        if group_by == "category":
            group = "COALESCE(L1.name, L2.name, L3.name)->>'en_US'"
        elif group_by == "subcategory":
            group = "(case when L1.id is not null then COALESCE(L2.name, L3.name) else COALESCE(L3.name) end)->>'en_US'"
            
        elif group_by == "cashier":
            group = "po.cashier"  # Added field for cashier
        elif group_by == "customer":
            group = "COALESCE(rp.name, 'UNKNOWN')"  # Customer grouping
        elif group_by == "terminal":
            group = "pc.name"  # POS terminal grouping
        else:
            group = "pt.name->>'en_US'"  # Product grouping

        query = """
        SELECT 
            %s as grouping_field,            
            SUM(pol.price_subtotal_incl) AS amount_total,
            SUM(pol.price_subtotal_incl - pol.price_subtotal) AS amount_tax,
            SUM(pol.price_subtotal) AS amount_before_tax,
            SUM(CASE WHEN pol.price_subtotal_incl < 0 THEN pol.price_subtotal_incl ELSE 0 END) AS amount_refund,
            SUM(CASE WHEN pm.name->>'en_US' = 'Cash' THEN pol.price_subtotal_incl ELSE 0 END) AS Cash,
            SUM(CASE WHEN pm.name->>'en_US' = 'Credit' THEN pol.price_subtotal_incl ELSE 0 END) AS Credit,
            SUM(CASE WHEN (pm.name->>'en_US' = 'Card' or pm.name->>'en_US' = 'PAX Terminal') THEN pol.price_subtotal_incl ELSE 0 END) AS Card,
            MIN(pp2.product_tmpl_id) AS product_id
        FROM
            pos_order po
        LEFT JOIN
            res_partner rp ON rp.id = po.partner_id
        LEFT JOIN
            pos_config pc ON pc.id = po.config_id
        LEFT JOIN
            pos_payment pp ON pp.pos_order_id = po.id
        LEFT JOIN
            pos_payment_method pm ON pm.id = pp.payment_method_id
        LEFT JOIN
            pos_order_line pol ON pol.order_id = po.id
        LEFT JOIN
            product_product pp2 ON pp2.id = pol.product_id
        LEFT JOIN
            product_template pt ON pp2.product_tmpl_id = pt.id
        LEFT JOIN
            pos_category_product_template_rel rel ON pt.id = rel.product_template_id
        LEFT JOIN pos_category L3 ON rel.pos_category_id = L3.id
        LEFT JOIN pos_category L2 ON L3.parent_id = L2.id
        LEFT JOIN pos_category L1 ON L2.parent_id = L1.id
        WHERE
            po.date_order::date BETWEEN %s AND %s
            AND    
            EXISTS (
                    SELECT 1
                    FROM product_supplierinfo psi
                    JOIN res_partner rp ON psi.partner_id = rp.id
                    WHERE 
                        (%s::int[] IS NULL OR array_length(%s::int[], 1) IS NULL OR psi.partner_id = ANY(%s::int[]))
                )
    """
        if category_ids != []:
            query += " AND COALESCE(L1.id, L2.id, L3.id) = ANY(" + str(category_ids).replace("[", "'{").replace("]", "}'") + "::int[]) "
        if subcategory_ids != []:
            query += " AND  (case when L1.id is not null then COALESCE(L2.id, L3.id) else COALESCE(L3.id) end) = ANY( " + str(subcategory_ids).replace("[", "'{").replace("]", "}'") + "::int[]) " 
        
        query += """   
            GROUP BY
                %s
            """

        params = [
            AsIs(group),  # For SELECT
            date_1,       # For date range start
            date_2,       # For date range end
            (
                None if not vendor_ids else vendor_ids
            ),
            vendor_ids, #if vendor_ids else None,  # For vendor NULL check
            vendor_ids, #if vendor_ids else [],    # For vendor filter
            AsIs(group)  # For GROUP BY
        ]

        self.env.cr.execute(query, params)
        result = self.env.cr.fetchall()
        print("Daily Sales",result)
        return result