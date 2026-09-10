# QwikPOS / qwiktech.io — Odoo 18 "Server Auto Closes" — Root Cause & Permanent Fix

**Date:** 2026-07-28
**Server:** `<SAAS_MASTER_HOST>` (hostname `qwik-pos-saas`)
**Affected service:** `odoo.service` (Odoo 18) serving <https://qwiktech.io>
**Status:** Resolved and verified in production

---

## 1. Summary

The site would run normally for days, then silently go down and **stay** down until someone
manually restarted it. It was not a crash, not a memory problem, and not a broken dependency.

Two independent defects combined:

1. **Odoo's own self-restart lost the Python virtualenv**, so the restart failed with
   `ModuleNotFoundError: No module named 'werkzeug'`.
2. **The systemd unit had no `Restart=` directive**, so once that happened nothing brought it back.

When this investigation started the site had already been returning **HTTP 502 for 10 days**
(down since **Jul 18 19:43 UTC**).

---

## 2. Impact timeline

The same failure signature repeats throughout the service journal:

| Started | Died |
|---|---|
| Jun 15 16:55 | Jun 20 18:45 |
| Jun 22 02:01 | Jun 22 19:46 |
| Jun 24 09:15 | Jun 24 20:44 |
| Jul 07 06:35 | Jul 14 22:04 |
| Jul 16 06:50 | **Jul 18 19:43** (stayed down 10 days) |

Uptime between failures was random (hours to days), which is why it looked unpredictable.

---

## 3. Root cause

### 3.1 The trigger

Odoo runs here in **threaded mode** (`workers` unset). A watchdog restarts the whole server when a
request thread exceeds `limit_time_real` (default 120s):

```
odoo.service.server: Thread ... virtual real time limit (168/120s) reached.
odoo.service.server: Initiating server reload
```

Those stuck threads came from **malformed HTTP requests sent directly to port 8069**, which was open
to the internet (`ufw` allowed 8069 from Anywhere). Internet scanners sending junk hit a bug where an
unparsed request reaches Odoo's patched `send_header`:

```
File "/opt/odoo/odoo/odoo/service/server.py", line 148, in send_header
  if self.headers.get('Upgrade') == 'websocket' and ...
AttributeError: 'super' object has no attribute 'headers'
```

### 3.2 The actual defect

"Initiating server reload" calls `_reexec()` in `/opt/odoo/odoo/odoo/service/server.py:1276`:

```python
def _reexec(updated_modules=None):
    """reexecute openerp-server process with (nearly) the same arguments"""
    ...
    exe = os.path.basename(sys.executable)      # -> "python"   (bare name!)
    args = stripped_sys_argv()
    if not args or args[0] != exe:
        args.insert(0, exe)
    os.execve(sys.executable, args, os.environ)
```

`argv[0]` is the **bare basename `"python"`**, not a full path. On re-exec, CPython locates its
`pyvenv.cfg` (and therefore its `site-packages`) by resolving `argv[0]` **through `PATH`**.

The systemd unit defined no `PATH`, so the process inherited the default
`/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. Ubuntu 24.04 has **no
`/usr/bin/python`** (only `python3`), so the lookup failed, Python fell back to the system prefix,
the virtualenv was lost, and `site-packages` disappeared:

```
File "/opt/odoo/odoo/odoo/_monkeypatches/werkzeug_urls.py", line 14, in <module>
  from werkzeug import urls
ModuleNotFoundError: No module named 'werkzeug'
```

> **Important:** the virtualenv was never broken. `import werkzeug` always worked when the venv
> interpreter was invoked directly (`werkzeug 3.0.1`). **Only the re-exec lost it.**
> Reinstalling Python packages would never have fixed this.

### 3.3 Why it stayed down

The original unit:

```ini
[Service]
Type=simple
User=odoo
ExecStart=/opt/odoo/odoo/odoo-venv/bin/python /opt/odoo/odoo/odoo-bin -c /etc/odoo.conf
```

No `Restart=`. Exit code 1 was therefore final — the service remained `failed` indefinitely.

### 3.4 Proof

The mechanism was reproduced directly rather than inferred:

```bash
# A) Reproduces the production crash exactly (default PATH)
sudo -u odoo env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  /opt/odoo/odoo/odoo-venv/bin/python -c \
  'import os,sys; os.execve(sys.executable, ["python","-c","import werkzeug"], os.environ)'
#  -> ModuleNotFoundError: No module named 'werkzeug'

# B) Identical call with the venv bin first on PATH
sudo -u odoo env -i PATH=/opt/odoo/odoo/odoo-venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  /opt/odoo/odoo/odoo-venv/bin/python -c \
  'import os,sys; os.execve(sys.executable, ["python","-c","import sys,werkzeug; print(sys.prefix)"], os.environ)'
#  -> /opt/odoo/odoo/odoo-venv
```

---

## 4. Changes applied

### 4.1 `/etc/systemd/system/odoo.service` (rewritten)

```ini
[Unit]
Description=Odoo18
Documentation=http://www.odoo.com
After=network-online.target postgresql.service
Wants=network-online.target postgresql.service
StartLimitIntervalSec=0

