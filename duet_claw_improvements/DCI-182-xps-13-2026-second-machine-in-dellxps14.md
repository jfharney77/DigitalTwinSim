# DCI-182 Dell XPS 13 (2026, DX13260) as DellXPS14's second machine: a 52 Wh, 1 kg XPS from $749.99 whose streaming claim works out to about 3.06 W, 18 % more than the XPS 14's 2.59 W, and the twin has to say which part it can't explain

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

Add the **Dell XPS 13 (2026), model DX13260** to `DellXPS14` as a second
machine beside the XPS 14 (DA14260). The XPS 13 is on sale on dell.com
today and appears nowhere on either branch ("DX13260" and "XPS 13 (2026)"
match nothing; `PhysicsClient/backend/app/brandmap.py` only mentions that
an XPS 13 would come "later in the year").

The lesson is a battery ledger the reader can check by division. Dell's
own streaming claims give each machine's average draw:

| Machine | Battery | Dell's streaming claim | Average draw |
|---|---|---|---|
| XPS 13 (DX13260), Core 5 320, 2.5K LCD, 150 nits | 52 Wh | up to 17 h (Netflix) | **3.06 W** |
| XPS 14 (DA14260), Core Ultra 7 355, 2K LCD | 70 Wh | 27 h (Netflix, as the twin cites it) | **2.59 W** |

The smaller, cheaper machine draws about 18 % more per hour while
streaming, despite a smaller panel. At the XPS 14's draw its 52 Wh would
last about 20.1 h; at the XPS 13's draw the XPS 14's 70 Wh would last
about 22.9 h. The twin's job is to split that 0.47 W gap into the parts it
can source (panel size, brightness setting, battery) and the part it can't
(the processor), and to say so on screen, not to make up a cause.

## Facts read from Dell

- **dell.com US product page, XPS 13 (DX13260)** (stored copy retrieved
  2026-12-09): "Intel® Series 3 Core™ 5 Processor 320 (6-Core, 6MB Cache,
  up to 4.6GHz)", with configurations listing "Intel® Core™ Ultra 7 355,
  8 cores"; "Intel® Graphics"; 8 / 16 / 32 GB LPDDR5X "up to 7467 MT/s";
  256 GB to 1 TB M.2 2230 Gen4 SSD; "13.4", Touch, 2.5K (2560x1600),
  30-120Hz, 500 nits"; "3-Cell, 52Whr"; "2x Thunderbolt™ 4 (USB Type-C™)
  with DisplayPort 2.1 and Power Delivery (with Intel® Core™ Ultra
  processors)"; no card reader; 1 kg (2.2 lb); 12.7 × 296.9 × 200.66 mm;
  "Dell Price $749.99", students from $649; "Add to Cart" shown with a
  "Sold Out" / technical-issue notice. The page does not state the adapter
  wattage or the cooling.
- **Dell blog, "The New XPS 13: A Commitment Delivered"** (31 May 2026,
  modified 16 June 2026): "dual-fan thermal architecture"; "up to 17 hours
  of streaming battery life", tested on "Intel® Core 5 320 Processor,
  Intel Graphics, 2.5K LCD, 16GB and 512GB SSD" at "150 nits and wireless
  enabled"; display "adjusts automatically between 30Hz and 120Hz";
  "100% of the DCI-P3"; "Faster USB-C (3.2 Gen 2)" and Wi-Fi 7; launch
  prices $699, $599 for students; Core Ultra Series 3 models "later this
  summer".

## Conflicts to keep visible

- Ports: the blog says USB-C 3.2 Gen 2 for the launch (Core Series 3)
  models; the product page says Thunderbolt 4 "with Intel Core Ultra
  processors". Both can be true by processor; the twin should show ports
  per processor, not one list.
- Price: $699 at launch (blog), $749.99 on the product page today. Quote
  both with dates.
- The Core 5 320's core mix, power limits and whether it has the low-power
  island the XPS 14 twin's lesson rests on are **not on Dell's pages**.
  They must be read from Intel ARK before the engine uses them; until then
  the processor share of the gap is shown as "unexplained".
