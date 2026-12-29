# DCI-107 PowerEdge XR7620 in PhysicsXR: the short-depth edge box that runs at 55 °C until you add a full-length GPU, and then the card, not the processor, sets the ceiling

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-08

## Summary

PhysicsXR models the PowerEdge XR8000 (sleds) and XR4000 (stackable), with
at most two single-width accelerators. The PowerEdge XR7620 is Dell's
short-depth 2U edge server with two Xeon sockets and room for two
double-width GPUs of 300 W or more. Dell's own thermal restriction matrix for
it tells a clean story: without full-length cards the box is rated for the
Edge2 class, −5 to 55 °C; add a pair of full-length GPUs and the build's
ceiling falls to 45 °C (A100, A30, A800, Intel's 300 W card) or 40 °C
(L40S), because the card, not the processor, is now the hottest-limited
part. Altitude then takes more off, at a rate that depends on the class. This
item adds the XR7620 as a third platform in PhysicsXR with its sourced rule
table, and a lesson that asks which part of a build sets its ambient ceiling
at a given site.

## Motivation

- Edge buyers ask "can it run in this cabinet?" and the answer is a rule
  table, not a datasheet line. The datasheet says 23 to 131 °F; the matrix
  says that is true only for some builds.
- The binding part moves: CPU at A3 and A4 (processors under 185 W at 40 °C,
  at most 120 W at 45 °C), the GPU once full-length cards are in, and even a
  70 °C-rated QSFP optic (50 °C ceiling) or a U.2 NVMe drive (40 °C) in a
  build that has no GPU. PhysicsXR's engine already computes temperatures
  from physics; this twin shows where Dell's published support line sits
  against them.
- No twin on either branch models the XR7620. It appears only as an example
  endpoint in `DellNativeEdge/backend/app/catalog.py`.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsXR/backend/app/models.py`: `ServerConfig.platform` is `"xr8000"` or
  `"xr4000"`; `accels_single_wide` 0 to 2; `cpu_tdp_w` from
  `PLATFORM_TDP_TIERS`; `thermal_config` standard or extended; PSUs from
  `PSU_CAPACITIES`.
- `PhysicsXR/backend/app/engine.py`: air mass flow with an altitude density
  term (`altitude_density_per_km`), filter fouling, CPU, accelerator and
  drive temperatures, a single-phase feed with brown-out ride-through.
- Presets: `cell-site`, `factory-floor`, `vehicle`, `hdd-mistake`,
  `extended`. None has a double-width card.
- `DellPowerEdgeR6725/backend/app/matrix.py` is the repo's model for a
  transcribed Dell restriction matrix (data plus one pure `verdict()`).
  DCI-110 proposes lifting it into `twinkit`; this item should use that if it
  lands first.

## Sources (read 2026-12-08)

- Dell US product page, PowerEdge XR7620 Edge Server (stored copy; page
  metadata "Last Refreshed on: 11/26/2026", retrieved 2026-11-30). Read:
  2U, two 4th Gen Xeon Scalable processors up to 32 cores, C741 chipset,
  16 DDR5 RDIMM slots up to 1 TB at 4800 MT/s, "Up to 4 x 150 W (Single
  Width ...) GPU or up to 2 x 300 W (Double Width Full Height/Full Length)",
  up to 8 E3.S NVMe or 4 × 2.5-inch drives, PSUs of 1800 W Titanium, 1400 W
  Platinum, 1100 W Titanium and 1100 W −48 to −60 VDC, operating 23 to
  131 °F, optional bezel with dust filter (dust sensor only on
  front-accessed systems), six cold-swap fans, height 86.8 mm, depth
  448.8 mm rear-accessed and 572 mm front-accessed with bezel, up to
  21.16 kg. No price; Contact Sales.
- *PowerEdge XR7620 Technical Guide*, Rev. A03, December 2024 (Dell
  Technologies asset), read in full in two parts (characters 0 to 100,000
  and 100,000 to 120,000):
  - Environmental classes: ASHRAE A2 10 to 35 °C, A3 5 to 40 °C, A4 5 to
    45 °C, Edge1 (50 °C) and Edge2 (55 °C) at −5 to 55 °C. Above 900 m the
    maximum falls 1 °C per 300 m (A2), 175 m (A3), 125 m (A4) and 80 m
    (Edge). No cold start below 5 °C. Maximum altitude 3,048 m.
  - Table 48: A3 (40 °C) needs processors under 185 W; A4 (45 °C) at most
    120 W.
  - Table 51 (no full-length cards, front-accessed): A2 and L4 up to 45 °C;
    E3.S up to 45 °C; 2.5-inch U.2 NVMe up to 40 °C (Hynix PE8010 35 °C);
    Micron 7400 960 GB up to 50 °C, 480 GB up to 55 °C; QSFP optics rated
    70 °C up to 50 °C, rated 85 °C up to 55 °C; SFP up to 55 °C.
  - Table 54 (full-length cards, front-accessed): A100 80G, A30, A800 and
    Intel 300 W card up to 45 °C; L40S (350 W) up to 40 °C; A2 and L4 only
    up to 35 °C with processors at most 185 W.
  - Tables 49 and 55: processor rows by class; the Xeon Gold 6526Y (195 W)
    not supported at Edge1, the 6448Y (225 W) supported only at A2 in the
    rear-accessed table. The front-accessed table's column alignment did
    not survive text extraction and must be re-read from the PDF.
  - Table 20: A2 and L4 (60 W, 70 W, up to five), A30 (165 W), A100 and
    A800 (300 W), L40S (350 W), two at most of the double-width cards.
    "GPU power cables have a maximum capacity of 350 W"; each 300 W GPU
    needs one additional power cable.
  - N+1 fan redundancy with six fans; low-line (100 to 120 V) operation
    derates the 1100 W and 1400 W PSUs to 1050 W.
  - Processor TDP: 225 W maximum for 4th Gen and 195 W for 5th Gen.

Three disagreements to record, not resolve: Table 48's A4 processor limit
(at most 120 W) against Table 49's processor rows (125 W and 165 W parts on
the standard heat sink through Edge2), and two between the page and the
guide: the product page names only 4th
Gen processors while the guide covers 5th Gen; the product page's "2 x
300 W" double-width line omits the 350 W L40S that the guide's Table 20
lists.

## Proposed design

### Data

- `platform = "xr7620"` with its own `PLATFORM_TDP_TIERS` row (the guide's
  Table 3 values only), `access = "front" | "rear"`, `accels_double_wide`
  0 to 2 with a card model from the guide's Table 20
  (`a30`, `a100`, `a800`, `l40s`, `intel-300`), and optics `qsfp70 |
  qsfp85 | sfp`.
- `xr7620_rules.py`: the matrix cells above as data, each with its table
  number, and `ceiling_c(cfg) -> (limit_c, binding_part, table)`: the class
  ceiling for the build is the minimum over the parts' ceilings, then the
  class's altitude slope applied above 900 m. Where the guide gives no
  altitude rule for a component ceiling, the slope of the class the ceiling
  falls in (A2 for 35, A3 for 40, A4 for 45, Edge above) is applied and the
  log says so.

### Worked rule table (sea level and 1,500 m)

| Build | Binding part | Ceiling at ≤ 900 m | At 1,500 m |
|---|---|---|---|
| 2 × Silver 4509Y (125 W), E3.S, QSFP 85 °C, no GPU | E3.S drives (Table 51) | 45 °C | 45 − 600/125 = 40.2 °C |
| 2 × Silver 4509Y, Micron 7400 480 GB, SFP, no GPU | none below Edge2 | 55 °C | 55 − 600/80 = 47.5 °C |
| same, QSFP rated 70 °C | optics (Table 51) | 50 °C | 50 − 600/80 = 42.5 °C |
| 2 × A100 80G full-length | GPU (Table 54) | 45 °C | 40.2 °C |
| 2 × L40S | GPU (Table 54) | 40 °C | 40 − 600/175 = 36.6 °C |
| 2 × L4 with full-length cards present | L4 (Table 54) | 35 °C, CPU ≤ 185 W | 35 − 600/300 = 33.0 °C |

The 1,500 m column applies the class slopes to component ceilings, which is
the assumption flagged above. The no-GPU rows follow Table 49, which lists the
4509Y with the standard heat sink through Edge2; Table 48 as extracted would
hold any processor over 120 W to 40 °C. That is a third disagreement, and the
PDF re-read decides which rows survive.

### Physics

The engine keeps computing temperatures. Two additions: double-width cards
as a third heat source in the rear zone, preheated by the processors' exhaust
(the guide's front-to-back airflow), and the PSU low-line derate to 1050 W.
The lesson compares the engine's GPU temperature against the card's rated
limit (from the card's own datasheet, cited) at the matrix ceiling, to show
the margin Dell kept, without claiming that the matrix was derived that way.

### Lesson and presets

- Presets: `xr7620-video` (2 × A30, front-accessed, QSFP 85 °C),
  `xr7620-l40s` (2 × L40S), `xr7620-no-gpu` (E3.S, two 165 W CPUs).
- Guided scenario "Who sets the ceiling?": raise the inlet from 35 to
  55 °C on each preset and watch the binding part change; then set the
  altitude to 1,500 m.

## Implementation steps

1. Re-read Tables 49 and 55 from the PDF itself (not extracted text) for the
   processor columns, and the card datasheets for each GPU's rated limit.
2. Write `xr7620_rules.py` with every cell and table number, and
   `test_xr7620_rules.py` pinning the worked table above.
3. Add the platform, card and optics fields to `models.py`, the validation
   rules (two double-width cards at most, a 350 W cable limit, Table 20's
   counts) and the `ceiling_c` read-out in `Summary`.
4. Add the third heat source and low-line derate to `engine.py`, with the
   power-balance invariant extended.
5. Presets, the guided scenario and `ThermalChassisView` regions for the
   GPU bays.
6. `anatomy.py` sources with the two disagreements recorded; README.

## Acceptance criteria

- `ceiling_c` returns the six rows of the worked table, with binding part
  and table number.
- Every existing PhysicsXR trace and golden digest is unchanged.
- The validation rejects a third double-width card and an L40S with
  processors over the Table 54 limits.
- The guided scenario's log names the binding part at each step.

## Effort estimate with reasoning

L (1 to 2 days): a full rule table to transcribe and verify from the PDF, a
new heat source in an existing engine with its invariants, three presets, a
scenario and anatomy regions. The physics is incremental; the care is in the
transcription.

## Risks

- Text extraction scrambled Table 49's columns; transcribing from it would
  put wrong cells in the twin. Step 1 is not optional.
- Applying class altitude slopes to component ceilings is an assumption;
  the guide's footnotes may say otherwise. Keep the assumption visible.
- The product page and guide disagree on processor generations and the
  350 W card; the twin must cite which it follows.

## Status history

- 2026-12-08: Proposed. "XR7620" appears on neither branch except as an
  example endpoint in `DellNativeEdge`; confirmed on dell.com (US product
  page, stored copy refreshed 11/26/2026) and the technical guide Rev. A03,
  read in full; Table 49's columns are marked to re-read from the PDF.
- 2026-12-08: Approved. John wrote "Approve DCI-106, 107 108 109 110" in
  the channel at 23:31 UTC; moved to P1 at the top of the build list.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing xr7620_rules.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **In progress.** No change in the 2026-12-26 build. Still missing: re-reading Dell's XR7620 technical guide, which still refuses access. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Dell's XR7620 Installation and Service Manual
  opened in a browser, and its thermal restriction tables were read as drawn.
  `PhysicsXR/backend/app/xr7620_rules.py` now carries them with no caveat about
  ambiguous cells, and the rear-accessed chassis with full-length cards has its
  own table: a 40 °C ceiling where the twin had none.
