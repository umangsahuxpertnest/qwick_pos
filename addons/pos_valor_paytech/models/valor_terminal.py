# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import ipaddress
import logging
import re

_logger = logging.getLogger(__name__)

_HOSTNAME_RE = re.compile(
    r'^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
    r'(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$')


def tcp_address_problem(value):
    """Why `value` can't be a TCP terminal's address, or '' if it can.

    The terminal shows a bare IPv4 address on its "Server is Waiting for
    Transaction" screen, so that is what we want. The mistakes worth catching
    are the ones people make copying it: a URL, the port glued on, a typo'd
    octet.
    """
    value = (value or '').strip()
    if not value:
        return _("the IP address is empty")
    if '/' in value:
        return _("enter only the address shown on the terminal (e.g. "
                 "192.168.1.50), not a URL")
    if ':' in value:
        return _("enter the port in Local Port, not after the address "
                 "(IPv6 addresses are not supported)")
    if re.fullmatch(r'[0-9.]+', value):
        try:
            ipaddress.IPv4Address(value)
        except ValueError:
            return _("%s is not a valid IPv4 address") % value
        return ''
    if _HOSTNAME_RE.match(value):
        return ''
    return _("%s is not a valid IP address or host name") % value


class ValorTerminal(models.Model):
    """One record per physical Valor terminal device."""
    _name = 'valor.terminal'
    _description = 'Valor Paytech Terminal'
    _rec_name = 'name'

    name = fields.Char(
        string='Terminal Name',
        required=True,
        help='Friendly label for this terminal (e.g. "Counter 1", "Drive-thru")',
    )
    active = fields.Boolean(default=True)

    # === Valor credentials (per-terminal so multi-store works) ============
    epi = fields.Char(
        string='EPI',
        required=True,
        size=10,
        help='Endpoint Identifier — 10-digit number starting with "2", '
             'assigned by Valor to each device.',
    )
    tid = fields.Char(string='Terminal ID (TID)')
    mid = fields.Char(string='Merchant ID (MID)')

    # === Per-machine API credentials =====================================
    # Each physical machine can carry its OWN Valor APP ID / APP Key (some
    # accounts get a separate key per device/counter). Leave any of these
    # blank to fall back to the global value set in Settings, so a
    # single-key account keeps working unchanged.
    app_id = fields.Char(
        string='APP ID',
        help="Valor APP ID for THIS machine. Leave blank to use the global "
             "value from Settings.")
    app_key = fields.Char(
        string='APP Key',
        help="Valor APP Key for THIS machine. Leave blank to use the global "
             "value from Settings.")
    channel_id = fields.Char(
        string='Channel ID',
        help="Leave blank to use the global value from Settings.")
    isv_cert_id = fields.Char(
        string='ISV Certificate ID',
        help="Leave blank to use the global value from Settings.")
    environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string='Environment',
        help="Leave blank to use the global value from Settings.")

    # === Connection mode ==================================================
    # 'cloud'     -> Valor Connect wrapper API (server-side, the default).
    # 'local_tcp' -> terminal reached directly on the store LAN over TCP:5000
    #                via the counter-PC bridge agent (see agent/valor_agent.py).
    # 'usb'       -> terminal connected by USB cable, reached as a serial COM
    #                port via the same bridge agent. No IP to configure.
    connection_mode = fields.Selection([
        ('cloud', 'Valor Connect (Cloud)'),
        ('local_tcp', 'TCP (Local Network)'),
        ('usb', 'USB (Direct Serial)'),
    ], string='Connection Mode', default='cloud', required=True,
        help="Cloud: Odoo talks to Valor's securelink API (needs APP ID/Key/"
             "EPI). TCP: the POS talks to the terminal on the store network "
             "(TCP:5000) via the bridge agent — the terminal's Connection "
             "Type in the Valor portal must be TCP. USB: the POS talks to the "
             "terminal over a USB serial port via the bridge agent — no IP "
             "needed. TCP/USB skip the cloud round-trip entirely.")
    local_ip = fields.Char(
        string='Local IP',
        help="Terminal IP shown on its screen with 'Server is Waiting for "
             "Transaction'. Required for TCP mode. Reserve it in the router "
             "(DHCP reservation) so it does not change.")
    local_port = fields.Integer(
        string='Local Port', default=5000,
        help="TCP port the terminal listens on in POS Integration mode "
             "(Valor spec: 5000).")
    serial_port = fields.Char(
        string='Serial Port',
        help="USB serial port of the terminal (e.g. COM3 or /dev/ttyUSB0). "
             "Leave blank to auto-detect on the counter PC.")
    baud_rate = fields.Integer(
        string='Baud Rate', default=9600,
        help="Serial baud rate for USB mode (Valor default: 9600).")
    agent_url = fields.Char(
        string='Bridge Agent URL', default='http://localhost:8090',
        help="URL of the local bridge agent running on the counter PC "
             "(agent/valor_agent.py). The POS browser POSTs to it. Used by "
             "both Local (TCP) and USB modes.")

    device_model = fields.Selection([
        ('vp100', 'VP100'),
        ('vp500', 'VP500'),
        ('vp550', 'VP550'),
        ('vp800', 'VP800'),
        ('vl100', 'VL100'),
        ('vl110', 'VL110'),
        ('vl300', 'VL300'),
        ('vl500', 'VL500'),
        ('rckt', 'RCKT'),
        ('other', 'Other'),
    ], string='Device Model', default='vp500')

    # === Status ===========================================================
    state = fields.Selection([
        ('unknown', 'Unknown'),
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('busy', 'Busy'),
    ], string='Status', default='unknown', readonly=True, copy=False)
    last_seen = fields.Datetime(string='Last Seen', readonly=True)
    last_error = fields.Char(string='Last Error', readonly=True)

    # === Linkage ==========================================================
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company, required=True,
    )
    pos_config_ids = fields.Many2many(
        'pos.config', string='Used in POS',
        help='POS configurations that may use this terminal.',
    )

    transaction_ids = fields.One2many(
        'valor.transaction', 'terminal_id',
        string='Transactions',
    )
    transaction_count = fields.Integer(
        compute='_compute_transaction_count', string='# Transactions',
    )

    _sql_constraints = [
        ('epi_company_unique', 'unique(epi, company_id)',
         'Each EPI must be unique per company.'),
    ]

    @api.depends('transaction_ids')
    def _compute_transaction_count(self):
        for rec in self:
            rec.transaction_count = len(rec.transaction_ids)

    @api.constrains('epi')
    def _check_epi(self):
        for rec in self:
            if rec.epi and (len(rec.epi) != 10 or not rec.epi.startswith('2')
                            or not rec.epi.isdigit()):
                raise ValidationError(_(
                    "EPI must be exactly 10 digits and start with '2'. "
                    "Got: %s") % rec.epi)

    @api.constrains('connection_mode', 'local_ip', 'local_port')
    def _check_local_config(self):
        for rec in self:
            # USB mode intentionally needs no IP and no port: the bridge agent
            # auto-detects the serial port, so there is nothing to validate.
            if rec.connection_mode != 'local_tcp':
                continue
            if not (rec.local_ip or '').strip():
                raise ValidationError(_(
                    "Terminal '%s' is in TCP mode — set its Local IP (shown "
                    "on the terminal screen).") % rec.name)
            problem = tcp_address_problem(rec.local_ip)
            if problem:
                raise ValidationError(_(
                    "Terminal '%(name)s': %(problem)s.",
                    name=rec.name, problem=problem))
            # 0 means "not set" and falls back to 5000 in _local_conn.
            if rec.local_port and not 0 < rec.local_port < 65536:
                raise ValidationError(_(
                    "Terminal '%(name)s': Local Port must be between 1 and "
                    "65535 (Valor terminals listen on 5000).",
                    name=rec.name))

    def is_local(self):
        """True if this terminal talks directly to the LAN over TCP:5000."""
        self.ensure_one()
        return self.connection_mode == 'local_tcp'

    def is_usb(self):
        """True if this terminal is reached over a USB serial port."""
        self.ensure_one()
        return self.connection_mode == 'usb'

    def is_direct(self):
        """True for any non-cloud mode (POS talks to the device via the agent).

        Direct modes share a single synchronous round-trip with no remote
        cancel/void and no wrapper `error_no` in the reply.
        """
        self.ensure_one()
        return self.connection_mode in ('local_tcp', 'usb')

    def _local_conn(self):
        """Connection info the POS agent needs to reach the terminal."""
        self.ensure_one()
        return {
            'agent_url': (self.agent_url or 'http://localhost:8090').rstrip('/'),
            'ip': (self.local_ip or '').strip(),
            'port': self.local_port or 5000,
        }

    def _tcp_check_url(self):
        """The agent URL a technician opens on the counter PC to confirm that
        PC can reach this TCP terminal. Nothing is sent to the terminal."""
        self.ensure_one()
        conn = self._local_conn()
        return '%s/valor/tcp/check?ip=%s&port=%s' % (
            conn['agent_url'], conn['ip'], conn['port'])

    def _usb_conn(self):
        """Connection info for USB (serial) mode. A blank serial_port tells the
        agent to auto-detect, so the user never has to enter an IP or port."""
        self.ensure_one()
        return {
            'agent_url': (self.agent_url or 'http://localhost:8090').rstrip('/'),
            'serial_port': self.serial_port or None,
            'baud': self.baud_rate or 9600,
        }

    # ----------------------------------------------------------------------
    # Actions
    # ----------------------------------------------------------------------
    def _get_client(self):
        """Return a configured ValorClient for this terminal."""
        self.ensure_one()
        from ..services.valor_client import ValorClient
        ICP = self.env['ir.config_parameter'].sudo()
        # Prefer this machine's own credentials; fall back to the global
        # Settings value when a field is left blank on the terminal.
        app_id = self.app_id or ICP.get_param('valor_paytech.app_id')
        app_key = self.app_key or ICP.get_param('valor_paytech.app_key')
        channel_id = self.channel_id or ICP.get_param('valor_paytech.channel_id')
        isv_cert_id = self.isv_cert_id or ICP.get_param('valor_paytech.isv_cert_id')
        environment = self.environment or ICP.get_param(
            'valor_paytech.environment', 'sandbox')

        if not app_id or not app_key:
            raise UserError(_(
                "Valor Paytech credentials are not configured for terminal "
                "'%s'. Set its APP ID and APP Key on the terminal, or set a "
                "global value in Settings.") % self.name)
        return ValorClient(
            app_id=app_id, app_key=app_key, epi=self.epi,
            channel_id=channel_id, isv_cert_id=isv_cert_id,
            environment=environment,
        )

    def action_check_status(self):
        """Manually ping the terminal to see if it's online."""
        direct = self.browse()
        for rec in self:
            if rec.connection_mode in ('local_tcp', 'usb'):
                # The Odoo server can't reach the store LAN or the counter PC's
                # USB port, so it can't probe a direct terminal. Reachability is
                # verified at the counter by the bridge agent when a
                # transaction runs.
                #
                # This is NOT a failure, so deliberately:
                #   * nothing goes into last_error -- anything parked there is
                #     read by the user as a fault on the terminal;
                #   * last_seen is NOT stamped -- the server saw nothing, and a
                #     fresh timestamp wrongly suggests the device just checked
                #     in. It keeps whatever a real transaction last recorded.
                # The explanation is shown as a notification instead.
                rec.write({'state': 'unknown', 'last_error': False})
                direct |= rec
                continue
            try:
                client = rec._get_client()
                result = client.device_status()
                # Valor returns {"devices": [{"EPI": ..., "isOnline": "1"}]}.
                # Match this terminal's EPI; treat absence as offline.
                devices = result.get('devices', []) or []
                match = next(
                    (d for d in devices
                     if str(d.get('EPI')) == str(rec.epi)), None)
                is_online = bool(match) and str(match.get('isOnline')) == '1'
                if not devices:
                    # Empty list = no devices enrolled in Valor Connect at all
                    # (offline devices would still be listed with isOnline=0).
                    err = _("No devices enrolled in Valor Connect for this "
                            "account. Enable Valor Connect for EPI %s in the "
                            "Valor portal (Valor Connect tab), not just an "
                            "API key.") % rec.epi
                elif not match:
                    err = _("EPI %s not found among %d Valor Connect device(s)"
                            ) % (rec.epi, len(devices))
                else:
                    err = False if is_online else _("Terminal reports offline")
                rec.write({
                    'state': 'online' if is_online else 'offline',
                    'last_seen': fields.Datetime.now(),
                    'last_error': err,
                })
            except Exception as e:
                _logger.exception("Failed to check terminal %s", rec.name)
                rec.write({
                    'state': 'offline',
                    'last_error': str(e),
                    'last_seen': fields.Datetime.now(),
                })
        if direct:
            if direct[0].is_local():
                message = _(
                    "%s is on the store network and is reached through the "
                    "counter PC, so the server has no way to reach it. This is "
                    "normal and not an error. To confirm that PC can reach the "
                    "terminal, open %s in a browser on it (nothing is sent to "
                    "the terminal), or simply run a test sale."
                ) % (", ".join(direct.mapped('name')),
                     direct[0]._tcp_check_url())
            else:
                ping = '%s/valor/ping' % (
                    (direct[0].agent_url or 'http://localhost:8090').rstrip('/'))
                message = _(
                    "%s is wired directly to the counter PC, so the server "
                    "has no way to reach it. This is normal and not an "
                    "error. To confirm the terminal is alive, open %s in a "
                    "browser on that PC, or simply run a test sale."
                ) % (", ".join(direct.mapped('name')), ping)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _("Checked at the counter, not from here"),
                    'message': message,
                    'type': 'info',
                    'sticky': False,
                    # Reload the form afterwards, otherwise the webclient keeps
                    # showing the stale Last Error text we just cleared.
                    'next': {
                        'type': 'ir.actions.act_window',
                        'res_model': self._name,
                        'res_id': self.id,
                        'views': [(False, 'form')],
                        'target': 'current',
                    } if len(self) == 1 else False,
                },
            }
        return True

    # -- Terminal housekeeping (spec: Settlement, Reprint, Reports, Download)
    # These are batch/maintenance operations, not tied to a POS order — they
    # run against the whole terminal, so they live here (typically used by a
    # manager at end of day) rather than in the POS cashier flow.
    def _notify(self, response, ok_msg, fail_prefix):
        """Turn a wrapper response into a sticky user notification."""
        self.ensure_one()
        approved = str((response or {}).get('error_no')) == 'S00'
        if approved:
            msg = ok_msg
            ntype = 'success'
        else:
            desc = (response or {}).get('desc') or (response or {}).get('msg') \
                or _('Unknown error')
            msg = '%s %s' % (fail_prefix, desc)
            ntype = 'warning'
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'title': self.name, 'message': msg,
                       'type': ntype, 'sticky': not approved},
        }

    def action_settlement(self):
        """Close the current batch (end-of-day settlement)."""
        self.ensure_one()
        client = self._get_client()
        try:
            response = client.settlement(confirm=True)
        except Exception as e:
            raise UserError(_("Settlement failed: %s") % e)
        return self._notify(response, _("Batch settled successfully."),
                            _("Settlement failed:"))

    def action_reprint(self):
        """Reprint the last receipt on the terminal."""
        self.ensure_one()
        client = self._get_client()
        try:
            response = client.reprint()
        except Exception as e:
            raise UserError(_("Reprint failed: %s") % e)
        return self._notify(response, _("Last receipt reprinted."),
                            _("Reprint failed:"))

    def action_report_open(self):
        """Print the open-batch summary report on the terminal."""
        return self._run_report('1', _("Open summary report sent to terminal."))

    def action_report_close(self):
        """Print the close-batch summary report on the terminal."""
        return self._run_report('2', _("Close summary report sent to terminal."))

    def _run_report(self, report_type, ok_msg):
        self.ensure_one()
        client = self._get_client()
        try:
            response = client.reports(report_type=report_type)
        except Exception as e:
            raise UserError(_("Report failed: %s") % e)
        return self._notify(response, ok_msg, _("Report failed:"))

    def action_param_download(self):
        """Trigger a parameter download on the terminal."""
        self.ensure_one()
        client = self._get_client()
        try:
            response = client.download()  # PARAMETER by default
        except Exception as e:
            raise UserError(_("Parameter download failed: %s") % e)
        return self._notify(response, _("Parameter download triggered."),
                            _("Parameter download failed:"))

    def action_view_transactions(self):
        self.ensure_one()
        return {
            'name': _('Valor Transactions'),
            'type': 'ir.actions.act_window',
            'res_model': 'valor.transaction',
            'view_mode': 'list,form',
            'domain': [('terminal_id', '=', self.id)],
            'context': {'default_terminal_id': self.id},
        }
