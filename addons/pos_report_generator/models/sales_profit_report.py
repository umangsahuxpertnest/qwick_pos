from odoo import models, fields, api
from psycopg2.extras import Json
from psycopg2.extensions import AsIs


class PosSalesReport(models.TransientModel):
    _name = "pos.sales.report"
    _description = "POS Sales Report"

    date_1 = fields.Date(string="Date 1", required=True)
    date_2 = fields.Date(string="Date 2", required=True)
    product_category_ids = fields.Many2many("pos.category", string="Product Categories")
    subcategory_ids = fields.Many2many(
        "pos.category", string="Subcategories", relation="report_subcategory_rel"
    )
    subsubcategory_ids = fields.Many2many(
        "pos.category", string="Sub-Subcategories", relation="report_subsubcategory_rel"
    )
    vendor_ids = fields.Many2many("res.partner", string="Vendors")

    @api.model
    def compute_sales(self, filters):
        categories = filters.get("product_category_ids", [])
        group_by = filters.get("group_by", "none")
        category_ids = categories
        subcategory_ids = filters.get("selectedSubCategories", [])

        if group_by == "category":
            group = "COALESCE(L1.name, L2.name, L3.name)->>'en_US'"
        elif group_by == "subcategory":
            group = "(case when L1.id is not null then COALESCE(L2.name, L3.name) else COALESCE(L3.name) end)->>'en_US'"
        else:
            group = "pt.name->>'en_US'"

        query = """
        SELECT
                %s AS grp_by,
                SUM(CASE WHEN po.date_order::DATE = %s THEN pol.price_subtotal_incl ELSE 0 END) AS sale_1,
                SUM(CASE WHEN po.date_order::DATE = %s THEN pol.price_subtotal_incl ELSE 0 END) AS sale_2,
                SUM(CASE WHEN po.date_order::DATE = %s THEN coalesce(cast(pp.standard_price->>'1'as double precision),0) * pol.qty ELSE 0 END) AS cost_1,
                SUM(CASE WHEN po.date_order::DATE = %s THEN coalesce(cast(pp.standard_price->>'1'as double precision),0) * pol.qty ELSE 0 END) AS cost_2,
                SUM(CASE WHEN po.date_order::DATE = %s THEN pol.price_subtotal_incl - (coalesce(cast(pp.standard_price->>'1'as double precision),0) * pol.qty) ELSE 0 END) AS mu_1,
                SUM(CASE WHEN po.date_order::DATE = %s THEN pol.price_subtotal_incl - (coalesce(cast(pp.standard_price->>'1'as double precision),0) * pol.qty) ELSE 0 END) AS mu_2
            FROM
                pos_order po
            JOIN
                pos_order_line pol ON po.id = pol.order_id
            JOIN
                product_product pp ON pol.product_id = pp.id
            JOIN
                product_template pt ON pp.product_tmpl_id = pt.id
            JOIN
                pos_category_product_template_rel rel ON pt.id = rel.product_template_id
            JOIN pos_category L3 ON rel.pos_category_id = L3.id
		    LEFT JOIN pos_category L2 ON L3.parent_id = L2.id
		    LEFT JOIN pos_category L1 ON L2.parent_id = L1.id
            WHERE 
                EXISTS (
                    SELECT 1
                    FROM product_supplierinfo psi
                    JOIN res_partner rp ON psi.partner_id = rp.id
                    WHERE 
                        (%s::int[] IS NULL OR array_length(%s::int[], 1) IS NULL OR psi.partner_id = ANY(%s::int[]))
                )
                AND po.date_order::DATE IN (%s, %s)
             """
        if category_ids != []:
            query += " AND COALESCE(L1.id, L2.id, L3.id) = ANY(" + str(category_ids).replace("[", "'{").replace("]", "}'") + "::int[]) "
        if subcategory_ids != []:
            query += " AND  (case when L1.id is not null then COALESCE(L2.id, L3.id) else COALESCE(L3.id) end) = ANY( " + str(subcategory_ids).replace("[", "'{").replace("]", "}'") + "::int[]) "    
        query += """
        GROUP BY
            %s
            """

        vendor_ids = filters.get("vendor_ids", [])
        date_1 = filters.get("date_1")
        date_2 = filters.get("date_2")

        self.env.cr.execute(
            query,
            [
                AsIs(group),
                date_1,
                date_2,  # For sales
                date_1,
                date_2,  # For costs
                date_1,
                date_2,  # For margin
                (
                    None if not vendor_ids else vendor_ids
                ),  # For WHERE clause vendor NULL check
                vendor_ids,  # For WHERE clause vendor filter
                vendor_ids,  # For WHERE clause vendor array
                date_1,
                date_2,  # For date filter
                AsIs(group),   # For GROUP BY clause
            ],
        )

        result = self.env.cr.fetchall()
        print(result)
        return result

 
    @api.model
    def inventory_result(self, domain):
        categories = domain.get("product_category_ids", [])
        category_ids = categories
        vendor_ids = domain.get("vendor_ids", [])
        subcategory_ids = domain.get("selectedSubCategories", [])

        query = """
            SELECT
                COALESCE(L1.name, L2.name, L3.name)->>'en_US' AS category,
		        (case when L1.id is not null then COALESCE(L2.name, L3.name) else COALESCE(L3.name) end)->>'en_US' AS sub_category,
                pt.name->>'en_US' AS product_name,
                round(pt.list_price,2) AS unit_pr,
                coalesce((
                    SELECT sum(quant.quantity - quant.reserved_quantity)
                    FROM stock_quant quant
                    WHERE quant.product_id = pp.id
                    AND location_id IN (
                    SELECT id 
                    FROM stock_location 
                    WHERE usage = 'internal'
                    )
                ),0) AS on_hand,
                coalesce((
                    SELECT ppack.list_price
                    FROM product_packaging ppack
                    JOIN stock_package_type spt ON ppack.package_type_id = spt.id
                    WHERE ppack.product_id = pp.id
                    AND spt.name = 'Pack'
                ),0) AS pack_pr,
                coalesce((
                    SELECT ppack.list_price
                    FROM product_packaging ppack
                    JOIN stock_package_type spt ON ppack.package_type_id = spt.id
                    WHERE ppack.product_id = pp.id
                    AND spt.name = 'Case'
                ),0) AS case_pr,
                (
                    SELECT rp.name
                    FROM product_supplierinfo psi
                    JOIN res_partner rp ON psi.partner_id = rp.id
                    WHERE psi.product_tmpl_id = pt.id
                    LIMIT 1
                ) AS vendor_name,
                coalesce(cast(pp.standard_price->>'1'as double precision), 0) as cost,
                coalesce(cast(pp.standard_price->>'1'as double precision) * (
                    SELECT sum(quant.inventory_diff_quantity)
                    FROM stock_quant quant
                    WHERE quant.product_id = pp.id
                ),0) as total_cost
            FROM
                product_product pp
            JOIN
                product_template pt ON pp.product_tmpl_id = pt.id
            JOIN
                pos_category_product_template_rel rel ON pt.id = rel.product_template_id
            JOIN pos_category L3 ON rel.pos_category_id = L3.id
		    LEFT JOIN pos_category L2 ON L3.parent_id = L2.id
		    LEFT JOIN pos_category L1 ON L2.parent_id = L1.id
            WHERE 
                EXISTS (
                    SELECT 1
                    FROM product_supplierinfo psi
                    JOIN res_partner rp ON psi.partner_id = rp.id
                    WHERE psi.product_tmpl_id = pt.id
                    AND (%s::int[] IS NULL OR array_length(%s::int[], 1) IS NULL OR psi.partner_id = ANY(%s::int[]))
                )
            """
        if category_ids != []:
            query += " AND COALESCE(L1.id, L2.id, L3.id) = ANY(" + str(category_ids).replace("[", "'{").replace("]", "}'") + "::int[]) "
        if subcategory_ids != []:
            query += " AND  (case when L1.id is not null then COALESCE(L2.id, L3.id) else COALESCE(L3.id) end) = ANY( " + str(subcategory_ids).replace("[", "'{").replace("]", "}'") + "::int[]) " 

        self.env.cr.execute(
            query,
            [
                None if not vendor_ids else vendor_ids,  # For WHERE clause vendor NULL check
                vendor_ids,  # For WHERE clause vendor filter
                vendor_ids,  # For WHERE clause vendor array
            ],
        )

        result = self.env.cr.fetchall()
     
        total_cost=0
        for r in result:
            total_cost = float(r[9]) + total_cost
                            
        print("Inventory Result", result)
        return {"result":result,"total_cost":round(total_cost,2)}
