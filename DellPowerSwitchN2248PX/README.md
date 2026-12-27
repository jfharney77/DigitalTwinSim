# DellPowerSwitchN2248PX — the wall outlet sets the PoE budget

A digital twin of one **Dell PowerSwitch N2248PX-ON** in a wiring closet. The
N2248PX-ON is a 1U campus access switch with 48 multigigabit (1G/2.5G) PoE
ports: ports 1 to 24 give up to 30 W each (802.3at) and ports 25 to 48 up to
60 W each (802.3bt Type 3), 24 × 30 + 24 × 60 = 2,160 W in all. It has
4 × 25G SFP28 uplinks, 2 × QSFP+ stacking ports, two supply bays and a
connector for an external power shelf. (Catalog item DCI-382.)

## The one idea

**The same switch with the same supplies has a different PoE budget on a
different outlet.** A 1,600 W supply gives 1,600 W only on a 200 to 240 V
circuit; on 100 to 120 V it gives 950 W. The switch takes 326 W for itself
first, and the rest is what the devices on its ports can share.

| Feed | Supply output | Arithmetic | PoE budget | Status |
|---|---|---|---|---|
| One supply, 100 to 120 V | 950 W | 950 − 326 | 624 W | read 2026-12-18 |
| Two supplies, 100 to 120 V | 2 × 950 W | 2 × 950 × 0.95 − 326 = 1,479 | 1,479 W | read 2026-12-18 |
| One supply, 200 to 240 V | 1,600 W | 1,600 − 326 | 1,274 W | quoted, not re-read |
| Two supplies, 200 to 240 V | 2 × 1,600 W | 2 × 1,600 × 0.95 − 326 = 2,714, capped at the port sum | 2,160 W | quoted, not re-read |

The 624 W and 1,479 W rows are Table 1-1 of Dell's Getting Started Guide,
which names no line voltage; the twin reads them as the 100 to 120 V rows
because 950 W is the low-line output. The 200 to 240 V rows, the supply
outputs and the power shelf rows (2,096 W, 2,160 W, 2,160 W) are in Dell's
Installation Guide, which returned 403 on 2026-12-18. They are carried from
the catalog spec and labelled "quoted, not re-read" in the code and on the
page.

- **Hero counter:** `reservedOverBudgetW`, which exists to be 0: the switch
  never reserves more than the budget. Beside it, `shortfallW`: what the
  plugged-in devices asked for past the budget.
- **The honest cost:** on one supply at 120 V, 10 of 32 devices power. With
  every port loaded on two supplies at 240 V, pulling one supply leaves
  1,274 W, and 27 ports go dark.

## Run

```
scripts/dev.sh DellPowerSwitchN2248PX    # backend :8150, frontend :5323
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build and unit tests: `cd frontend && npm run build && npm test`
- Trace: `GET /api/outlet`, with an `arithmetic` block (Dell's budget table,
  what each budget buys, the device estimates, maximum draw, the price).
- Other runs: `GET /api/scenarios` lists `lldp-negotiated` and
  `stays-on-120v`; `GET /api/outlet?scenario=<id>` plays one (404 for an
  unknown id), `#scenario=<id>` in the UI. The default trace is the same
  whether or not a scenario is ever asked for.
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step, and combine with a scenario as `#scenario=<id>&phase=<name>`.

## The trace

`off → boot → plug → second-supply → high-line → fill → supply-lost →
restored` (8 steps). The default run reserves by class: a class 4 camera
holds 30 W and a class 6 access point holds 60 W.

| Step | Budget | What happens |
|---|---|---|
| `boot` | 624 W | One supply on a 120 V outlet |
| `plug` | 624 W | 18 cameras and 14 access points ask for 1,380 W; 10 power, 22 wait |
| `second-supply` | 1,479 W | All 32 power |
| `high-line` | 2,160 W | The closet moves to 240 V; nothing else changes |
| `fill` | 2,160 W | 24 cameras and 24 access points reserve 2,160 W of 2,160 W |
| `supply-lost` | 1,274 W | 886 W must go; 27 ports (900 W) are turned off, 21 access points stay on 1,260 W |
| `restored` | 2,160 W | All 48 ports powered |

The tour's signature step is `outlet-sets-the-budget`, pinned to the
`high-line` trace step.

Scenarios:

