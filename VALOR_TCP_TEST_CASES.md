# Valor TCP connection — deploy and test cases

**What this adds.** A Valor terminal can now be driven over the store network
(Valor "POS SEMI Integration → For TCP": terminal listens on port 5000 and shows
*"Server is Waiting for Transaction"*). The POS reaches it through the counter-PC
agent, the same way it reaches a USB terminal.

**What did not change.** Cloud (Valor Connect) and USB terminals behave exactly
as before: same routes, same payloads, same screens. Every new code path runs
only when the terminal's Connection Mode is **TCP (Local Network)**
(`connection_mode = 'local_tcp'`, the key the module already had), and the
automated suite checks both other modes still take their old path.

| Piece | Version | Change |
|---|---|---|
| `pos_valor_paytech` | `18.0.1.2.0` | TCP option label, IP/port validation, POS "Valor Terminal" menu works over TCP, `/pos_valor/menu/local_record` |
| `agent/valor_agent.py` | **1.8.0** | one transaction per TCP terminal, clear "could not connect" errors, `/valor/tcp/check`, Reprint's bare reply |

---

## 1. Deploy

### Server (each database that has `pos_valor_paytech` installed)

```bash
odoo -d <DB> -u pos_valor_paytech --stop-after-init --no-http
docker compose restart web          # new controller route + Python changes
```
Then flush the POS bundle **through the ORM** with
`addons/_ops/flush_pos_assets.py` (a raw SQL `DELETE` on `ir_attachment` leaves
a stale bundle; see that script's docstring), and hard-refresh each POS.

### Counter PC

`agent/dist/valor-agent.exe` in the repo is an **old build (1.6.0)**. Rebuild on
Windows (`agent\build-windows.bat`), install with `Install-Startup.bat`, and
confirm `http://localhost:8090/valor/ping` shows `"version": "1.8.0"`.
An older agent still runs TCP sales, but without the protections below, and
the menu's Reprint would wait out its timeout.

### Valor portal and terminal

1. Portal → Device Management → EPI → Edit Parameter → Terminal & Transaction
   → Valor Connect → enable **Connection Type** → **TCP** → Save.
2. Param Download on the terminal. It shows its IP and *"Server is Waiting for
   Transaction"*.
3. Reserve that IP in the router (DHCP reservation).
4. Odoo → Point of Sale → Valor Paytech → Terminals: Connection Mode
   **TCP (Local Network)**, Local IP, Local Port `5000`, Agent URL
   `http://localhost:8090`.
5. Press **Check Status**; open the link it gives
   (`http://localhost:8090/valor/tcp/check?ip=…&port=5000`) **on the counter
   PC**. Expect `"reachable": true`.

Requirements from Valor: terminal on Ethernet or Wi-Fi, on the same network
as the counter PC. TCP works on VL100 / VL100 Pro / VL110 / VL300 / VL500 /
VL550 / VP350 / VP550 / VP800, not on VP300 / VP300 Pro / RCKT.

---

## 2. Automated tests — all passing (2026-09-24)

| Layer | Where | Tests | What it proves |
|---|---|---|---|
| Agent | `addons/_ops/counter_agent_tests/test_valor_agent.py` | 102 (41 new) | TCP wire format (bare compact JSON, no framing, no cloud keys); both known ack shapes; approve / decline / STATE -1 / STATE -2 / partial / settlement / report / download replies are returned, not swallowed; Reprint's bare `{"STATE":"0"}`; refused / timed-out / unresolvable / unreachable connects are "not reached"; ack-then-hangup is "maybe charged"; second payment to a busy terminal is refused and never connects; other terminals are not blocked; `/valor/tcp/check` sends zero bytes and never interrupts a sale |
| POS JS | `addons/_ops/counter_agent_tests/valor_tcp_pos.test.mjs` | 23 new | exact agent request body for TCP (and USB unchanged); failure filing ("no money moved" vs "outcome unknown"); the menu over TCP: sale, void, settle, reprint, balances, decline, unrecorded reply, Odoo unreachable after the terminal answered, Device Status (and old agent / wrong program / no agent), cancel before send |
| Existing JS suites | same folder | 25 + 14 | unchanged, still pass |
| Odoo | `addons/pos_valor_paytech/tests/` | 39 new | IP/port validation; the real routes → **real agent** → fake terminal for sale, refund, options/tags, decline, cancel on keypad, partial, terminal off, ack-then-silence, late failure report, double send; cancel/void refused without calling the cloud; every menu payload; menu end-to-end; **cloud and USB terminals still take their old path** |
| Browser | real POS UI → Odoo → real agent → fake TCP terminal | 18 checks | POS boots with no JS errors; card sale approved, card block on receipt; menu Device Status / Reprint / Void / Settle; no Cancel button while the terminal owns the op; terminal switched off → plain error, line left retryable, audit row *Error* |

Run the first three with `bash addons/_ops/counter_agent_tests/run.sh`
(python3 + node 18, no Odoo, no hardware). The Odoo tests:
`odoo -d <scratch db> -i pos_valor_paytech --test-enable --test-tags /pos_valor_paytech --stop-after-init`
— use a scratch database, never a live one.

The browser run was a one-off against a scratch database and is not in the
repo.

---

## 3. At the store — what only a real terminal can prove

Run on **one** till first, with a $1.00 test amount. "Audit row" = Point of
Sale → Valor Paytech → the terminal → Transactions.

### Setup

| ID | Pri | Steps | Expected | Fail if |
|---|---|---|---|---|
| T-01 | P0 | Portal → TCP → Param Download | terminal shows its IP and "Server is Waiting for Transaction" | no IP shown |
| T-02 | P1 | In Odoo type `http://192.168.1.50`, then `192.168.1.50:5000`, then `192.168.1.300` as Local IP | each is refused with a message saying what is wrong; the plain IP saves | a bad value saves |
| T-03 | **P0** | Check Status → open the link on the counter PC | `"reachable": true`; **the terminal screen does not change** | the terminal shows an error, beeps, or leaves "Waiting for Transaction" — the check must then not be used; report it |
| T-04 | P1 | Same link with a wrong IP | `"reachable": false`, "no answer within 10s … same network" | anything else |

### Payments

| ID | Pri | Steps | Expected | Fail if |
|---|---|---|---|---|
| T-05 | P0 | $1.00 credit sale, tap | amount appears on the terminal within ~2s; approved; receipt shows ACCT#/AUTH; audit row *Approved* | no amount on the terminal, or POS error after the terminal approved |
| T-06 | P0 | Debit sale, chip + PIN | approved | — |
| T-07 | P0 | Declined card | "Payment declined: …"; line stays retryable; audit *Declined* | order can be validated |
| T-08 | P0 | Cancel on the terminal keypad | "Terminal error: … Timeout/Cancelled"; audit *Error* | POS hangs |
| T-09 | P1 | Send, present no card, wait | ends by itself within ~3 min with an error | POS waits forever |
| T-10 | P0 | Refund order paid back to card | terminal shows a **refund**; approved; audit type *Refund* | terminal shows a sale |
| T-11 | P1 | Partial approval (gift/prepaid card with low balance) | partial amount recorded, rest stays due | order marked fully paid |
| T-12 | P2 | Tip on terminal (if enabled on the payment method) | tip added to the line | — |
| T-13 | **P0** | Press Send twice fast, or pay the same till from a second tab | second attempt: "A card payment is already running on this terminal"; **one** charge on the terminal | two amounts reach the terminal |
| T-14 | P1 | Press Cancel in the POS during a sale | POS says to cancel on the terminal keypad | POS marks it cancelled while the terminal still takes the card |

### Failures

| ID | Pri | Steps | Expected | Fail if |
|---|---|---|---|---|
| T-15 | P0 | Terminal switched off, then Send | "Could not connect to the terminal at … refused / no answer"; audit *Error*; after switching on, retry works | audit *Timeout*, or no message |
| T-16 | P1 | Change the terminal's IP (or the Odoo IP) | same "Could not connect" message naming the IP | a vague error |
| T-17 | **P0** | Start a sale; after the amount shows, pull the terminal's network cable | POS error; audit **Timeout** (outcome unknown); check the terminal/portal for the charge before retrying | audit *Error*, which would hide a possible charge |
| T-18 | P1 | Stop the agent, then Send | "Could not reach the Valor bridge agent"; audit *Error* | — |
| T-19 | P2 | Fresh Chrome profile | if blocked, grant Site settings → Local network access (not a TCP issue; same as USB) | — |

### Valor Terminal menu (TCP terminal selected)

| ID | Pri | Steps | Expected | Fail if |
|---|---|---|---|---|
| T-20 | P1 | Device Status | "accepted a connection from this PC" | — |
| T-21 | P0 | Void Transaction with the TRAN NO from the terminal receipt | terminal voids it; POS shows APPROVED + Tran No | voids the wrong transaction |
| T-22 | P1 | Settle Batch | batch number and count shown; terminal prints | — |
| T-23 | **P1** | Reprint Receipt | terminal reprints; POS shows APPROVED within seconds | POS waits ~3 min — the real reply is not the documented bare `{"STATE":"0"}`; capture the agent window output |
| T-24 | P2 | Open / Close / Detail / Tip report | terminal prints; POS shows the totals | — |
| T-25 | P2 | Gift / EBT balance | balance shown in dollars | — |
| T-26 | P2 | Param Download | status message shown | — |

### Regression

| ID | Pri | Steps | Expected |
|---|---|---|---|
| R-01 | P0 | Sale on a **cloud** terminal | unchanged: amount on terminal, polls, approves |
| R-02 | P0 | Sale on a **USB** terminal | unchanged |
| R-03 | P1 | Open Cash Drawer on a till running agent 1.8.0 | drawer opens |

---

## 4. Known limits

- **No remote cancel over TCP.** Valor documents none; cancel on the keypad.
  Same as USB.
- **One terminal, one counter PC.** The "already running" guard lives in the
  agent, so it protects one PC. Two PCs pointed at the same terminal are not
  protected from each other.
- **`/valor/tcp/check` has not been tried on real hardware.** It opens and
  closes a connection without sending anything; T-03 confirms the terminal
  does not mind.
- **Reprint's reply shape is from the spec (v1.0.8 p.78)**, not observed. T-23
  confirms it.
- **Cloud and USB menus are unchanged.** On a USB terminal the menu still goes
  through the cloud, as before; the TCP routing could be extended to USB later.
