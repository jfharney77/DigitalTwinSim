# DCI-342 Alienware 16 Aurora (AC16250) as DellAlienware's third laptop: Dell sells it with a 130 W or a 180 W adapter and a 60 Wh or 96 Wh battery, so with the Core 7 240H at Intel's 45 W base power and about 20 W for the rest of the machine, the 130 W brick leaves about 65 W for the graphics before the battery has to help, and a 35 W shortfall empties a 96 Wh pack to the twin's 20 % hybrid floor in about 2.2 hours while plugged in (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-15

## Summary

`DellAlienware` models the AC power path of two 18-inch flagships, the
m18 R2 and the 18 Area-51, on 280 W and 360 W barrel adapters, with a
hybrid mode where the battery tops up the adapter at peak load
(`topup()`, `HYBRID_FLOOR_PCT = 20.0`). Both flagships' bricks cover
almost every load, so the top-up is a rare event in the twin.

The Alienware 16 Aurora is Dell's current entry 16-inch Alienware and is
sold with much smaller bricks, 130 W or 180 W. That makes the top-up the
normal case under a game, and turns the twin's existing machinery into a
buying question: **which brick does this build need, and how long does a
gaming session last plugged in before the battery runs down to the
floor and the machine throttles?**

Add the Aurora 16 as a third `LaptopProfile` in
`DellAlienware/backend/app/catalog.py`, with both adapters and both
batteries, and a small `coverage()` read-out that answers that question.

## Facts from dell.com and intel.com

Read on 2026-12-15 through stored copies; step 1 re-reads them live.

