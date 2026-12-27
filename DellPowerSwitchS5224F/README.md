# DellPowerSwitchS5224F — four uplink ports, and what a second switch takes out of them

A digital twin of a rack on **Dell PowerSwitch S5224F-ON** top-of-rack
switches. The S5224F-ON is the 24-port member of Dell's S5200-ON 25/100GbE
family: 1RU, 24 SFP28 ports at 25 GbE and 4 QSFP28 ports at 100 GbE. It is
the size of switch a 24-node block, an edge room or a lab rack uses.
(Catalog item DCI-392.)

## The one idea

**On a small top-of-rack switch the uplink count, not the speed, sets the
rack's oversubscription, and redundancy is paid for out of it.** 24 × 25 =
600 Gb/s of server ports against 4 × 100 = 400 Gb/s of uplink is 1.5:1.
There are only four uplink ports, so every port a VLT pair gives to the link
between its two switches is a quarter of that switch's way out.

| Build | Servers per switch | Down (Gb/s) | Up per switch (Gb/s) | Ratio | Up for the rack (Gb/s) |
|---|---|---|---|---|---|
| One switch, all four ports up (`one-switch`) | 24 | 600 | 400 | 1.5:1 | 400 |
| VLT pair, pair link on 2 × 100 GbE per switch (default trace) | 24 | 600 | 200 | 3:1 | 400 |
| VLT pair, pair link on 1 × 100 GbE (`vlt-pair-100g-one-link`) | 24 | 600 | 300 | 2:1 | 600 |
| VLT pair, pair link on 2 × 25 GbE server ports (`vlt-pair-25g`, to confirm) | 22 | 550 | 400 | 1.375:1 | 800 |
| Default pair with one switch reloading | 24 | 600 | 200 | 3:1 on the survivor | 200 |

Every cell is computed in `backend/app/budget.py` and served in the trace's
`arithmetic.builds`. The default pair has exactly the rack uplink of one
switch alone (2 × 200 = 400): the second switch buys a second link per
server and a reload nobody notices, not more way out.

- **Hero counter:** `serversDown`, which exists to be 0 in a pair, beside
  `singleSwitchServersDown`: the same rack on one S5224F-ON, the one that
  reloads. It reads 24 while that switch is away.
- **The honest cost:** 3:1 per switch against 1.5:1 standalone, always; half
  of every server's bandwidth (25 Gb/s instead of 50) and half the rack's
  uplink (200 Gb/s instead of 400) while one switch reloads.

## Run

```
scripts/dev.sh DellPowerSwitchS5224F    # backend :8148, frontend :5321
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build and unit tests: `cd frontend && npm run build && npm test`
- Trace: `GET /api/pair`, with an `arithmetic` block (port counts, the
  builds table, buffer share, power band, the three forwarding figures).
- Other builds: `GET /api/scenarios` lists `one-switch`,
  `vlt-pair-100g-one-link` and `vlt-pair-25g`; `GET /api/pair?scenario=<id>`
  plays one (404 for an unknown id), `#scenario=<id>` in the UI. The default
  trace is the same whether or not a scenario is ever asked for.
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step, and combine with a scenario as `#scenario=<id>&phase=<name>`.

## The trace

Pair builds, one step each: `off → power → nos → ports → vlt → serve →
stage → reload → rejoin → steady` (10 steps). The one-switch build has no
`vlt` and no `rejoin` (8 steps).

Each step carries `downGbps`, `uplinkGbps`, `oversub`, `rackUplinkGbps`,
`serverGbpsAvailable`, and `uplinkRolesA` / `uplinkRolesB`: what each of the
four QSFP28 ports is doing (`spine`, `vlti`, `idle` for a pair-link port
whose peer is away, `off`). The map colours the four cages by role and
prints the sum under each switch's name.

Pure helpers in `backend/app/budget.py`, pinned by `tests/test_budget.py`:

- `oversub(servers, server_gbps, uplinks, uplink_gbps, vlti_ports, vlti_on)`
  returns servers, down, up, the ratio, the pair link's Gb/s and the count
  of spine ports. `vlti_on` is `"100g"`, `"25g"` or `"none"`.
- `buffer_per_port_mb()` = 32 / 24 = 1.33 MB; `buffer_per_port_ms()` =
  share × 8 / 25 Gb/s = 0.43 ms; `burst_fill_us(400)` = share × 8 / 375 Gb/s
  = 28 µs (four uplinks into one server port). Decimal megabytes. These are
  an even share of a buffer that is in fact shared; `PhysicsFabric`'s
  buffer-sharing mode (DCI-139) works the shared case through.
- `power_band()` returns the sheet's 200 W typical, 455 W maximum, 4.2 A at
  110 VAC, 2.1 A at 220 VAC and 1,552 BTU/h, with 455 W recomputed three
  ways beside them (4.14 A, 2.07 A, 1,552.5 BTU/h).
- `line_rate_mpps(gbps)` = bits per second / (84 bytes × 8): 1,488 Mpps for
  the 1,000 Gb/s port sum. The twin's arithmetic, shown beside Dell's three
  figures.

Invariants (`tests/test_engine.py`):

