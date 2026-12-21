# DellProPrecision9T2 — a Xeon tower whose option list is the evidence

Same architecture as the other twins in this repo, applied to the **Dell Pro
Precision 9 T2** (model PW9T2260): Dell's single-socket Intel Xeon tower
workstation. One Xeon 600-series processor (150 to 250 W on Dell's list),
DDR5 registered ECC memory in listed configurations up to 4 × 256 GB, five
PCIe slots, and a power supply chosen on the order form: 500 W, 750 W (the
default) or 1,500 W. Built for catalog spec DCI-377.

Status, read on 2026-12-18: on sale. Dell's US and Canadian product pages
both show a price with Buy Now and Add to Cart (US: $4,124.00 for the
starting configuration). Both pages also showed "This action is not currently
available due to a technical issue" under the buttons that day.

The one idea: **Dell's option list is evidence for a power limit.** The
graphics list names every single card, pair and triple Dell will build. The
RTX PRO 6000 Blackwell is printed as (600W) and offered once. It is never
offered twice. The pair on the list is the Max-Q version, printed as (300W).
The sum shows a reason the supply would give:

    Xeon 658X + 2 × 600 W          = 250 + 1,200       = 1,450 W   50 W of the 1,500 W supply left for everything else
    ... + 140 W for the rest (est.) = 250 + 1,200 + 140 = 1,590 W   90 W over
    Xeon 658X + 2 × 300 W + 140     = 250 +   600 + 140 =   990 W   66% of the supply
    Xeon 658X + 1 × 600 W + 140     = 250 +   600 + 140 =   990 W   the same sum

The trace keeps two ledgers against one rating on every step. The running
ledger is what the machine draws (`dcWatts = cpuWatts + cardAWatts +
cardBWatts + restWatts`), and its `overBudgetWatts` is constrained to zero.
The paper ledger is the build being weighed at its listed watts plus the
allowance (`paperDcWatts`); it passes the rating on exactly one step, for the
one build missing from Dell's list.

What the twin does not claim: Dell does not state why the pair is missing.
The sum shows the supply is enough to explain it. Slot spacing, cabling and
airflow could each rule it out as well, and none of them is modelled.

## How it differs from the two nearest twins

- `DellProMaxTowerT2/` (signature `the-budget-holds`) sizes **one card against
  four supplies** and follows the supply's efficiency from the wall. Its
  question is which supply a card needs.
- `DellProMaxSlim/` (signature `three-ceilings`) shows a 360 W supply that is
  not the first limit: the slot, the cooler and one 12 V rail bind before it.
- This twin holds the supply fixed at the largest Dell sells and reads the
  **multi-card menu** against it: which cards come in pairs and triples, and
  what the list leaves out. It has two card positions, a paper ledger beside
  the running one, a check of all twenty listed options, and no wall-side or
  efficiency figures, because none were on the pages read.

```
backend/   app/{models,budget,engine,anatomy,catalog,usecases,viz,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level,paper}.ts, App.tsx, components/{TowerView,PaperSum,WhyBars,
           MenuTable,BudgetCounters,BudgetControls,AnatomyPage,CatalogPage,UseCasePage,LevelControl}.tsx
           test/paper.test.ts
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8151 background, frontend :5324
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && .venv/bin/python -m pytest -q`
- Frontend: `cd frontend && npm run build`, and `npm test` for the bar
  arithmetic (`src/paper.ts`, node --test).
- Trace endpoint: `GET /api/budget` returning `BudgetResponse`: `trace`,
  `why` (five builds), `menu` (Dell's twenty options, then the unlisted
  pair), `secondCard` (the unlisted pair beside each processor) and
  `restAllowanceWatts`. Pages: `/` (trace), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` / `#step=N`.

Phases: `off → idle → render → ask → second-600 → dual-max-q → pair-idle →
pair-render → done`.

`app/budget.py` is the spec's pure module: `PROCESSORS`, `CARDS`, `SUPPLIES`
(each figure with the page it was read on), `build_watts`, `fits(total,
supply, max_load=1.0)`, `smallest_supply`, `rest_room`, `menu_check()`,
`unlisted_check()`, `why_rows()` and `second_card_by_processor()`.

## Invariants (enforced in `backend/tests/`)

- **The five sums**: 1,590 / 990 / 990 / 825 / 340 W, each written out in the
  test as plain arithmetic on the listed watts (`test_budget.py`).
- **The running machine never passes its supply**: `overBudgetWatts` is zero
  on every step, by model constraint and by test, and the same ledger
  returns 90 W for two 600 W cards and 240 W for one on the 750 W supply.
- **Both ledgers close** on every step, and the rating is 1,500 W throughout.
- **The refused step** shows 1,590 W against the 1,500 W line, 90 W over, at
  every reading level, with the 1,450 W and 50 W that hold without the
  estimate.
- **Only the unlisted build passes the rating, and only on paper**; the
  machine is unchanged on the two steps where the buyer weighs.
- **The two renders draw the same 990 W**, 66% of the rating, 510 W spare.
- **`menu_check()` returns a supply for every one of the twenty listed
  options**, with every processor; the largest listed sum is 990 W.
- **No listed option holds more than 600 W of cards**; pairs of one card stop
  at 300 W a card; the 600 W card appears in one option, the single.
- **The unlisted pair gets no supply with the 250 W processor**, and with the
  150 W Xeon 634 it falls 10 W inside the rating (1,490 W). Totals by
  processor: 1,490 / 1,510 / 1,520 / 1,540 / 1,550 / 1,590 W.
- **The 750 W default holds no 600 W card with any processor** (150 + 600 is
  750 W before anything else) and no large triple.
- **Each supply's share of the menu** beside the 250 W Xeon: 7, 15 and 20 of
  the 20 options on the 500, 750 and 1,500 W supplies.
- **Geometry** (`test_anatomy.py`): the supply lies under everything it
  feeds; one 12 V band is the only shape spanning every consumer; the two
  card positions are the same size and side by side; one cable strip runs
  under both; flow lines read real trace fields and miss the labels.
- **Catalog and use cases** are built from `budget.py`'s parts and sums, and
  every use case is an option Dell lists that fits its supply.
- **Two dollar amounts appear in copy** and both are in `price_watch.json`.
- Frontend (`npm test`): bar segments lie end to end and sum to the total,
  the stretch past the rating is the total minus the rating, and the result
  without the estimate is 50 W.

Tour: eight beats, 236 s, signature step `the-supply-picks-the-pair`, pinned
to the `second-600` trace step by label; the script's figures are checked
against the engine, and the question on the beat before it asks for the sum.

## Where the build differs from spec DCI-377

| Spec | Built | Why |
|---|---|---|
| Triple RTX PRO 4000 at about 140 W each: 810 W, 108% of 750 W | 145 W each: 825 W, 110% of 750 W | NVIDIA's page gives 145 W |
| "The unlisted dual 600 W build returns none" | None with the Xeon 636 to 658X; with the 150 W Xeon 634 the sum is 1,490 W and the 1,500 W supply holds it by 10 W | Arithmetic on Dell's listed watts. The page shows both |
| Listed memory up to 4 × 128 GB = 512 GB | Up to 4 × 256 GB = 1 TB | Dell's US page on 2026-12-18 |
| 1,500 W supply +CAD $60, 500 W −CAD $500 | US figures: +$40.00 and −$400.00 (the CAD figures were also still on the Canadian page) | Read on the US page; only the +$40.00 is quoted in copy |
| "Dual RTX Pro 5000 Blackwell Workstation Edition (300W) 72GB" on the list | Not on either page on 2026-12-18; the list has "Dual NVIDIA RTX PRO 5000 Blackwell, 48 GB" | Left out |
| Trace on "the default build" | Trace on the 1,500 W supply with the Xeon 658X and one 600 W card | Dell's default build (750 W, Xeon 634, RTX A400) cannot hold a 600 W card, so it cannot ask the question |
| Buyer adds a second card to the machine | The pair is a second order of the same tower | Dell sells the pair as a factory option; a field swap would rest on cabling the pages do not describe |
| Anatomy: eight DIMM positions or Dell's count | One memory region, no slot count | The page lists one to four modules and states no slot count |
| Find the Technical Guidebook; re-pin the "rest" | Not found: Dell's support and manual pages returned 403 | The 140 W stays this twin's estimate |
| Dell's March 2026 release (T2, T4, T6; up to five 300 W cards in the T6) | Not cited | The newsroom page returned 403 on 2026-12-18. The T2, T4 and T6 tabs are on the product page |

## What is published and what is not

Every central figure of this twin was read on its source page on 2026-12-18.
None is in the "quoted, not re-read" state.

- **Read on Dell's US product page** (the Canadian page agrees on supplies
  and graphics): the model number, the price, the six processors with their
  watts, the three supplies and the 750 W default, the twenty graphics
  options, the (600W) and (300W) printed beside the RTX PRO 6000 and its
  Max-Q version, memory configurations, the five slots, storage bays,
  dimensions and weight, and the named build parts (graphics cable, the
  front fan "for 500W chassis", the regulatory label, the power cord).
