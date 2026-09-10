# QwikPOS — Odoo 18 Point of Sale

Odoo 18 POS deployment with custom addons for retail / liquor-store operations:
fast POS session loading, payment-terminal and cash-drawer integrations, custom
product / receipt / purchase-receiving screens, and reporting dashboards.

## Layout

| Path | Contents |
|---|---|
| `addons/` | Custom and third-party Odoo modules, mounted at `/mnt/extra-addons` |
| `config/` | Odoo server configuration |
| `docker-compose.yml` | Odoo 18 + PostgreSQL 16 stack |
| `*.md` / `*.pdf` | Functional requirements, user guide and technical notes |

## Quick start

```bash
cp config/odoo.conf.example config/odoo.conf
# edit config/odoo.conf and set a strong admin_passwd
docker compose up -d
```

Odoo listens on port **2222**; PostgreSQL is exposed on **5442**.

## Not in this repository

Some files are deliberately excluded via `.gitignore`:

- **`db/`** — the live PostgreSQL data volume.
- **`config/odoo.conf`** — contains the real master password. Use
  `config/odoo.conf.example` as the template.
- **Windows agent binaries** (`*.exe`, `*.rar`, the `EXE for printout/` folder) —
  these exceed GitHub's 100 MB per-file limit. The cash-drawer and payment-terminal
  agents are built from their Python sources with PyInstaller.
- **Internal infrastructure runbooks** — server topology and incident notes are
  kept out of the public repository.

Deployment examples in the documentation use placeholders such as
`<SAAS_MASTER_HOST>` and `<PATH_TO_MASTER_KEY>` in place of real hosts and SSH keys.
