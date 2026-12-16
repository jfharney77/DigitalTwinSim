# DellProRugged14 — hot-swap field-shift digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro
Rugged 14**: Dell's semi-rugged 14-inch laptop, MIL-STD-810H tested and rated
IP53, with a 400-nit or 1,100-nit display, optional 5G and GNSS, and **two
battery bays that each take a hot-swappable 3-cell 53.5 Wh pack**. Two
generations carry the name: the **RB14250** (2025, Intel Core Ultra Series 1,
DDR5 SODIMM) and the **PR514260 refresh** (October 2026, Intel Core Ultra
Series 3, LPCAMM2). The batteries and the swap are the same on both, so the
trace applies to both. The refresh is on sale: StorageReview reported it
available on Dell.com from early October 2026.

The one idea: **the machine never turns off.** Both bays feed one power bus,
and every load draws from the bus, never from a particular bay. So either pack
can be pulled and replaced while the other carries the whole load, and a shift
longer than any battery is run by swapping, with no shutdown and no charger.
The hero counter is `powerInterruptions`, which exists to be 0. It is not a
constant: the engine's pack ledger counts each time no seated pack could cover
the load, and `run_shift(with_spares=False)` runs the same shift
without the swaps to show the counter move.

The trace is not a power-on but a **field shift** of about eleven hours, and
its arithmetic is genuine even though its watts are illustrative: each step is
a stretch of time at a constant load, every watt-hour is subtracted from a
pack that is actually seated, and the total delivered (about 118 Wh) exceeds
the 107 Wh installed at the start.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PowerMapView,AnatomyPage,
           CatalogPage,UseCasePage,ShiftControls,ShiftCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8070 background, frontend :5243
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8070` (override with `API_TARGET`).
  Trace endpoint is `GET /api/shift` returning `ShiftResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (the shift), `#anatomy`, `#components`,
  `#usecases`, `#pool`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N`
  deep links.

Phase order: `seated → boot → work → handover → pull → insert → carry →
secondswap → end`.

| Step | Phase | What happens | Load W | Packs present | Fed from | Left / right bay at the end |
|---|---|---|---|---|---|---|
| 0 | seated | two charged packs, machine off | 0.2 | 2 | left | A 53.5 / B 53.5 |
| 1 | boot | boot, 25 s | 26 | 2 | left | A 53.3 / B 53.5 |
| 2 | work | 3 h in the cab | 8.5 | 2 | left | A 27.8 / B 53.5 |
| 3 | work | 80 min outdoors, 1,100 nits + 5G | 17 | 2 | left | A 5.2 / B 53.5 |
| 4 | handover | load moves to the right pack | 17 | 2 | right | A 5.2 / B 53.5 |
| 5 | pull | pack A pulled live (max dwell) | 17 | 1 | right | open / B 53.2 |
| 6 | insert | spare C seated; swaps = 1 | 17 | 2 | right | C 53.5 / B 53.1 |
| 7 | carry | 90 min outdoors | 17 | 2 | right | C 53.5 / B 27.6 |
| 8 | carry | 2 h 40 min in the cab | 8.5 | 2 | right | C 53.5 / B 4.9 |
| 9 | secondswap | load moves to C; pack B pulled live | 8.5 | 1 | left | C 53.3 / open |
| 10 | secondswap | spare D seated; swaps = 2 | 8.5 | 2 | left | C 53.3 / D 53.5 |
| 11 | end | 2.5 h in the cab; end of shift | 8.5 | 2 | left | C 32.0 / D 53.5 |

Delivered over the shift: 118.4 Wh, against 107 Wh installed at the start.
Without spares the same schedule leaves 11.4 Wh unserved in the last step.

Key invariants (enforced in `backend/tests/`):

- **The machine never turns off** (`test_the_machine_never_turns_off`):
  recounted from the trace, the energy each stretch needed was supplied in
  full by seated packs; `powerInterruptions` and `unservedWh` are 0 on every
  step.
- **Without spares the same shift loses power**
  (`test_without_spares_the_same_shift_loses_power`): the counterfactual run
  ends with `powerInterruptions >= 1`, load unserved, and no more than 107 Wh
  delivered. This is what makes the claim falsifiable.
- **A seated pack is supplying on every step**, and **nothing is ever drawn
  from an open bay** (each bay is open for exactly one stretch, and supplies
  0 Wh in it).
- **The per-pack ledger closes**: for packs A, B, C and D, a full 53.5 Wh less
  everything drawn while seated equals the charge last seen; the sum equals
  the integral of load.
- **The shift delivers more than two packs hold**, and every watt-hour past
  107 came from a seated spare.
- **Only a pack that is not supplying is ever pulled**, and it is the low one;
  the load moves before the pack is empty (`handover`).
- `batteriesPresent` goes 2, 1, 2, 1, 2; `swapsCompleted` counts up by one at
  each insert; the pack letter in each bay changes across its swap.
- **The open-bay window is the honest cost**: the first live pull holds the
  unique maximum `cycleCost`; one pack is the only source; and how long it
  could carry the load alone (Wh ÷ W) is halved by the 1,100-nit panel and the
  5G uplink compared with the cab.
- The lit bay is the supplying bay; the charger (`dc-in`) is never lit; latches
  light exactly on the steps where their bay's contents change.
- Geometry (`tests/test_anatomy.py`): two identical bays on one row; **one bus
  spans both bays and every load**; **every load sits above the bus and every
  source below it**, so no load touches a bay; the selector sits between the
  bays; each bay has its own latch; the bays are the biggest things drawn.
- Tour: the signature step `swapped-without-stopping` is pinned to the trace
  step labelled "Left pack pulled — one pack carries everything".

## Sourced, illustrative, unpublished

**Sourced** (URLs in the anatomy `sources`; the first group opened on 2026-11-06,
Dell's owner's manual pages, Notebookcheck and StorageReview for the sibling
read through a summarising fetch on 2026-12-11):

- Both generations: up to two hot-swappable 3-cell 53.5 Wh packs; IP53;
  MIL-STD-810H; 36 in (0.91 m) drops; -29 to 63 C operating; 33.6 mm thick
  (StorageReview review and news, Notebookcheck).
- RB14250 (2025): Core Ultra 5 125U / 135U, Ultra 7 165U; DDR5-5600 SODIMM up
  to 64 GB; 14 in 1920 x 1080 at 400 nits or 1,100 nits with touch; from
  2.04 kg (StorageReview review). Snapdragon X62 5G option, u-blox NEO-M9N GPS
  option, the second 53.5 Wh pack as an option in place of a bay cover,
  ExpressCharge and long-life-cycle packs (Dell's RB14250 configurator).
- PR514260 (October 2026 refresh): Core Ultra 5 335 / 336H, Ultra 7 366H;
  LPCAMM2 16 / 32 / 64 GB to 8,533 MT/s; 16:10 1920 x 1200 at 400 nits or
  1,100 nits with or without touch; Snapdragon X72 5G option; discrete GNSS
  option (StorageReview names Airoha); Wi-Fi 7; RTX Pro 500 option with the
  366H only; from 2.13 kg; on Dell.com from early October 2026 (StorageReview
  news, Notebookcheck).

- Both owner's manuals (2026-12-11): 3-cell 53.5 Wh, 11.4 V, at most 0.265 kg;
  discharge -20 to 70 °C; charging 0 to 50 °C. Panel power at most 2.5 W (400
  nits) and 5.95 W (1,100 nits) on the RB14250; 7.5 W on the RA13250's
  1,400-nit panel. RA13250: two swappable batteries, -29 to 63 °C, from 2.40 kg.
- The RA13250's "airbay cover options" battery line is from Dell's New Zealand
  configurator as the catalog item recorded it; the page was not re-read, and
  the owner's manual pages read do not mention a cover.

**Illustrative** (the twin's own numbers): every watt (0.2, 26, 8.5 and 17 W
and their split into computing, panel and radio), every duration, the
eleven-hour shift, the 10% handover threshold, and all runtimes derived from
them. **No Dell battery-life figure is quoted anywhere**, because none could be
confirmed from a source that was opened. The three use cases are
representative, not reported customers.

**Unpublished, and the twin's reading:**

- How two seated packs share the load. The twin models one pack supplying at
  a time, with the embedded controller moving the load to the other at about
  10% charge, make-before-break. The sources opened say the packs are hot
  swappable and do not say how. If the real machine drains both together, the
  ledger totals still hold but the advice on when to swap changes. The copy
  says "the twin's reading" wherever this appears, and tests pin that label.
- That a discharging pack may be pulled while the other holds the bus is
  taken from the reviews' statement that packs can be swapped while the laptop
  runs; any minimum-charge condition Dell places on a swap is not known.
- The charge lights are described by StorageReview as LED charging indicators
  on the packs; what exactly they show is not specified.

**Leads not opened (unverified, not used for any figure):**

- Dell's owner's manual for the RB14250 (the hot-swap section; the guessed
  URL returned 404 and the manuals page did not load as text).
- Dell's support video "How to Replace the Battery on Dell Pro Rugged 14
  RB14250".
- An "up to 19 hours" runtime figure and a "21.5 hours" third-party test that
  appeared only in search snippets (a product mirror page and
  ruggedbooks.com). Neither page was opened, so neither number is used.
- Dell's product page for the PR514260 refresh.
- A Canaltech article that gives IP65 for the Pro Rugged 14, contradicting
  the IP53 stated by StorageReview, Notebookcheck and the reseller listing.
  The twin uses IP53.

## Other builds, the watts on the map, and the cold

**The watts on the map.** On the shift page the map draws the load split
(computing, panel, radios) above the bus, the lit links and bus as thick as
the watts, an "alone for" dial on the feeding bay (outlined while the other bay
is open: 3.1 h at 17 W against 6.3 h at 8.5 W), and a strip of delivered energy
by pack against the 107 Wh installed, passed 70 minutes into step 11. The
arithmetic is `frontend/src/powerGlyphs.ts` (`npm test`).

**Other builds** (`GET /api/shift?model=ra13250|pr713260&second_bay=airbay`,
`#build=ra13250-airbay`). The same schedule on the Pro Rugged 13 and the Rugged
13 Extreme. With one pack and a blank cover the machine loses power once: Rugged
14 at 16,721 s of the trace (64.90 Wh unserved), Rugged 13 at 16,876 s
(62.90 Wh). With two packs and two spares it never does.