[Service]
Type=simple
User=odoo

# CRITICAL: keeps the virtualenv alive across Odoo's own self-restart.
# _reexec() calls os.execve(sys.executable, ["python", ...]) with a bare argv[0],
# so the new interpreter finds pyvenv.cfg only by resolving "python" via PATH.
Environment="PATH=/opt/odoo/odoo/odoo-venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
Environment="VIRTUAL_ENV=/opt/odoo/odoo/odoo-venv"

ExecStart=/opt/odoo/odoo/odoo-venv/bin/python /opt/odoo/odoo/odoo-bin -c /etc/odoo.conf

# Second line of defence: whatever kills it, bring it back.
Restart=always
RestartSec=5
KillMode=mixed
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

### 4.2 `/etc/odoo.conf` (appended)

```ini
; --- stability hardening (added 2026-07-28) ---
http_interface = 127.0.0.1
limit_time_real = 300
limit_time_cpu = 180
limit_request = 8192
max_cron_threads = 1
```

### 4.3 Everything else

| Change | Reason |
|---|---|
| nginx `proxy_pass` → `http://127.0.0.1:8069` | Odoo now binds IPv4 loopback only; avoids a `::1` resolution 502 |
| Removed `ufw allow 8069` (v4 + v6) | Kills the source of malformed requests; nginx is the only front door |
| Added 2 GB `/swapfile` + `vm.swappiness=10`, persisted in `/etc/fstab` | Box has 3.8 GB RAM and had **zero** swap |
| Added `/etc/logrotate.d/odoo` (daily, 14, `maxsize 100M`, `copytruncate`) | `odoo.log` had reached **136 MB** unrotated; disk was 71% full |

`copytruncate` is required because Odoo holds the log open and only reopens on SIGHUP — which on this
server means a full re-exec.

---

## 5. Verification performed

| Test | Result |
|---|---|
| `kill -HUP <mainpid>` (the exact path that used to be fatal) | Log shows `Initiating server reload` → `Odoo version 18.0` → `HTTP service (werkzeug) running on localhost:8069` → `GET /web/login 200`. No traceback. |
| `kill -9 <mainpid>` (safety net) | systemd restarted it within seconds; new PID; HTTP 200; `NRestarts=1` |
| `https://qwiktech.io/web/login` | **HTTP 200** |
| Listening socket | `127.0.0.1:8069` only |
| Direct `http://<SAAS_MASTER_HOST>:8069/` | Blocked (000) |
| `systemctl is-enabled odoo` | `enabled` — survives reboot |
| Tracebacks in new log | 0 |

> On a **successful** `execve` the PID is unchanged — the process image is replaced in place. A new
> PID after SIGHUP would indicate systemd had to restart it, i.e. the re-exec still failed.

---

## 6. Rollback

Originals are preserved:

```
/root/odoo-fix-backup-20260728/odoo.service
/root/odoo-fix-backup-20260728/odoo.conf
/root/odoo-fix-backup-20260728/qwiktech.io.nginx.bak
```

```bash
sudo cp /root/odoo-fix-backup-20260728/odoo.service /etc/systemd/system/odoo.service
sudo cp /root/odoo-fix-backup-20260728/odoo.conf    /etc/odoo.conf
sudo systemctl daemon-reload && sudo systemctl restart odoo
```

If an external integration needs direct access to port 8069, reopen it with:

```bash
sudo ufw allow 8069
# and remove/comment `http_interface = 127.0.0.1` in /etc/odoo.conf, then restart odoo
```

---

## 7. Open item / recommended next step

Odoo still runs **threaded** (`workers` unset), so one stuck request reloads the *entire* server
rather than a single worker. Moving to prefork would contain that:

```ini
workers = 2
max_cron_threads = 1
```

**This must not be done alone.** Prefork moves websockets/longpolling to port 8072, so nginx needs a
matching block first or live chat, POS notifications and bus updates will break:

```nginx
location /websocket {
    proxy_pass http://127.0.0.1:8072;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
location /longpolling {
    proxy_pass http://127.0.0.1:8072;
}
```

Sizing caution: this host is **2 vCPU / 3.8 GB RAM** and also runs PostgreSQL 16 plus three
`odoo1[678]_template_cont` Docker containers. Each Odoo worker is roughly 300–500 MB, so `workers = 2`
is the practical ceiling. The 2 GB swap added above gives headroom.

---

## 8. Quick reference

```bash
ssh -i <PATH_TO_MASTER_KEY> ubuntu@<SAAS_MASTER_HOST>

systemctl status odoo.service
sudo journalctl -u odoo.service -n 100 --no-pager
sudo tail -f /var/log/odoo/odoo.log

sudo systemctl restart odoo          # clean restart
curl -o /dev/null -w '%{http_code}\n' https://qwiktech.io/web/login
```

**Architecture note:** the live site is the **host systemd `odoo.service`** on `127.0.0.1:8069`
behind nginx (`/etc/nginx/sites-enabled/qwiktech.io`). The `odoo16/17/18_template_cont` Docker
containers on ports 8816/8817/8818 are **Webkul SaaS templates, not the live site** — do not
troubleshoot those when qwiktech.io is down.
