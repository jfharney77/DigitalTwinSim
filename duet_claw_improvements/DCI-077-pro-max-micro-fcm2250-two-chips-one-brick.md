# DCI-077 Dell Pro Max Micro (FCM2250) twin: a 70 W workstation card and a desktop processor in under three litres, on one adapter

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

A twin of the Dell Pro Max Micro Desktop (model FCM2250): Dell's
workstation in a micro chassis, 206 × 79.3 × 178 mm, with a desktop Intel
Core Ultra 200S processor (65 W base parts), up to 96 GB of DDR5 on
CSoDIMMs, two M.2 SSD slots, and a discrete workstation card as an option,
up to the NVIDIA RTX PRO 4000 Blackwell SFF at 70 W. It runs from an
external adapter: 280 W by default, or a 180 W option.

The one idea: **two chips, one brick, one breath of air.** The repo already
has the Pro 5 Micro, whose lesson is "the brick is the budget" for a
laptop-part desktop at 90 to 100 W. The Pro Max Micro asks the next
question. With a 70 W card and a desktop processor that bursts well above
its 65 W base, both chips can want more than the adapter gives at the same
moment, and both exhaust into the same 2.9 litres. The twin shows which
one gives way, under the 280 W adapter and under the 180 W one, and what
that costs a render that keeps both busy.

## Motivation

- Neither branch models this product: `FCM2250` and "Pro Max Micro" appear
  nowhere on `main` or `add-ai-factory-twins` (searched 2026-12-06).
- It puts a 70 W workstation card in a micro chassis, so it is where the
  repo's small-desktop lesson meets its GPU lessons.
- It reuses the Pro 5 Micro's ledger idea and extends it from one heat
  source to two, which is the honest way to scale that lesson, instead of
  repeating it.

## Current state

- `DellPro5Micro/` on `add-ai-factory-twins` (`8a5be8a`): the
  external-adapter desktop twin. `engine.power_ledger()` sums five loads
  (`package`, `memory`, `storage`, `platform`, `ports`) against the adapter
  rating; `engine.internal_power_supplies()` counts adapter regions inside
  the chassis; `performancePercent` reads 100 on burst and 95 sustained,
  from a measured StorageReview loop. One heat source, one blower.
- `DellProMaxTowerT2/` and `DellXPS14/` model PL1/PL2 power limits;
  `PhysicsClient` has the PL2 → PL1 burst-then-fade with τ ≈ 28 s.
- `scripts/new_twin.py` scaffolds a new twin from an existing one.

## What dell.com says (and does not say)

Read on dell.com's US product page for the Dell Pro Max Micro Desktop,
FCM2250 (stored copy retrieved 2026-12-04 00:04 UTC, read 2026-12-06):

- **Processor:** default Intel Core Ultra 5 235 (14 cores, 2.9 to 5.0 GHz,
  65 W); options Ultra 5 245, Ultra 7 265, Ultra 9 285, Ultra 5 235A,
  Ultra 5 225.
- **Graphics:** integrated by default; options NVIDIA A400 4 GB, NVIDIA
  A1000 8 GB, AMD Radeon Pro W7400 8 GB, NVIDIA RTX PRO 2000 Blackwell
  16 GB GDDR7 70 W, NVIDIA RTX PRO 4000 Blackwell SFF 24 GB GDDR7 70 W. The
  page states a power figure only for the two RTX PRO cards.
- **Adapter:** "280W 7.4mm AC Adapter" by default; 180 W 7.4 mm 19.5 V
  option. No internal supply.
- **Memory:** 8 GB default; largest listed 96 GB (2 × 48 GB DDR5 6400 MT/s
  CSoDIMM, non-ECC). No stated maximum.
- **Storage:** M.2 2230 Gen4 default; up to 4 TB M.2 2280 Gen5 SED; RAID 0
  and 1 offered; one Gen4 and one Gen5 M.2 2280 slot.
- **Expansion:** "2 x PCIe Gen4 x8 slots (x8 and x1 electrically)".
- **Ports:** front USB 20 Gbps Type-C, two 10 Gbps (one PowerShare),
  headset jack; rear USB-C 10 Gbps, two USB-A 10 Gbps, two 5 Gbps USB ports,
  three DisplayPort 1.4a, 1 GbE, optional 2.5/5/10 GbE and an option-port
  module.
- **Size and weight:** 206 mm × 79.30 mm × 178 mm; 2.34 to 2.54 kg.
- **Price shown:** $1,417.00 for the default configuration.
- **Not stated:** cooling design, fan count, acoustics, chassis volume,
  whether every GPU option is offered with the 180 W adapter, how power is
  shared when both chips want more than the adapter gives, the processor's
  configured PL1/PL2 in this chassis, and any sustained-performance figure.

Computed from the page: volume 206 × 79.3 × 178 mm = 2.91 L; 280 W over
2.91 L is 96 W per litre, against the Pro 5 Micro's 100 W over 1.17 L
(86 W per litre). The new box is not denser by the adapter; it is denser in
what it must cool, because the card's 70 W never leaves the chassis.

## Proposed design

### Product and data

- New directory `DellProMaxMicro/`, scaffolded with `scripts/new_twin.py`
  from `DellPro5Micro`. Every figure above lives in `catalog.py` with its
  source line; any figure not on the page is a `Constant` with
  `estimated=True` and a named source to read.