The Rugged 13's outdoor panel figure is Dell's 7.5 W maximum, so both machines
draw 17 W outdoors. That is an artefact worth knowing: this twin's illustrative
7.5 W for the Rugged 14 is above Dell's published 5.95 W maximum for its
1,100-nit panel. On Dell's figures alone the 13's panel draws 1.55 W more.

**The cold shift** (`GET /api/coldshift?spare=pocket|vehicle20|vehicle90`,
`#scenario=cold-shift`; tables at `GET /api/coldtables`). The same schedule at
-29 °C through the pack model in `twinkit/battery/cold.py`; derivations,
assumptions and results are in [`spec_cold.md`](spec_cold.md). Every cell
constant is an estimate. Dell rates the pack to discharge only down to -20 °C.

## The spare pool (TI-023)

`GET /api/pool` (or `POST` with the same inputs, which is what the hosted site
runs in the browser), page `#pool`, model in `backend/app/pool.py`. A week of
several laptops working several shifts: every pulled pack queues for a charger
bay, charges, and goes back on the shelf. It takes the trace's stretches and
handover rule; with fresh packs it pulls at 10% where the trace pulls at 9.6%
and 9.2% (the trace checks at the end of a stretch).

The default crew (3 laptops, 3 shifts, 1 bay, 10 packs) finds the shelf empty
13 h after the first shift starts and has a laptop dark on day two. The crew
uses 771 Wh a day and one bay delivers 630 Wh. At Dell's two-hour charge one
bay carries 2.45 such laptops.

- **Dell:** 53.5 Wh; express charging about two hours (owner's manual, read
  2026-12-12); a Mobile Battery Charger exists for this laptop.
- **Search excerpt only:** the charger has two slots that charge one after the
  other, so the planner counts it as one bay. Its guide answered 403.
- **Estimates:** constant power to 80% then a linear taper to a fifth of it.
- **Illustrative:** the watts and shift, hence laptops per bay. Watts are inputs.
- **Assumed:** laptops start together; three shifts are 8 h each (three traced
  11 h shifts do not fit in a day); indoor charging; no wear model.

Cross-references: `DellXPS14/` (a day on one fixed battery; this twin is what
changes when the battery can be replaced mid-day), `DellAlienware/` (the
plugged-in power path and its energy identity) and `PhysicsClient/` (battery
arithmetic as a simulator).

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `latitude-rugged-2016`: Dell's rugged line on a show table in 2016, eight years before the Pro Rugged 14 and not that laptop: Latitude 12 Rugged Tablets in front (named on the sign), a rugged Latitude laptop behind, and two removable battery packs lying loose on the table. Credit: MarkScottAustinTX · CC BY-SA 2.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_Latitude_rugged_on_a_Dell_EMC_World_%281%29.jpg).
