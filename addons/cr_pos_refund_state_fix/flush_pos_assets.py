# Run inside the web container via `odoo shell` (see README notes below).
# Unlinks the cached POS asset bundles through the ORM (raw SQL DELETE does NOT
# work -- it bypasses the ormcache invalidation, so a byte-identical stale
# bundle gets regenerated under the same URL hash), then rebuilds them.
attachments = env["ir.attachment"].sudo().search([("name", "like", "point_of_sale.assets%")])
names = attachments.mapped("name")
attachments.unlink()
env.registry.clear_cache("assets")
env.registry.clear_cache()
env.cr.commit()

env["ir.qweb"]._pregenerate_assets_bundles()
env.cr.commit()

rebuilt = env["ir.attachment"].sudo().search([("name", "like", "point_of_sale.assets%")])
with open("/tmp/flush_out.txt", "w") as fh:
    fh.write("unlinked: %s\n" % names)
    fh.write("rebuilt:\n")
    for att in rebuilt:
        fh.write("  %s -> %s\n" % (att.name, att.store_fname))
