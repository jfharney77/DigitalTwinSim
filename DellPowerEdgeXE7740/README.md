# DellPowerEdgeXE7740: one box, eight 600 W cards or sixteen 75 W ones

A narrated twin of the **Dell PowerEdge XE7740**, an air-cooled 4U server with
two Intel Xeon 6 processors and a sixteen-slot PCIe accelerator cage. Dell
offers the cage two ways: eight double-wide cards of up to 600 W each, or
sixteen single-wide cards of up to 75 W each. It is the PCIe-card counterpart
to the `DellPowerEdgeXE9680` twin's SXM baseboard. Spec:
`duet_claw_improvements/DCI-037-*.md`.

The one idea: **the same chassis spans a four-to-one range of accelerator
power, and the slot choice, not the GPU model, decides the power-supply, fan
and inlet-air story.** The trace walks a budget through both populations and
meets each with the same three events: power on and full load at 230 V, the
line dropping to 208 V (300 W less from every supply, no failure), and one
GPU-zone supply failing. With eight double-wide cards that failure leaves the
GPU zone 2,360 W short of riding through the loss of a grid; with sixteen
single-wide cards the same chassis, supplies, voltage and failure leave
1,240 W to spare.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,viz,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,PopulationSwitch,
           AnatomyPage,CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `scripts/dev.sh DellPowerEdgeXE7740` (backend :8121, frontend :5294).
- Tests: `python3 -m pytest -q -p no:cacheprovider DellPowerEdgeXE7740` from the repo root.
- Build: `cd frontend && npm run build`. Browser: `scripts/smoke.sh DellPowerEdgeXE7740`.
- Endpoints: `GET /api/poweron` (the trace, `viz`, the intro), `/api/anatomy`
  (the map, with both card populations as data in `populations`),
  `/api/catalog`, `/api/usecases`, `/api/tour`. Every one takes `?level=1..5`.
- Pages: `/` (budget walk), `#anatomy` (with the population switch),
  `#anatomy/wiring` (the wiring view), `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>`
  and `#step=N` deep links.

Phases, one step each: `empty → populate → poweron → load → derate →
psufail → swap → reload → rederate → refail`.

## The model

```
accel_w     = cards × card_w               card_w ≤ 600 (DW, 8 cards) or ≤ 75 (SW, 16 cards)
psu_w       = 3200 if 220 < V ≤ 240, 2900 if 200 ≤ V ≤ 220   (Dell's rating rule)
zone_load   = accel_w + 2160 (12 GPU fans) + 200 (baseboard) + 1000 (8 NICs)
guaranteed  = A/B Grid:      min(live on grid A, live on grid B) × psu_w
              PSU Redundant: (live − 1) × psu_w
              Not Redundant: live × psu_w
headroom    = guaranteed − zone_load       (GPU zone, supplies 3 to 8)
```

The default policy is A/B Grid, Dell's N+N (3+3 in the GPU zone). Worked by
hand: 8 × 600 + 3,360 = 8,160 W; 3 × 3,200 = 9,600 W, headroom 1,440 W; at
208 V 3 × 2,900 = 8,700 W, headroom 540 W; one supply lost leaves the smaller
grid 2 × 2,900 = 5,800 W, headroom −2,360 W. The sixteen-card zone is
1,200 + 3,360 = 4,560 W: headroom 5,040, 4,140 and 1,240 W at the same three
points.

What the model does not capture: real draw (every figure is a nameplate
budget, and Dell's iDRAC formula is not published), how far Dell's GPU power
brake throttles, the CPU zone's DIMMs, drives, mid-tray fans and boards (no
Dell figure, so the CPU zone counts only the processors' TDP and is not
totalled), and any change in fan power between populations (Dell gives one
fan figure).

## Wiring: which cards are neighbours

`backend/app/topology.py` (pure) holds Dell's slot-to-processor table: GPU
slots 21 to 28 and rear slots 6 to 9 on processor 0, GPU slots 29 to 36 and
rear slots 1 to 4 on processor 1, OCP (5) and BOSS-N1 (41) on processor 0.
The Wiring button on `#anatomy` tints the slots by processor, draws one trunk
per processor and the link between them, lights the path of two picked cards
and places a 2, 4 or 8 card job.

| Cage | Pairs on one processor | Pairs split |
|---|---|---|
| 8 double-wide | 12 | 16 |
| 16 single-wide | 56 | 64 |
| Slots 21, 23, 25, 27 | 6 | 0 |

In a full cage a job of up to four double-wide or eight single-wide cards
never has to cross. A part-filled cage follows Dell's install order instead,
which can split a small build: two double-wide cards without a four-way
bridge go in slots 27 and 29, one on each processor.