dell.com US product page, "Alienware 16 Aurora Gaming Laptop"
(https://www.dell.com/en-us/shop/laptop-computers/spd/alienware16auroraac16250),
stored copy retrieved 2026-12-15 00:15 UTC:

- Price shown $1,599.99 (estimated value $2,049.99); other builds at
  $1,999.99, $2,099.99, $2,249.99 and $2,649.99. Add to Cart is shown, but
  the same copy also shows "Sold Out" and "This action is not currently
  available due to a technical issue".
- Processor: Intel Core 7 240H, 10 cores, 24 MB cache, 1.80 to 5.20 GHz
  P-core; one build lists a Core 9 270H.
- Graphics: GeForce RTX 5050, RTX 5060 8 GB GDDR7, RTX 5070, and RTX 4050.
  The page states no graphics power (TGP).
- Battery: "6-Cell Battery, 96 Whr".
- Adapters: 130 W (0.52 kg) and 180 W (0.58 kg).
- Display: 16" WQXGA (2560 × 1600), 120 Hz, 300 nits, 100 % sRGB.
- Memory: 16 GB (2 × 8 GB) DDR5 up to 5600 MT/s; 32 GB builds.
- Weight 2.49 to 2.57 kg; 356.98 × 265.43 mm.

Dell's owner's manual (Alienware 16 Aurora AC16250 Owner's Manual,
dell.com/support, stored copy dated 2026-10-16): front height 18.61 mm,
rear 15.20 mm, minimum weight 2.49 kg; its table of contents lists a
Battery section with power requirements for a **3-cell 60 Wh** and a
6-cell 96 Wh pack, and separate "Power adapter" and "GPU—Discrete"
sections. Those sections were not opened in this run.

intel.com, Intel Core 7 processor 240H specifications (stored copy
retrieved 2026-12-15 06:19 UTC): Processor Base Power 45 W, Maximum Turbo
Power 115 W, Minimum Assured Power 35 W, 10 cores, launched Q4'24.

## Numbers (estimates)

Every figure below except the adapter and battery sizes and Intel's power
limits is an assumption until step 1 reads Dell's manual:

- Rest of the machine (display, memory, SSD, fans, conversion losses):
  about 20 W, the same order as the twin's `idle_w` for the flagships
  scaled to a 16-inch 300-nit panel.
- Graphics power: unknown; the table is swept over 50 to 100 W.

| Adapter | Processor | Graphics left before the battery helps |
|---|---|---|
| 130 W | 45 W (base) | about 65 W |
| 130 W | 115 W (turbo) | none: the processor alone over-runs it with the rest |
| 180 W | 45 W | about 115 W |
| 180 W | 115 W | about 45 W |

Shortfall D (W) drains a pack from 100 % to the 20 % floor in
`0.8 · Wh / D` hours:

| Shortfall | 96 Wh | 60 Wh |
|---|---|---|
| 10 W | about 7.7 h | about 4.8 h |
| 20 W | about 3.8 h | about 2.4 h |
| 35 W | about 2.2 h | about 1.4 h |

So whether a 130 W build is a "plugged-in" machine depends entirely on
the graphics power Dell set for that build, which is why the manual's
GPU and adapter sections are the first thing to read.

## Motivation

The twin's two laptops are the most expensive Alienware notebooks, where
the brick is sized for the worst case. Most buyers sit at the other end of
the range. The Aurora 16's two bricks and two batteries are exactly the
choice a buyer of a cheaper gaming laptop faces, and the twin already has
the engine to show it; it only lacks the profile.

DCI-332 models the Alienware Aurora **desktop** (ACT1250) and its 500 W
supply; this item is the Aurora **laptop**, a different product with a
different power path. DCI-305 changes how the twin charges, not what it
draws.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellAlienware/backend/app/catalog.py`: `M18_R2` and `AREA51_18`
  `LaptopProfile`s with their `AdapterOption`s (280 W, 360 W, a damaged-ID
  variant, a 100 W USB-C PD option on the Area-51).
- `DellAlienware/backend/app/models.py`: `AdapterOption` (watts, connector,
  voltage, amps, recognized), `Battery` (wh, cells, voltage,
  express_charge), `LaptopProfile` (cpu_max_w, gpu_tgp_w, battery,
  adapters, idle_w, anatomy_id).
- `DellAlienware/backend/app/engine.py`: `topup(system_w)`,
  `THROTTLED_CPU_W = 25.0`, `THROTTLED_GPU_W = 10.0`,
  `HYBRID_FLOOR_PCT = 20.0`, `simulate(...)` and `analyze(...)`.
- Frontend: `PowerPathView.tsx`, `PowerControls.tsx` (profile and adapter
  pickers), `PowerCounters.tsx`.
- Neither branch mentions the Aurora 16 or AC16250.

## Proposed design

- `catalog.py`: `AURORA_16 = LaptopProfile(id="aurora-16", name="Alienware
  16 Aurora", family="Aurora", cpu="Intel Core 7 240H", cpu_max_w=115,
  gpu=..., gpu_tgp_w=<from Dell's manual>, battery=Battery(wh=96, cells=6,
  ...), adapters=[barrel-130, barrel-180], ...)`. Voltage, amps and
  connector come from the manual's "Power adapter" section; if the manual
  gives none, the profile is not added and the item stops at step 1.
- `Battery` gains an optional list of alternative packs, or a second
  profile `aurora-16-60wh`, whichever the picker handles more simply; the
  60 Wh pack's voltage comes from the manual's power-requirement table.
- `engine.py`: `coverage(profile, adapter, cpu_w, gpu_w) -> {headroom_w,
  shortfall_w, hours_to_floor}`, using the same `idle_w` and
  `HYBRID_FLOOR_PCT` the trace already uses, so the read-out and the trace
  agree by construction.
- Frontend: when the Aurora is picked, `PowerCounters` shows "brick covers
  up to N W of graphics at base processor power" and "hours to the 20 %
  floor" beside the existing counters.
- Anatomy: a 16-inch floorplan traced from Dell's manual's
  "Removing and installing" figures, credited like the other two.

## Implementation steps

1. Re-read the dell.com page live and the manual's Power adapter, Battery,
   GPU—Discrete and Operating environment sections; record the TGP per
   graphics option and which builds ship with which brick, in the twin's
   `VERIFICATION.md` style.
2. Add `AURORA_16` (and the 60 Wh variant) to `catalog.py` with the
   sourced values, and `coverage()` to `engine.py`.
3. Tests: `coverage(aurora, 130 W, 45, 65)` has zero shortfall with the
   sourced `idle_w`; a 35 W shortfall gives `0.8 · 96 / 35` hours; the
   trace with the 130 W brick under the game workload reaches the hybrid
   floor and throttles, and with the 180 W brick does not (or the test
   pins whatever the sourced TGPs make true).
4. Add the profile to the pickers and the two counters; anatomy floorplan.
5. Backend tests and `npm run build`; `tools/check_twins.py`.

## Acceptance criteria

- Every number in the profile is either Dell's or Intel's, with its source
  in `VERIFICATION.md`, or is marked as an estimate in the catalog text.
- The trace and `coverage()` agree on when the battery starts to help.
- The UI shows, for the Aurora with each brick, how much graphics power the
  brick covers and how long the battery lasts plugged in under the game.
- The m18 R2 and Area-51 traces are unchanged (golden check).

## Effort estimate

L (1 to 2 days): the engine exists, but the sourcing is real work (two
manual sections per option, which build ships which brick), a new anatomy
floorplan has to be traced and credited, and the battery variant touches
the picker.

## Risks

- Dell may not publish the graphics power per build; then the twin shows
  the coverage table as a function of TGP and says so, rather than
  picking a number.
- Dell's firmware may cap the graphics lower on the 130 W brick (the
  twin's `recognized` adapter-ID path already models a firmware reaction
  to the brick); if the manual says so, model the cap, not a drain.
- The stored dell.com copy shows "Sold Out" and a technical-issue note;
  step 1 confirms the product is still sold before building.

## Status history

- 2026-12-15: Proposed (catalog run, 16:00 ET slot). dell.com product page
  read through a stored copy retrieved 2026-12-15 00:15 UTC; owner's
  manual table of contents through a copy dated 2026-10-16; Intel's
  240H page through a copy retrieved 2026-12-15 06:19 UTC. The coverage
  and drain tables are scratch arithmetic on stated assumptions.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** Built on HarneyHome on labelled estimates. Still missing: Dell's adapter figures for the Aurora, whose manual refuses access; John has not yet said whether the estimates may stay. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Dell's AC16250 owner's manual opened. It gives
  the figures the twin already assumed (19.5 V, 6.67 A and 9.23 A, a 7.40 mm
  plug), so they are cited and no longer labelled estimates. The ID pin, the
  charge rate, the rest-of-machine draw and per-build graphics power stay
  labelled estimates; Dell publishes none of them. The manual gives the 60 Wh
  pack 11.7 V where the twin serves 11.4 V; that number is left and the text
  says so.