- **Read on NVIDIA's and AMD's pages**: maximum power for the other cards:
  RTX PRO 5000 Blackwell 300 W, RTX PRO 4500 Blackwell 200 W, RTX PRO 4000
  Blackwell 145 W, RTX PRO 2000 Blackwell 70 W, RTX A1000 50 W, RTX A400
  50 W, A800 40GB Active 240 W, Radeon Pro W7400 55 W.
- **This twin's estimates, labelled in code and on the page**: the 140 W
  allowance for memory, drives, board and fans; the idle figures (120 W and
  135 W); every timing. The page shows each verdict without the allowance
  as well.
- **Not on the pages read, and said so in the copy**: the supplies'
  efficiency class, input current and connector counts; which supply each
  option requires; which slots a pair or triple occupies; how a 600 W card
  is cabled; the memory slot count; the cooler's capacity; Dell's reason for
  listing no pair of 600 W cards. Dell's support, manual and newsroom pages
  and Intel's Xeon workstation page returned 403, so no Technical Guidebook
  figure and no Intel turbo limit is used.
- **Not modelled**: wall-side watts and efficiency, per-rail current limits,
  connectors and slot spacing as fit rules, airflow, transient draw above a
  card's rated power, processor turbo above the listed watts, relative
  render speed of the two cards.