- `lldp-negotiated` reserves what each device asks for over LLDP (camera
  20 W, access point 40 W). On 624 W, 17 of 32 power; a full switch reserves
  1,440 W, and a lost supply turns off 9 ports (180 W).
- `stays-on-120v` never moves the closet. With every port loaded the switch
  is 681 W short on 1,479 W: 25 ports are powered and 23 are dark. A lost
  supply leaves 624 W and 10 ports.

## Invariants (pytest)

- The budget on every step is the row of Dell's table for that feed, and
  the arithmetic (supply output × sharing factor − 326 W, capped at 2,160 W)
  reproduces every row to the watt (2,096.5 prints as 2,096).
- Reserved power never exceeds the budget; drawn power plus the switch's
  326 W fits the supplies.
- No port is powered past its type: 30 W on ports 1 to 24, 60 W on 25 to 48.
- Port states and the counters agree on every step, and the number of
  powered ports falls only on a step that sheds.
- Shedding after a supply loss and allocating afresh on the smaller budget
  keep the same ports.
- A scenario never changes the default trace; the engine and the budget
  module are pure.

## Sourced, quoted, estimated

**Read on 2026-12-18** (`sources.json`):

- Dell's N2200-ON *Warnings and Specifications* (rev A01): port counts and
  per-port watts, 326 W at 54 VDC without PoE, total PoE budget 2,160 W, two
  supply bays, one power shelf connector, three fans, 0 to 45 °C.
- Dell's N2200-ON *Getting Started Guide* (OS 6.6.1), Table 1-1: 624 W on
  one supply, "19x30W or 9x60W ports"; 1,479 W on two, "32x30W and 7x60W
  ports at full power". Its N2224PX-ON rows (712 W and 1,567 W, with a 238 W
  switch draw) fit the same 0.95 factor.
- Dell's N2200-ON spec sheet, from a reseller's copy: 2,486 W maximum,
  8,478 BTU/h, one 1600 W supply included, MPS-1S and MPS-3S shelves, cords.

**Quoted from the catalog spec, not re-read** (Dell's Installation Guide and
support pages returned 403): the 200 to 240 V rows (1,274 W and 2,160 W),
the power shelf rows, the 950 W and 1,600 W supply outputs, the 0.9 and
0.85 factors Dell states, and the price, CAD $7,959.00 on dell.com Canada
on 2026-12-17. The store pages tried on 2026-12-18 redirected to the store
home page.

**Estimates, the twin's own:** a camera that asks for 20 W and draws 14 W; an
access point that asks for 40 W and draws 32 W; access points at high
priority and cameras at low; ports 1 to 24 as the 30 W ports; the order in
which ports are powered (priority, then lowest port) and shed (lowest
priority first, highest port first). Dell's OS6 CLI guide, which would
settle the allocation mode and the shed order, was not read.

## Open questions

- **Dell's port counts are one fewer than the round sum.** 624 ÷ 30 is 20
  and 624 ÷ 60 is 10, and Dell prints 19 and 9. After 32 × 30 W on 1,479 W,
  519 W is left, which is 8 × 60 W, and Dell prints 7. A reserve of more
  than 39 W and at most 54 W held back from the budget reproduces all three.
  Dell does not state one. The twin keeps the round sum and shows Dell's
  counts beside it.
- **The sharing factor.** Dell states 0.9 for two supplies, which gives
  1,384 W. Its printed 1,479 W (and the N2224PX-ON's 1,567 W) fit 0.95.
- **Which supply the Getting Started Guide means.** Its table heading says
  "2x1050W" and its text names a 1050 W supply; its weight table and the
  spec sheet name a 1600 W one.
- **Maximum heat and maximum watts.** 2,486 W is 8,483 BTU/h; Dell prints
  8,478. Most of the PoE watts leave the closet in the cables, so the
  figure is not the closet's heat load either way.
- **Allocation mode and shed order in OS6**, to confirm against the CLI
  guide.

## Differences from the catalog spec

- The directory is `DellPowerSwitchN2248PX`, not `DellPowerSwitchN2200`: the
  twin is one model.
- The spec's port counts (20 and 10 on 624 W) are the round sum. Dell's own
  table, read today, prints 19 and 9. Both are shown.
- The trace has eight steps; `off`, `boot`, `fill` and `restored` were added
  so that each change has a before and an after.
- No power shelf run: all three shelf rows are quoted and unread, and they
  are served in the table only.
- `twinkit/poe.py` supplies the PoE classes and is unchanged.
