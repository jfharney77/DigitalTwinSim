# DCI-377 Dell Pro Precision 9 T2 (PW9T2260) twin: a Xeon 6 tower at 150 to 250 W with 500, 750 or 1,500 W supplies, where the graphics menu offers the 600 W RTX PRO 6000 only alone and pairs it only as the 300 W Max-Q, because two 600 W cards and a 250 W Xeon 658X come to about 1,590 W against the 1,500 W supply while two Max-Q cards come to about 990 W (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

The Dell Pro Precision 9 T2 is Dell's 2026 single-socket Xeon 6
workstation tower, the successor in the Pro Precision naming to the
Precision 5860. No twin models it: `DellProMaxTowerT2` and
`DellProPrecision7R1` are Core Ultra machines, and the Pro Precision 9
appears only as a name in `DellDesksideAgenticAI` launch coverage and in
`DellProMaxTowerT2`'s copy ("a different, Intel Xeon 6 machine").

Dell's configurator tells a power story without saying it. Three
supplies (500, 750, 1,500 W). Processors from 150 to 250 W. One
600 W card (RTX PRO 6000 Blackwell). Pairs and triples of smaller cards,
and exactly two pairs that state watts: both at 300 W. The twin's one
idea: **the 1,500 W supply decides which cards come in pairs**, and the
arithmetic shows why the 600 W card is never offered twice.

## Product facts

From dell.com, read 2026-12-16 (US listing a stored copy retrieved
2026-12-16; Canadian product page live):

- US desktop-workstation listing: "Dell Pro Precision 9 T2 Desktop
  (PW9T2260)", starting at **$4,124.00**, Intel Xeon 6, Windows 11 Pro,
  "up to NVIDIA RTX PRO 6000 Blackwell graphics" (listing shows View
  Models, no Add to Cart on the listing itself).
- Canadian product page (PW9T2260), featured at CAD $5,228.00, Buy Now
  and Add to Cart shown (with a temporary "technical issue" notice).
- Processors: Xeon 634 (12 cores, 150 W), 636 (12, 170 W), 638 (16,
  180 W), 654 (18, 200 W), 656 (20, 210 W), 658X (24 cores, 144 MB,
  4.9 GHz, **250 W**).
- Memory: DDR5 RDIMM ECC at 5600 or 6400 MT/s; listed builds up to
  4 × 128 GB = 512 GB (slot count not stated on the page).
- Supplies, verbatim: "Dell Pro Precision 9 T2, 750W PSU" (default),
  "…1500W PSU" (+CAD $60), "…500W PSU" (−CAD $500).
- Graphics pairs and triples, verbatim, include "Triple NVIDIA RTX PRO
  4000 Blackwell, 24 GB", "Dual NVIDIA RTX PRO 5000 Blackwell, 48 GB",
  "**Dual NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition
  (300W), 96 GB**" and "Dual NVIDIA RTX Pro 5000 Blackwell Workstation
  Edition (300W) 72GB". The single RTX PRO 6000 is offered at **600W**;
  no dual 600 W option is listed.
- Dell's March 2026 commercial-PC release: the Pro Precision 9 family is
  T2, T4 and T6, "up to 15 PCIe slots, up to five 300W NVIDIA RTX PRO
  Blackwell Desktop GPUs" (the T6 figures; the twin can add T4/T6 as
  profiles later).
- **To confirm:** the T2's Technical Guidebook (supply efficiency
  class, 12V-2x6 connector count, slot count, which supplies each card
  requires) and NVIDIA's board power for the cards that state none
  (RTX PRO 4000/4500/5000 Blackwell desktop cards).

## Worked model (estimates)