Prices in copy: $4,124.00 (starting configuration) and $40.00 (the 1,500 W
supply over the 750 W), both from the US page on 2026-12-18 and both
registered in `price_watch.json`.

## Sources

- Dell US product page: https://www.dell.com/en-us/shop/desktop-computers/dell-pro-precision-9-t2-desktop/spd/dell-pro-precision-pw9t2260-desktop
- Dell Canada product page: https://www.dell.com/en-ca/shop/desktop-computers/dell-pro-precision-9-t2-desktop/spd/dell-pro-precision-pw9t2260-desktop
- NVIDIA RTX PRO desktop GPUs: https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/
- NVIDIA RTX PRO 6000 Blackwell Max-Q: https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-max-q/
- NVIDIA RTX A1000: https://www.nvidia.com/en-us/products/workstations/rtx-a1000/
- NVIDIA RTX A400: https://www.nvidia.com/en-us/products/workstations/rtx-a400/
- NVIDIA A800 40GB Active: https://www.nvidia.com/en-us/products/workstations/a800/
- AMD Radeon Pro W7400: https://www.amd.com/en/products/graphics/workstations/radeon-pro/w7400.html

`sources.json` records what each page settled.

## Photos

None. The tour and the anatomy page use a schematic drawn for this project
(`frontend/public/precision-9-t2-power-map.svg`). No openly licensed
photograph of this product was looked for in this pass.

Cross-references: `DellProMaxTowerT2/` (one card against four supplies, with
efficiency), `DellProMaxSlim/` (limits that bind before the supply),
`DellPowerEdgeXE7740/` (the same question in a server: eight 600 W cards
against a supply failure), `NvidiaGeForceRTX5090/` (what a 600 W connector is
allowed to carry).
