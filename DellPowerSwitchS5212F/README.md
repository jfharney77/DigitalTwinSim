# DellPowerSwitchS5212F — a small switch that is non-blocking, and two of them in one rack unit

## What's missing

Registered as `partial` by `scripts/new_twin.py`; the twin itself is built to DCI-142's acceptance list. Before the status moves to `built`: flip it in `scripts/gen_components.py`, add a `budgets.json` row (`scripts/check_budgets.py --update DellPowerSwitchS5212F`), add the signature id to the root CLAUDE.md, and run `npm install` at the repository root so the lockfile learns the workspace. Dell's S5200-ON spec sheet refused this project, so its watts, fixed supplies and fans, airflow and tandem tray stay labelled unverified until someone reads it.

A digital twin of two **Dell PowerSwitch S5212F-ON** switches in one tandem
tray. The S5212F-ON is the smallest switch in Dell's S5200-ON 25/100GbE
family: half-width, 1RU, 12 SFP28 ports at 25 GbE and 3 QSFP28 ports at 100
GbE. It is the top-of-rack switch for a small room: a branch, a two-node
edge cluster, a lab. (Catalog item DCI-142.)

## The one idea

**A small switch can be non-blocking.** 12 × 25 = 300 Gb/s of server ports
against 3 × 100 = 300 Gb/s of uplink is 1:1. The second idea is what
redundancy costs: two half-width switches share one rack unit and run as a
VLT pair, every server has a port on each, and the pair link comes out of
the uplinks.

| Build | Down (Gb/s) | Up (Gb/s) | Oversubscription |
|---|---|---|---|
| One switch, all three 100G ports up | 300 | 300 | 1:1 |
| VLT pair, one 100G port per switch to the pair link (default) | 300 per switch | 200 per switch | 1.5:1 |
| VLT pair with one switch failed | 300 (one port per server) | 200 | 1.5:1, every server at half its bandwidth |
| VLT pair, two 100G ports per switch to the pair link | 300 per switch | 100 per switch | 3:1 |

The pair-link width is a control (`GET /api/pair?link_ports=1|2`, and a
select on the trace page). It is a design choice, not Dell guidance.

- **Hero counter:** `serversDown`, which exists to be 0, beside
  `singleSwitchServersDown`: the same room on one S5212F-ON, which is the one
  that loses the fan. It reads 12 while that switch is out.
- **The honest cost:** a third of each switch's uplink, always, for the pair
  link; half of every server's bandwidth (25 Gb/s instead of 50) and no
  redundancy at all while switch B is out of the tray.

## Non-blocking is not "never drops" (TI-059)

1:1 is a statement about totals. One port can still be flooded, and then the
switch drops. `GET /api/buffer` (the "Buffer planner" card on the trace page)
takes one burst into one port: `fill_time_ms(ingress, egress, buffer_mb)` =
buffer x 8 / (ingress - egress), infinite when ingress does not exceed egress.
The one parameter is `burst_ms`; the answer holds every mix of senders into a
server port (0-11 servers, 0-3 uplinks) or an uplink (0-12 servers, 0-2
uplinks), and the page picks one. The burst lengths the page offers are listed
in `frontend/static.json` too, so the hosted build answers each.