- `oversub == downGbps / uplinkGbps` on every step where a switch forwards,
  and `uplinkGbps` is 100 × the number of `spine` roles on a forwarding
  switch. With no switch forwarding all three are 0.
- 1.5 on the standalone step (`ports`), 3.0 on the default pair step
  (`vlt`); 2.0 and 1.375 in the other pair builds.
- `rackUplinkGbps == uplinkGbps ×` (switches forwarding). The reload step
  shows 200 against 400 in service, and `serverGbpsAvailable` 25 against 50.
- `serversDown == 0` on every step of every pair build; in `one-switch` it
  is 24 on the reload step and 0 elsewhere.
- During the reload the survivor's pair-link ports read `idle`: its uplink
  does not grow back.
- Two cables are not redundancy until the pair forms: at `ports` both
  switches forward but every server runs on one link.
- The default pair's rack uplink equals one switch's (400 Gb/s).
- No step carries a wattage.
- A scenario never changes the default trace.
- Lit regions agree with the switch states; shared invariants via
  `twinkit.testing` (phase order, regions, determinism, purity).

Tour: eight beats, 204 s. Signature step `redundancy-paid-in-uplinks`,
pinned to the trace step labelled "The pair link takes 2 of the 4 uplink
ports per switch: 3:1". The one question (on the beat before it) asks what
the ratio becomes when two of four ports go to the pair link.

Reading levels: the overview, the trace page's intro, every trace step in
every build and every scenario title and summary are authored at all five
levels; the tour at 1, 3 and 5; region, catalog and use-case text at 1, 3
and 5 or level 3 only.

## Sourced, quoted, illustrative

**Sourced** (read 2026-12-18 through ordinary public access):

- Dell's data-centre switches comparison page (US store; the Ireland
  store's copy reads the same), PowerSwitch S5224F-ON row: "24x 25 GbE
  SFP28, 4x 100 GbE QSFP28", Broadcom Trident3-X5, switch capacity 1.08
  Tbps, forwarding capacity printed "720 Bpps", buffer 32 MB, latency
  881 ns.
- Dell's S5224F-ON product page (US): "1RU Fixed ports", 1.42 Bpps, 100–240
  VAC 50/60 Hz, 0–45 °C, Open Networking, Contact Sales with no price.
- Dell's S Series 25/100GbE overview page (Canada): S5224F-ON 1RU fixed
  ports, 954 Mpps.
- Dell's S Series overview page (US): S5224F-ON 1.42 Bpps.

**Quoted, not re-read.** Dell's S5200-ON specification sheet refused this
project's request (HTTP 403, 2026-12-18). Everything from it is carried as
quoted in the DCI-392 spec, whose author read the sheet on 2026-12-17, and
is labelled "quoted, not re-read" in code and copy: 200 W typical and 455 W
maximum, 4.2 A at 110 VAC and 2.1 A at 220 VAC, 1,552 BTU/h, 720 Mpps, two
AC supplies, four fan modules, either airflow direction.

**Not read at all.** The OS10 VLT configuration guide (Dell's support site
returned 403). So the twin states no minimum number of pair-link members,
no rule on which ports may carry the pair link, and no delay-restore
default. The 25 GbE pair-link build is marked "to confirm" wherever it
appears.

**Illustrative:** where the pair link goes (a design choice in every
build), the 24-server rack, the install order (uplinks first, pair second),
the upgrade and its eight-minute reload, every elapsed time, and the use
cases (not named customers). The anatomy's `year` field (2019) was not read
from a Dell page and is not shown in the UI.

**Open questions, shown on the anatomy page and the trace page and not
resolved:**

- Forwarding rate: "720 Bpps" (comparison page; 720 Mpps on the spec sheet
  as quoted), 954 Mpps (Canada overview), 1.42 Bpps (US product page and US
  overview). The twin lists all three with their sources and picks none.
- Switching capacity: the port sum is 1,000 Gb/s one way and 2,000 both
  ways; Dell lists 1.08 Tbps.
- Maximum current: the sheet's 4.2 A and 2.1 A are a little above 455 W
  over 110 and 220 V (4.14 A, 2.07 A). The twin shows both and assumes no
  power factor.

## Differences from the DCI-392 spec

- Scaffolded from `DellPowerSwitchS5212F` (same family and port
  arithmetic), not `DellPowerSwitchS5448F`. The upgrade story (stage,
  reload, rejoin, steady) follows the S5448F twin's.
- Scenario ids: the spec's `vlt-pair-100g` and `upgrade-one` are the default
  trace, since every pair build includes the upgrade. The single-link build
  the spec's table lists has the id `vlt-pair-100g-one-link`.
- `power_band()` adds the recomputed currents and heat. 455 W × 3.412142 is
  1,552.5 BTU/h, not the spec's rounded 1,552; the sheet's figure is within
  one.
- The spec sheet could not be re-read, so the spec's "every number comes
  from a cited constant" holds with the sheet's figures cited as quoted.

## Photos

None. The map photo slot holds a schematic drawn for this project
(`frontend/public/s5224f-faceplate.svg`), credited as such. No openly
licensed photograph of the product was searched for in this pass.