- Intel's published PL2 (maximum turbo power) for each Core Ultra 200S
  option comes from Intel's own product pages, re-read at build time and
  cited; the spec does not carry those numbers because they were not read
  this session. Dell's configured limits in this chassis are not published
  on the product page; if the owner's manual or a Dell white paper gives
  them, use them, otherwise the twin labels its power-sharing rule as the
  twin's own assumption.

### Engine: one ledger, two sources, a priority rule

The ledger generalises Pro 5 Micro's five loads to six: `cpu`, `gpu`,
`memory`, `storage`, `platform`, `ports`. Each step:

1. **Demand.** `cpu_demand` follows PL2 for τ then PL1 (the existing
   PhysicsClient shape, with τ cited); `gpu_demand` is the card's board
   power at the step's GPU utilisation, capped at its 70 W rating.
2. **Adapter limit.** If the sum exceeds the adapter rating, the twin's
   sharing rule cuts the processor first, down to PL1, then the card,
   because a 70 W card has no burst to give back. This rule is labelled as
   the twin's assumption until a Dell source says otherwise; a toggle
   (`share: cpu-first | gpu-first | proportional`) lets the reader see the
   other choices.
3. **Shared air.** A two-node thermal network: the card and the processor
   cooler draw from one intake and exhaust into one plenum. A coupling
   coefficient `k_mix` (estimate, 0 to 0.3) adds a share of the card's
   exhaust rise to the processor's inlet. Each chip throttles at its own
   limit, so the ledger's "who gives way" and the heat's "who gives way"
   can disagree, and the trace says which bound first.

Hero counters, both computed:

- `overBudgetWatts` (exists to be 0 on the 280 W adapter under the default
  workload; shown non-zero only as the demand the sharing rule removed).
- `cpuGivenBackWatts`: the processor burst the rule removed to keep the
  card fed, per step and as a run total. On the 180 W adapter with the
  RTX PRO 4000 SFF it is the lesson's number.

### Scenarios

- `render-with-viewport`: both chips at 100 % for ten minutes, on 280 W
  and 180 W.
- `burst-only`: a 30 s compile with the card idle (the Pro 5 Micro story,
  for contrast).
- `ports-loaded`: the front 20 Gbps Type-C and PowerShare port charging
  devices while rendering, so the `ports` line eats headroom.

### Anatomy

A stylised side elevation: adapter outside the chassis zone (the Pro 5
Micro's `internalPowerSupplies` test carries over), card slot, processor
cooler, two M.2 slots, shared intake and exhaust. Photo only from an
openly licensed source with credit, as the repo's image pipeline requires;
no Dell marketing images.

## Implementation steps

1. Re-read the dell.com page (US) live and the FCM2250 owner's manual /
   setup and specifications guide; record what they state about the
   adapter options per GPU, the cooling layout and any power limits.
2. Re-read Intel's product pages for the six processor options (base power,
   maximum turbo power) and NVIDIA's RTX PRO 4000 Blackwell SFF and RTX PRO
   2000 Blackwell pages (board power, cooling form factor).
3. Scaffold `DellProMaxMicro` with `scripts/new_twin.py`; port the ledger
   from `DellPro5Micro/backend/app/engine.py` and generalise it to six
   loads and a sharing rule.
4. Add the two-node shared-air thermal network with `k_mix` as an
   estimated constant, and the invariants below as tests.
5. Scenarios, tour, anatomy, catalog, use cases, golden digest (DCI-025),
   units check (DCI-030), fact check entry (DCI-015) for the shared
   figures with `DellPro5Micro`.

## Acceptance criteria

- Ledger closes every step: delivered loads sum to at most the adapter
  rating, and `delivered + removed = demand` per load.
- With the 280 W adapter and the default workload, `overBudgetWatts` is 0
  on every step; the test recomputes the sum.
- With the 180 W adapter, RTX PRO 4000 SFF and both chips busy,
  `cpuGivenBackWatts > 0` under `cpu-first`, and switching to `gpu-first`
  moves the cut to the card.
- Every dell.com figure in the twin matches the cited page; every other
  figure is an estimate with a source to read; a test fails if a catalog
  number has no source.
- `internalPowerSupplies` is 0, and moving the adapter inside a copy of the
  map makes it 1 (carried from Pro 5 Micro).

## Effort estimate with reasoning

**L (1 to 2 days).** The scaffold and the ledger come from an existing
twin, but the two-source sharing rule, the coupled thermal pair, three
scenarios, the tour and the source reading (Dell manual, six Intel pages,
two NVIDIA pages) are a full twin's worth of work.

## Risks

- Dell does not publish how this chassis shares power between the card and
  the processor, or which GPUs ship with the 180 W adapter. The twin must
  present its sharing rule as an assumption with alternatives, not as
  Dell's behaviour, and must not claim the 180 W adapter is offered with a
  card unless a Dell source says so.
- `k_mix` is a guess until a teardown or a thermal test is found; DCI-050's
  sensitivity sweep should include it.
- The page's "x8 and x1 electrically" wording is unusual; the twin should
  not model slot power limits until the manual explains the slot layout.

## Status history

- 2026-12-06: Proposed. Product confirmed on dell.com (US product page for
  the Dell Pro Max Micro Desktop FCM2250, stored copy of 2026-12-04, read
  2026-12-06); neither branch mentions it. `DellPro5Micro`'s README and
  engine names read on `add-ai-factory-twins` at `8a5be8a`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