The counts are of attachment, not of measured paths. Dell's manual shows
upstream connectors for four PCIe switches; no Dell slot-to-switch table has
been read. A StorageReview article reports one,
<https://www.storagereview.com/review/dell-poweredge-xe7740-inside-the-architecture-of-enterprise-ai-inference>
(read 2026-12-12, unconfirmed here), so no switch is drawn. NVLink bridges are not drawn and no bandwidth is quoted.

## Invariants (enforced in `backend/tests/`)

- Accelerator power never exceeds the population's cap: `≤ 8 × 600` with
  double-wide cards, `≤ 16 × 75` with single-wide ones, and `budget()`
  refuses a card count or per-card wattage over Dell's limit.
- The supply rating follows Dell's voltage rule exactly, and is refused
  outside both ranges.
- The derating step costs exactly 300 W per live supply (2,400 W across
  eight, 9.4% of installed capacity).
- The double-wide accelerator cap (4,800 W) is four times the single-wide
  cap (1,200 W).
- Headroom never rises when another supply fails, under every policy.
- The GPU-zone ledger closes on every step: cards + fans + baseboard + NICs
  = zone budget; the other components are Dell's three figures.
- Both populations meet the same three events, and the same failure ends
  grid redundancy for the double-wide population only.
- The inlet-air limit follows what is fitted (35 C empty or with L4, 30 C
  with H200 NVL), the server is dark while cards are fitted, and the refit
  is the longest step.
- Each step lights only regions of its own population; supplies are zoned
  two and six.
- The anatomy serves both populations as data; switching changes the cage
  and nothing else; slot ids follow Dell's numbering 21 to 36; a double-wide
  card covers its odd slot and the next; no regions overlap; no photographs.
- Determinism, engine purity (AST-checked) and the shared trace invariants
  (`twinkit.testing`).

## Tour

Nine beats on the sixteen-card map (its region ids are a superset of the
eight-card map's). The signature step is **`same-box-a-quarter-of-the-watts`**,
pinned to the `swap` trace step. The beat before it, `one-supply-fails`,
asks what happens to the accelerator budget when eight 600 W cards are
swapped for sixteen 75 W ones; the answer is the signature step's claim.
Scripts and the question are authored at levels 1, 3 and 5.

## Sourced, illustrative, unpublished

**Sourced** (Dell; read 2026-12-05):

- Product page, <https://www.dell.com/en-us/shop/ipovw/poweredge-xe7740>:
  two Xeon 6 processors up to 86 cores, RDIMM 4 TB, 8 × E3.S Gen5 NVMe up to
  122.88 TB, 3200 W Titanium supplies, twelve front fans and four mid-tray
  dual-fan modules, 174.30 × 482.00 × 899.56 mm, 71.35 kg, Contact Sales (no
  price).
- Installation and Service Manual,
  <https://www.dell.com/support/manuals/en-us/poweredge-xe7740/pexe7740_ism_pub>,
  sections listed in `backend/app/anatomy.py`: eight supplies in two zones
  (PSU 1 and 2 CPU zone, 3 to 8 GPU zone), N+N per zone, at least one supply
  per zone for standby; 3200 W on 220.1 to 240 V, 2900 W on 200 to 220 V;
  the redundancy policies and the GPU power brake; "Total Power Consumption -
  Other Components" (GPU fans 12, 2160; baseboard 1, 200; NIC 8, 1000; the
  table prints no unit, read as watts); slots 21 to 36, odd ones DW/SW and
  even ones SW, 21 to 28 on processor 0 and 29 to 36 on processor 1, 75 W
  each; the six accelerators (H100 NVL, H200 NVL, L40S, RTX Pro 6000,
  Gaudi 3, L4); the thermal table (H200 NVL 30 C, L4 and Gaudi 3 35 C;
  Xeon 6787P 86 cores 350 W).

**Illustrative** (marked in the UI): which supply bays sit on grid A and
grid B (Dell gives three and three, not the bays); the two line voltages,
230 V and 208 V, chosen inside Dell's two ranges; the budget arithmetic
itself; the stylized map geometry; use-case memory and processor choices.

**Unpublished** (shown as unknown or left out, never estimated): iDRAC's
budget formula, the GPU power brake's depth, which slot sits behind which
PCIe switch, how NVLink-bridged cards communicate in this chassis, system maximum power, and power figures for the
CPU zone other than the processors.

**Disagreements settled.** Maximum memory: the May 2025 spec sheet says
3 TB (4 TB with future 128 GB DIMMs) and "unregistered ECC DDR5 DIMMs only";
the product page (refreshed 2026-12-02) says "RDIMM 4 TB" and the manual's
thermal table lists 128 GB RDIMM 6400 modules, so the twin uses 4 TB RDIMM. Supply count and redundancy:
the manual's PSU specifications give eight supplies and N+N per zone. The
manual page's "AMD-9000series" keyword is ignored; every source text says
Intel. The spec sheet,
<https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe7740-spec-sheet.pdf>,
returned HTTP 403 to this agent; its figures here are the ones the spec
author recorded in DCI-037 and agree with the product page and manual.