- The XPS 14's 27 h figure is quoted in `DellXPS14/README.md` with test
  conditions "Core Ultra 7 355, 2K LCD, 16 GB, 250 / 150 nits"; re-read
  the CES 2026 newsroom note to pin which brightness the 27 h used before
  the two draws are compared as like for like.

## Motivation

- `DellXPS14` teaches that the big cores sleep, with a 70 Wh battery. A
  second XPS that is cheaper, lighter and draws more while streaming is
  the natural test of that lesson: if the Core 5 320 lacks the island, the
  twin predicts this machine's gap; if it has one, the gap must be
  elsewhere.
- The XPS line came back in 2026 and the XPS 13 is the entry price of it.

## Current state

- `DellXPS14/backend/app/engine.py` (head `5a22ed8`): `BATTERY_WH_FULL =
  70.0`, `LIGHT_PACKAGE_CEILING_W = 5.0`, light and burst phases, eight
  steps from `lid` to `standby` with system watts 1.8 to 45.5 (all
  illustrative); `settle` streams at 3.4 W system (~18 h on 70 Wh in the
  twin's own table, below Dell's 27 h claim).
- `frontend/src/components/`: `BoardView`, `DayCounters`, `DayControls`.
- No second machine, no per-machine constants.

## Proposed design

- `DellXPS14/backend/app/machines.py`: `MACHINES = {"xps14": ..., "xps13":
  ...}` with battery Wh, panel size and resolution, refresh range, claimed
  streaming hours and their test conditions, ports per processor, price
  with date, and a `source` on every field. `simulate(machine="xps14")`
  keeps today's trace byte-identical.
- A **claim ledger** endpoint `/api/claims`: `draw_w = wh / hours` per
  machine, and a split of the difference into rows the twin can source
  (battery size changes hours, not draw; panel area 13.4 vs 14.5 inches;
  brightness setting) and one row, `processor_and_rest`, that is the
  remainder, labelled unexplained until Intel's figures are read.
- `DayCounters` gains a machine switch; the hero line reads "streams at
  about 3.06 W (Dell's claim, 52 Wh ÷ 17 h)" for the XPS 13.
- `catalog.py` gains an `xps13` option with the conflicts above as
  `limits` text.

## Implementation steps

1. Re-read the DX13260 US page and the owner's manual (adapter wattage,
   operating range, thermal notes) and Intel ARK for the Core 5 320 and
   Core Ultra 7 355; record each in `sources.json` with retrieval dates.
2. Write `machines.py` and `claims.py` with tests: draws 3.059 and 2.593 W
   to three places; ratio 1.18; the remainder row equals the total gap
   minus the sourced rows.
3. Add the machine parameter to `simulate()` with a test that the default
   trace and golden digest are unchanged; build the XPS 13 day only from
   sourced or labelled-illustrative watts.
4. Frontend switch, catalog option, README section "What the claims say".

## Acceptance criteria

- The XPS 14 trace and golden digest are unchanged.
- Every XPS 13 figure on screen carries a source or an "illustrative"
  label; no processor power figure appears until it is read from Intel.
- The claim ledger closes: sum of rows equals the draw difference.
- The port list differs by processor as the two Dell pages state.

## Effort estimate with reasoning

L (1 to 2 days). Reading three primary documents, a machine parameter
threaded through an engine that assumes one machine, a ledger with tests,
and frontend and catalog work.

## Risks

- Dell's two streaming claims may use different test conditions; if the
  XPS 14's 27 h used a different brightness the comparison weakens, and
  the panel must say so rather than drop it.
- The product page showed "Sold Out" with a technical-issue notice on
  2026-12-09; re-check before building.

## Status history

- 2026-12-10: Proposed (08:00 ET slot). Dell's US page and blog read from
  stored copies (retrieved 2026-12-09); draws computed from Dell's claims;
  the XPS 14 figure taken from the twin's README on `add-ai-factory-twins`.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
