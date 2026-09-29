#!/usr/bin/env bash
# Run the whole counter-agent test suite (cash drawer + Valor bridge).
#
#   bash addons/_ops/counter_agent_tests/run.sh
#
# Needs python3 and node 18+. Nothing else -- the tests stand up real HTTP
# servers on loopback and drive the real code, so no Odoo and no hardware.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail=0

echo "=== valor-agent (python) ==============================================="
python3 "$HERE/test_valor_agent.py" 2>&1 | tail -5 || fail=1

echo
echo "=== POS cash-drawer probe (node) ======================================="
node "$HERE/drawer_probe.test.mjs" || fail=1

echo
echo "=== POS -> Valor bridge agent (node) ==================================="
node "$HERE/valor_agent_call.test.mjs" || fail=1

echo
echo "=== POS -> Valor TCP terminal: payment driver + menu (node) ============="
node "$HERE/valor_tcp_pos.test.mjs" || fail=1

echo
if [ "$fail" -eq 0 ]; then echo "ALL SUITES PASSED"; else echo "SOME SUITES FAILED"; fi
exit "$fail"