| Into one 25 Gb/s server | Fill time, at most | 0.6 ms burst |
|---|---|---|
| 11 servers (the trace's burst) | 1.02 ms | fits |
| one 100 Gb/s upstream sender | 3.41 ms | fits, drops past 3.4 ms |
| two uplinks | 1.46 ms | fits |
| 11 servers and two uplinks | 0.57 ms | 33.75 MB wanted, drops 1.75 MB |

Every time is a ceiling: it gives the whole 32 MB to one port, and per-port
and per-queue limits are not published here. Flow control and congestion
marking are not modelled, nor is a TCP sender backing off. The upstream sender
is the case of a storage or backup server that can deliver 100 Gb/s to one
host.

## Run

```
scripts/dev.sh DellPowerSwitchS5212F    # backend :8129, frontend :5302
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Trace: `GET /api/pair` (optional `link_ports=2`), with an `arithmetic`
  block holding the port counts and the three formulas' results.
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step.

## The trace

Phases, one step each: `off → power → nos → ports → vlt → serve → burst →
fail → serve-degraded → replace → steady` (11 steps).

Pure helpers, pinned by `backend/tests/test_engine.py`:

- `oversubscription(down, up)` = down / up.
- `uplink_after_vlt(link_ports)` = (3 − link_ports) × 100.
- `burst_absorb_ms(senders, port_gbps, buffer_mb)` = buffer × 8 /
  ((senders − 1) × port_gbps). 11 senders at 25 Gb/s into one: 32 MB × 8 /
  250 Gb/s = 1.024 ms (decimal MB). It assumes the whole shared buffer serves
  one port, so it is an upper bound; per-port limits are lower and not
  published here.

Invariants:

- `oversubscription` is 1.0 on the single-switch step (`ports`) and 1.5 on
  the default pair step (`vlt`), 3.0 with a two-port pair link, always
  computed from `downGbps` and `upGbps`.
- `upGbps == uplink_after_vlt(vltLinkPorts)` on every step where a switch is
  forwarding. (Deviation from the spec's "every step": with no switch
  forwarding, `upGbps`, `downGbps` and `oversubscription` are 0, not the
  configured capacity.)
- `serversDown == 0` on every step for both pair-link widths, including
  `fail` and `serve-degraded`, where switch B is not even up; the
  counterfactual is 12 exactly while switch B is not forwarding.
- Two cables are not redundancy until the pair forms: at `ports` both
  switches forward but every server runs on one link (a standard LACP bond
  aggregates to one partner).
- `switchWatts` (switch A) stays within 0–304 W; it is 140 W at half load.
- The burst parks 18.75 MB, inside the 32 MB buffer, and drops nothing.
- The wait for the replacement (`serve-degraded`) is the unique longest
  stage.
- Lit regions agree with the switch states; shared invariants via
  `twinkit.testing` (phase order, regions, determinism, purity).

Tour: nine beats, 226 s. Signature step `non-blocking-on-the-faceplate`,
pinned to the trace step labelled "One switch alone: 300 Gb/s down, 300 Gb/s
up, 1:1". A second pinned beat, `the-whole-switch-is-the-part`, is the
failed-fan step. The one question (before the signature) asks how much
traffic waits when every server sends north at once.

## Sourced, estimated, illustrative

**Sourced** (read 2026-12-10 through ordinary public access):

- Dell's S5212F-ON product page: "PowerSwitch S5212F-ON",
  "High-performance, open networking 25GbE top-of-rack switch", "1RU,
  half-width fixed ports", 880 Mpps, 100–240 VAC 50/60 Hz, 0–45 °C, 5–90% RH
  non-condensing, Open Networking. No price, port count or watts.
- Dell's data-centre switches comparison page (Ireland store): "12x 25 GbE
  SFP28, 3x 100 GbE QSFP28", Broadcom Trident3-X5, 1.08 Tbps, forwarding
  "440 Bpps" (sic), 32 MB buffer, 906 ns.
- Dell's S Series 25/100GbE overview page: S5212F-ON 1RU half-width, 880 Mpps.

**Estimates, labelled unverified in code and copy:** Dell's PowerSwitch
S5200-ON spec sheet refused this project's request (HTTP 403, 2026-12-10).
Everything the DCI-142 spec quotes from it is carried as "as quoted in
DCI-142; unverified": 140 W typical and 304 W maximum, two AC or two DC
supplies, "fixed power supply and fans on S5212F-ON", either airflow
direction, and "will utilize a tandem tray for mounting". The fixed fans are
load-bearing for the fail step; if the sheet says otherwise, the step
becomes a whole-switch failure and the lesson stands.

**Illustrative:** the pair-link width (1 or 2), the twelve-server room, the
per-load power model (90 W base + 2 W a port + 40 W × load), the 0.6 ms
burst, the four-hour replacement wait, every elapsed time, and the use
cases (not named customers). The anatomy's `year` field (2019) was not read
from a Dell page and is not shown in the UI.

**Open questions, shown on the anatomy page and not resolved:**

- Packet rate: 880 Mpps (product page) against 440 (comparison page,
  printed "Bpps"). A factor of two usually means one counts both
  directions; neither page says which.
- Switching capacity: every port both ways is 2 × (300 + 300) = 1,200 Gb/s;
  Dell lists 1.08 Tbps. The twin shows both.

## Photos

None. The map photo slot holds a schematic drawn for this project
(`frontend/public/s5212f-tray.svg`), credited as such. No openly licensed
photograph of the product was searched for in this pass.