DC budget = processor TDP + cards + rest. Rest (four RDIMMs, two NVMe,
board, fans at load) about 140 W (estimate; replace with Dell's guide).

| Build | Processor | Cards | Rest | Total | Fits |
|---|---|---|---|---|---|
| Xeon 658X + 2 × RTX PRO 6000 (600 W) | 250 | 1,200 | 140 | **1,590 W** | no: over 1,500 W |
| Xeon 658X + 2 × RTX PRO 6000 Max-Q | 250 | 600 | 140 | **990 W** | 1,500 W at 66 % |
| Xeon 658X + 1 × RTX PRO 6000 (600 W) | 250 | 600 | 140 | 990 W | 1,500 W only (750 W is 132 %) |
| Xeon 658X + 3 × RTX PRO 4000 (about 140 W each, to confirm) | 250 | 420 | 140 | 810 W | 1,500 W only (750 W is 108 %) |
| Xeon 634 + RTX A400 (about 50 W, to confirm) | 150 | 50 | 140 | 340 W | 500 W at 68 % |

So the menu's shape follows from one inequality: a second 600 W card
leaves no room on the largest supply, while halving each card's power
(Max-Q) leaves about a third of it spare. The same table shows that the
750 W default supply can hold no triple and no 600 W card, which the
configurator presumably enforces (to confirm).

## Motivation

The repo has Xeon servers and Core Ultra workstations but no Xeon
workstation, and no twin where the product's own option list is the
evidence for a power limit. It pairs with DCI-271 (Pro Max Tower T2's
fit matrix) and DCI-297 (Pro Precision 7 T1) as the top of the same
ladder, and with DCI-333 (transient spikes against a desktop supply):
Blackwell cards spike above board power, so 990 W steady is the right
place to leave a third spare.

## Current state

- Not modeled: no `PW9T2260`, no Xeon 600-series workstation profile on
  `add-ai-factory-twins` (`5f368ec`) or `main` (`651374e`).
- Template: `DellProMaxTowerT2` (tower, supply-fit matrix, `FitMatrix`).

## Proposed design

1. `scripts/new_twin.py DellProPrecision9T2 --template DellProMaxTowerT2`.
2. `backend/app/budget.py` (pure): `PROCESSORS`, `CARDS` (each with
   watts and a `source` or `estimated=True`), `SUPPLIES`,
   `build_watts(cpu, cards, rest)`, `fits(build, supply, max_load=1.0)`,
   `menu_check()` which walks Dell's listed options and reports, for
   each, the smallest supply that holds it.
3. Engine trace: one evening's render job on the default build, then the
   two upgrade paths a buyer compares (second 600 W card: refused at
   1,590 W; dual Max-Q: 990 W), counters `dc_watts`, `supply_load_pct`,
   `cards_600w`, `cards_300w`.
4. A "Why this pair" panel: the five-row table above, Dell figures cited,
   estimates marked.

## Implementation steps

1. Find the T2 Technical Guidebook and NVIDIA's card datasheets; record
   in `sources.json`; re-pin the "rest" and card watts.
2. Scaffold the twin; write `budget.py` with tests pinning 1,590 / 990 /
   990 / 810 / 340 W for the stated constants and the fit verdicts.
3. Anatomy (socket, eight DIMM positions or Dell's count, card slots,
   supply bay, fan path), tour, use cases; register the twin.
4. `menu_check()` test: no listed option needs more than 1,500 W.

## Acceptance criteria

- Every Dell figure carries a dell.com source and read date; every
  other number is marked estimated in the UI.
- `menu_check()` returns a supply for every listed option, and the
  unlisted dual 600 W build returns none.
- The trace's refused step shows the 1,590 W total and the 1,500 W line.

## Effort estimate

L (1 to 2 days): a new twin from a close template with a small pure
budget module; most of the time is sourcing the guidebook figures and
writing the anatomy and tour.

## Risks

- The "rest" figure moves every total; until Dell's guide gives a
  system figure it is a labelled estimate and the panel shows the
  margin, not a verdict.
- Dell may limit 600 W cards for reasons other than the supply (slot
  spacing, airflow); the twin says the supply is sufficient to explain
  the menu, not that it is the only reason.

## Status history

- 2026-12-16: Proposed (catalog run, 20:00 ET slot, started from the
  channel). dell.com US workstation listing (stored copy retrieved
  2026-12-16) and the Canadian PW9T2260 product page read 2026-12-16;
  Dell's March 2026 commercial-PC release read the same day.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
