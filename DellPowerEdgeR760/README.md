# Dell PowerEdge R760 — inside the box

A digital-twin web app for the Dell PowerEdge R760 2U rack server, following
the same pattern as `GPU/`: a pure FastAPI engine that emits the power-on
sequence as data, and a React/Vite frontend (Dell clean-design skin) that
plays it back.

Written for a technically skilled reader who is new to the product: what's
inside the chassis, what happens between plugging in the AC cord and a running
OS, what can be configured into the box, and what real deployments look like.

## Run

```bash
./DellPowerEdgeR760/scripts/start_all.sh    # backend :8001 (background) + frontend :5174 (foreground)
./DellPowerEdgeR760/scripts/stop_all.sh     # stop both
```

Backend tests: `cd DellPowerEdgeR760/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd DellPowerEdgeR760/frontend && npm run build`

Vite proxies `/api` → `http://localhost:8001`, so open http://localhost:5174.
Ports are offset from the GPU app (8000/5173) so both can run at once.

## Pages

- **Power-on** — play the plug-in-to-OS trace; chassis regions light up per
  step (standby rail → iDRAC boot → fans → POST/memory training → boot → OS).
- **Inside the chassis** (`#anatomy`) — annotated top-down floorplan traced
  from Dell's interior photo; hover/click for what each block does.
- **Components & options** (`#components`) — the configuration menu:
  processors, memory, drive bays, RAID, boot, network, GPUs, power, cooling,
  management, rack hardware.
- **Use cases** (`#usecases`) — virtualization host, AI inference node, OLTP
  database server, each with a resolvable build sheet.

See `initial_spec.md` for architecture, data models, and invariants.

## Restart paths

The power-on page plays three traces (`?scenario=`, `#scenario=<id>`, listed
by `GET /api/scenarios`): `cold-boot` (the default, unchanged), `warm-reboot`
and `reboot-after-dimm-swap`. `GET /api/reboots` returns seconds out of
service and the share spent in each stage, computed from the trace stamps,
for the comparison bars and the "hosts one at a time" line.

Invariants (`backend/tests/test_reboots.py`): the warm trace has no `standby`
or `bmc` phase, keeps iDRAC lit on every step and never trains memory; the
DIMM-swap trace trains memory and is no shorter than the cold boot; stage
totals add to the last stamp.

- **Sourced** (Dell R760 Installation and Service Manual, Memory Settings):
  Fast reuses saved training while the memory configuration is unchanged; a
  configuration change enables Retrain at Next boot for one full pass.
  **Sourced** (Dell article 000053203, written about DDR4 Xeon servers):
  logged memory errors schedule retraining and force a cold reboot.
- **Assumed, not confirmed:** that a firmware update can bring retraining
  back; that fans stay under iDRAC control on a warm reset; that drives stay
  spinning. The iDRAC user guide was not read.
- **Illustrative:** every second and watt. Hands-on time for the DIMM swap is
  not on the clock.
