# Making the POS screen open fast

Measured on `aveliquor` (7 110 products, 17 598 barcodes), 2026-08-24.

## Where the time went

Clicking **Continue Selling** calls `pos.session.load_data`, which rebuilds the
entire POS payload from scratch on every open:

| Step | Before |
|---|---|
| `pos.session.load_data` (server) | **10.9 s** |
| ├─ `product.product` (7 110 rows) | 9.1 s |
| ├─ `product.barcode` (17 598 rows) | 0.7 s |
| └─ everything else (57 models) | 0.5 s |
| JSON sent to the browser | **10.9 MB, uncompressed** |

The database is not the problem. The same 7 110 rows come back in **0.065 s** in
plain SQL; going through the ORM costs 7.5 s for the identical data — ~50× the
SQL time, spent building record objects that are thrown away as soon as they are
serialised. And the answer is byte for byte the same on every open.

## What was changed

### 1. `addons/pos_fast_open` (new module)

Caches the session-independent part of the payload as a gzipped attachment and
replays it until the underlying data actually changes.

| After | |
|---|---|
| `load_data` (server), cache warm | **0.78 s** — was 10.9 s |
| Payload | 9.1 MB — was 10.9 MB |
| Cache size on disk | ~670 KB per POS config |

The cached payload is **byte-identical** to the uncached one — verified by
building both in the same transaction and comparing the serialised JSON. Nothing
about POS behaviour changes; it just stops recomputing a constant.

**Invalidation** is a fingerprint of everything the payload is built from: row
counts and latest `write_date` of `product.product`, `product.template`,
`product.packaging`, `product.tag` and `account.tax`, plus the config's product
domain, company, currency, field list and the `limited_product_count` setting.
Change a price and the very next open shows it (verified) — that one open pays
for the rebuild, and every open after it is fast again.

Note for anyone extending this: the fingerprint deliberately does **not** include
`pos.config.write_date`. Opening the POS writes `pos.config` itself, so keying on
it makes every open invalidate the next one — the cache then never hits.

**A cron** (`POS Fast Open: rebuild session cache`, every 10 min) rebuilds stale
caches in the background, so a cashier does not pay for the rebuild that an
afternoon price change triggered. It costs nothing when the cache is fresh
(0.06 s to check all configs).

Switches, all `ir.config_parameter`:

| Key | Default | Effect |
|---|---|---|
| `pos_fast_open.enabled` | `True` | `False` → straight back to stock behaviour, no uninstall needed |
| `pos_fast_open.prewarm` | `True` | `False` → cron stops rebuilding |
| `pos_fast_open.trim_fields` | `True` | `False` → ship the unused barcode columns again |
| `pos_fast_open.drop_product_fields` | `True` | `False` → ship the unread product columns again |
| `pos_fast_open.cache_version` | `1` | bump to force a rebuild of everything |

### 2. Barcode payload trimmed

`bi_multi_barcode_for_pos` ships all 17 598 barcode rows with seven columns; the
POS front end only ever reads `barcode`, `product_id` and `packaging_id`
(`company_id`, `model_ids`, `multi_barcode_for_product` and `product_tmpl_id` are
used by the back-office Product Master page, not by the POS). Dropping them takes
1.8 MB off the payload and a third of the browser-side model building for the
single largest table the POS loads.

### 3. Duplicate model loads removed

`product.packaging` is registered three times in `_load_pos_data_models` (core
plus `card_taxes` plus `cr_pos_packging_price`), so it was loaded and shipped
three times per open. The loop now de-duplicates.

### 4. Unread product columns dropped (added 2026-08-24)

Five of the 39 columns shipped on every one of the 7 224 products are read by
nothing on the client. Established by grepping each field name across every file
in the `point_of_sale._assets_pos` bundle — core `odoo/addons/*/static/src` plus
every `addons/*/static/src` here — and then checking the state of whatever module
did match:

| field | why it can go |
|---|---|
| `invoice_policy` | no match anywhere, core or custom |
| `cal_pack_price` | declared by `product_bundle_all`, read only by a back-office form |
| `service_tracking` | only `pos_event` / `event_sale` / `event_booth_sale`, all uninstalled |
| `product_tag_ids` | no match anywhere |
| `all_product_tag_ids` | only `website_sale`, which is not in the POS bundle |

