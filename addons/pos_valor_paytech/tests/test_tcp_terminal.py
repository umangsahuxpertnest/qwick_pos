# -*- coding: utf-8 -*-
"""TCP connection mode: terminal configuration and validation."""
import itertools

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.pos_valor_paytech.models.valor_terminal import (
    tcp_address_problem,
)

_epis = ('25%08d' % n for n in itertools.count(10000000))


@tagged('post_install', '-at_install')
class TestTcpTerminalConfig(TransactionCase):

    def _terminal(self, **vals):
        return self.env['valor.terminal'].create(dict({
            'name': 'Counter 1',
            'epi': next(_epis),
            'connection_mode': 'local_tcp',
            'local_ip': '192.168.1.50',
        }, **vals))

    def test_tcp_is_offered_next_to_cloud_and_usb(self):
        selection = dict(
            self.env['valor.terminal']._fields['connection_mode'].selection)
        self.assertEqual(set(selection), {'cloud', 'local_tcp', 'usb'})
        self.assertEqual(selection['local_tcp'], 'TCP (Local Network)')

    def test_valid_addresses(self):
        for ip in ('192.168.1.50', '10.0.0.5', '192.168.20.139',
                   ' 192.168.20.139 ', 'valor-till-1', 'till1.store.local'):
            self.assertEqual(tcp_address_problem(ip), '', ip)

    def test_address_is_trimmed_before_use(self):
        term = self._terminal(local_ip='  192.168.20.139 ')
        self.assertEqual(term._local_conn()['ip'], '192.168.20.139')

    def test_invalid_addresses_are_rejected(self):
        for ip in ('192.168.1.300', '192.168.1', '192.168.1.50.7',
                   'http://192.168.1.50', '192.168.1.50:5000',
                   '192.168.1.50/24', 'fe80::1', 'till 1', '-till'):
            with self.subTest(ip=ip), self.assertRaises(ValidationError):
                self._terminal(local_ip=ip)

    def test_ip_is_required(self):
        for ip in (False, '', '   '):
            with self.subTest(ip=ip), self.assertRaises(ValidationError):
                self._terminal(local_ip=ip)

    def test_port(self):
        self.assertEqual(self._terminal()._local_conn()['port'], 5000)
        # Cleared port falls back to the Valor default.
        self.assertEqual(self._terminal(local_port=0)._local_conn()['port'], 5000)
        self.assertEqual(self._terminal(local_port=5001)._local_conn()['port'], 5001)
        for port in (-1, 65536, 70000):
            with self.subTest(port=port), self.assertRaises(ValidationError):
                self._terminal(local_port=port)

    def test_other_modes_are_not_validated(self):
        # A leftover address on a cloud / USB terminal is ignored, so saving
        # those terminals keeps working exactly as before.
        for mode in ('cloud', 'usb'):
            term = self._terminal(connection_mode=mode, local_ip='not an ip')
            term.name = 'Renamed'
            self.assertFalse(term.is_local())

    def test_switching_an_existing_terminal_to_tcp_is_validated(self):
        term = self._terminal(connection_mode='cloud', local_ip=False)
        with self.assertRaises(ValidationError):
            term.connection_mode = 'local_tcp'
        with self.assertRaises(ValidationError):
            term.write({'connection_mode': 'local_tcp',
                        'local_ip': '192.168.1.50:5000'})
        term.write({'connection_mode': 'local_tcp', 'local_ip': '192.168.1.60'})
        self.assertTrue(term.is_local())

    def test_mode_helpers(self):
        tcp = self._terminal()
        usb = self._terminal(connection_mode='usb')
        cloud = self._terminal(connection_mode='cloud')
        self.assertEqual((tcp.is_local(), tcp.is_usb(), tcp.is_direct()),
                         (True, False, True))
        self.assertEqual((usb.is_local(), usb.is_usb(), usb.is_direct()),
                         (False, True, True))
        self.assertEqual((cloud.is_local(), cloud.is_direct()), (False, False))

    def test_connection_info(self):
        term = self._terminal(agent_url='http://localhost:8090/')
        self.assertEqual(term._local_conn(), {
            'agent_url': 'http://localhost:8090',
            'ip': '192.168.1.50', 'port': 5000})
        self.assertEqual(
            term._tcp_check_url(),
            'http://localhost:8090/valor/tcp/check?ip=192.168.1.50&port=5000')

    def test_check_status_points_at_the_tcp_check(self):
        term = self._terminal(last_error='old error')
        action = term.action_check_status()
        message = action['params']['message']
        self.assertIn('/valor/tcp/check?ip=192.168.1.50&port=5000', message)
        self.assertIn('store network', message)
        self.assertEqual(term.state, 'unknown')
        self.assertFalse(term.last_error)
        self.assertFalse(term.last_seen, 'the server saw nothing')

    def test_check_status_for_usb_is_unchanged(self):
        term = self._terminal(connection_mode='usb')
        message = term.action_check_status()['params']['message']
        self.assertIn('http://localhost:8090/valor/ping', message)
        self.assertIn('wired directly to the counter PC', message)