Deliberately kept: `self_order_available` (`pos_self_order` **is** installed and
its `overrides/` files are in the POS bundle), `optional_product_ids`
(`pos_self_order_sale` is installed), and `display_name` — which duplicates
`name` byte for byte on this database, but is read directly by the POS, so
removing it would be a behaviour change rather than a trim.

Measured, `david_1`, real browser: payload 9 171 838 → **8 252 284 B (−10.0 %)**,
34 product fields instead of 39, boot at 4× CPU throttle 9 415 ms → **8 379 ms**,
no console errors, product search still works.

This is a **drop-list**, not the keep-list used for `product.barcode`. That is
deliberate: core adds tax-formula fields to the product list dynamically
(`product.py:80-84`), and a keep-list would silently discard them the day a
formula tax is created.

## Where the time actually goes now — measured on live, 2026-08-24

Both remaining items in the old version of this section were wrong. Corrected
after measuring the live tenant end to end.

### nginx gzip is ALREADY ON — no change needed

The earlier claim here ("`gzip_proxied` defaults to `off`, so nothing from a
proxied upstream is compressed") misread the directive. nginx decides a request
is "proxied" **by the presence of a `Via` request header**, not by the fact that
nginx itself proxy_passes the response — `ngx_http_gzip_ok()` returns early with
`goto ok` when `r->headers_in.via == NULL`, before `gzip_proxied` is consulted at
all. A browser does not send `Via`, so `gzip_proxied off` never applies to a
cashier's request.

And the tenant vhost already carries `gzip_types … application/json` + `gzip on`.
Verified against the live site:

```bash
curl -s -o /dev/null -D - -X POST https://aveliquor.qwiktech.io/web/webclient/version_info \
  -H 'Content-Type: application/json' -H 'Accept-Encoding: gzip' \
  --data '{"jsonrpc":"2.0","method":"call","params":{}}' | grep -i content-encoding
# -> Content-Encoding: gzip
```

Use a **POST returning `application/json`** to test this. The old `/web/login`
check proves only that `gzip on` is set, because `text/html` is compressed by
default regardless of `gzip_types`.

The one worthwhile tuning: `gzip_comp_level` is commented out in
`/etc/nginx/nginx.conf`, so nginx compresses at **level 1**, not the level 6 the
"13.6x / 0.7 MB" figure assumed. Real ratios on this payload are 10.6x at level
1 versus 12.8x at level 6. Adding `gzip_comp_level 5;` to the http block saves
roughly 140 KB per open for ~0.02 s of CPU. Optional, not a blocker.

The other half of the original claim **is** correct: Odoo 18 never compresses
JSON-RPC responses itself. Compression has to come from nginx — and it does.

### The remaining cost is the browser, not the server or the link

Measured on the live tenant (`aveliquor.qwiktech.io`, 7 224 products / 17 721
barcodes) and in a real headless Chrome against an identical local copy:

| | |
|---|---|
| `load_data`, cache cold (`pos_fast_open.enabled=False`) | **19.1 s** |
| `load_data`, cache warm | **1.08 s** (0.55 s on a second call) |
| payload | 9 223 885 B, **752 622 B gzipped** (12.3x) |
| wire transfer at the measured live throughput | ~0.4 s |
| browser, last byte -> register screen usable | **1.9 s** on a dev PC |
| same, CPU throttled 4x | **8.5 s** |
| same, CPU throttled 6x | **12.1 s** |

`JSON.parse` is **not** the cost — 18 ms on a dev PC, 140 ms throttled 6x. The
time goes into constructing ~25 000 records (7 224 products x 39 fields + 17 721
barcodes) and linking their relations.

So the ~15 s users reported is a **counter-PC CPU number**, and it dates from
before this module was deployed. On a fast machine the same POS opens in 2.5 s.
Before optimising anything else, measure the actual till with
`pos_speed_probe.js` in the repo root.

Odoo 18 has **no client-side catalogue cache** — `PosData.initData()`
(`data_service.js:250`) always calls `load_data`, and IndexedDB holds only
orders. A second open never skips the rebuild. There is no lever there.

### Loading fewer products — measured, and it is not the lever it looks like

`point_of_sale.limited_product_count` does work (core `pos_config.py:805`
`get_limited_products_loading`), but note two things.

**It must be changed in-process** — through Settings -> Technical -> System
Parameters or an RPC. Setting it from a separate `odoo shell` leaves the running
server's `ir.config_parameter` ormcache stale, the fingerprint never changes,
and the cache replays the old payload. That looks exactly like "the setting does
nothing".

Measured in a real browser at 4x CPU throttle, `david_1`:

| limit | products | barcodes | payload | browser after RPC | total |
|---|---|---|---|---|---|
| 20 000 | 7 178 | 17 669 | 9.17 MB | 7.83 s | 8.9 s |
| 2 000 | 2 002 | 17 669 | 3.91 MB | 4.35 s | 5.7 s |
| 1 000 | 1 002 | 17 669 | 2.90 MB | 4.10 s | 5.4 s |

Cutting products by 86% only halves the browser time, because
**`product.barcode` is unaffected by the limit** —
`bi_multi_barcode_for_pos/models/product.py:46` returns an empty domain, so all
17 721 barcode rows ship whatever the product limit is. Below ~2 000 products
the returns flatten out against that fixed cost.

**And it is not safe here yet.** See "Barcode scanning" below.

### Barcode scanning — bugs that exist TODAY, independent of any limit

Verified against the live database:

* **111 real product barcodes never reach the product handler.** Default
  Nomenclature puts the `.*` "Product Barcodes" catch-all at sequence **90**,
  behind nine `encoding='any'` rules that never reject anything: `041` cashier
  (80 barcodes), `043|044` coupon (17), `042` client (7), `10` lot (3), `22`
  discount (3), `414` location (1). Scanning those shows "Unknown Barcode" — and
  the three `22…` ones parse as a **discount**, silently under-charging the
  sale instead of adding the item. Only 187 of 7 224 products carry a native
  `product_product.barcode`, so the core server fallback cannot rescue them.
  This is nomenclature *configuration*, fixable without touching code.
* **6 barcodes are silent dead scans today.** 3 point at templates that are not
  `available_in_pos`, 3 have no template at all. Confirmed in the browser: those
  rows load with `product_id === undefined`. In
  `productscreen.js:68-86` the `else` that calls `super()` belongs to
  `if (barcode)`, not to `if (barcode.product_id)` — so a matched row with no
  loaded product falls through **both** branches and the scan does nothing at
  all: no line, no error, no server fallback. Lowering
  `limited_product_count` turns these 6 into thousands.
* **`applyPattern` is an armed landmine.** `productscreen.js:22` rewrites every
  scanned code whenever a `barcode.rule` named exactly `QWIK Barcodes` exists,
  with no check that the code looks like a QWIK code. No such rule exists on
  `aveliquor` today (verified). Creating one would break scanning store-wide.
* `pos_store.js` builds `barcode_by_name`, a 17 641-entry hash of every barcode,
  on every boot — and `productscreen.js:46` ignores it and does a linear
  `.filter()` over all 17 721 rows on **every scan**.

Fix the barcode module before any product limit, not after.

## Deploying to the live tenants

The module is only installed on the local `aveliquor` copy so far.

```bash
# 1. stage the module with the other addon updates
cp -r /home/umnag/docker/docker_pos_new_live/addons/pos_fast_open /home/umnag/new_update/

# 2. push it to the master (from SAAS_SERVER_SETUP.md §7)
scp -r -i <PATH_TO_MASTER_KEY> /home/umnag/new_update/* \
    ubuntu@<SAAS_MASTER_HOST>:/home/ubuntu/saas_addons_staging/ && \
ssh -i <PATH_TO_MASTER_KEY> ubuntu@<SAAS_MASTER_HOST> \
    '/home/ubuntu/move_odoo18_addons.sh'

# 3. restart the tenant container - a new module carrying Python is not picked
#    up by a running server (see the odoo-module-install-ops notes)
ssh -i <PATH_TO_CONTAINER_KEY> ubuntu@<CONTAINER_HOST> \
    'docker restart aveliquor.qwiktech.io'

# 4. Apps -> Update Apps List -> install "POS Fast Open"
#    then open the POS twice: the first open builds the cache, the second is the
#    one to time.
```

Roll back at any time by setting `pos_fast_open.enabled` to `False` in
Settings → Technical → System Parameters — no restart, no uninstall.
