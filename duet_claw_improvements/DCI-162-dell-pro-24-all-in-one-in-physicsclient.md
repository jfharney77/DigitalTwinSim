# DCI-162 Dell Pro 24 All-in-One (QC24250) in PhysicsClient: a 65 W desktop processor that turbos to 121 W, a 250-nit 23.8-inch panel and an internal supply, all in one 57.9 mm-deep shell, where about 150 W of burst sits close to a 160 W supply

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

PhysicsClient models laptops (adapter plus battery) and one tower
(`aw-desktop`, 1,000 W supply). It has no all-in-one, the form factor
where the computer and the display share one shell and one internal
power supply, so the panel is a load on the same supply as the
processor and its heat rises through the same thin case.

The Dell Pro 24 All-in-One 65W (model QC24250) is a current Dell
product. This item adds it as a third form factor, `aio`, with two
presets and one lesson: the processor's turbo, not its 65 W label, sets
how close the supply runs to its rating, and the supply's efficiency
class changes the wall draw by about 8 % at the same work.

## Motivation

- Neither branch models an all-in-one ("QC24250", "All-in-One" as a
  product and "Pro 24" match no twin; the only "All-in-One" hits are
  unrelated words in other twins).
- The case fills a gap between the laptop presets (external adapter,
  battery makes up a burst) and the tower (a supply far larger than the
  load). An all-in-one has no battery and a supply sized close to the
  peak, so PL2 is visibly a supply question.

## Current state

- `PhysicsClient/backend/app/presets.py`: `ConfigPreset`s with
  `form_factor` "laptop" or "desktop", `cpu_pl1_w`, `gpu_tgp_w`,
  `psu_capacity_w`; workloads `idle`, `esports`, `aaa`, `stress`,
  `render`, `llm-cpu`, `llm-gpu`, `llm-npu`.
- `PhysicsClient` already carries the ledger law
  `P_adapter + P_battery_discharge = P_system + P_charge` and wall draw
  as DC ÷ η(load).
- No display-as-load term in any preset.

## Sources (read 2026-12-09)

- **dell.com US product page**, "Dell Pro 24 All-in-One 65W Desktop",
  model QC24250 (stored copy retrieved 2026-12-07 22:15 UTC): base price
  $1,768.00, page marked "Sold Out" with a technical-issue notice and
  "Add to Cart" present; Intel Core Ultra 5 235 (14 cores, 2.9 to 5.0 GHz,
  65W), Ultra 5 245 and Ultra 7 265 options; 16 GB DDR5 up to 5600 MT/s;
  512 GB Gen4 QLC SSD; 23.8" FHD IPS, up to 100 Hz, 250 nits, anti-glare;
  354.30 x 540.00 x 57.90 mm; 7.12 to 8.43 kg on the fixed stand. Power
  supply not stated on the page.
- **Dell Pro 24 All-in-One product brochure**, v2 04/2025 (Japanese
  edition on delltechnologies.com): 65W and Plus models use internal
  supplies, listed as "160 W 内蔵電源供給ユニット（80PLUS Bronze 認定）" and
  "240 W 内蔵電源供給ユニット（80PLUS Platinum 認定）"; the 35W model uses
  130 W or 180 W external adapters. The brochure does not say which
  internal supply goes with which model or processor. Touch panel
  option: 75 Hz, 300 nits. ENERGY STAR on all three; EPEAT Silver
  (Climate+) for the 65W model.
- **Intel ARK, Core Ultra 5 235** (stored copy 2026-12-09): Processor
  Base Power 65 W, Maximum Turbo Power 121 W, 6P + 8E cores, 5 GHz.

Nothing here is invented: the panel's watts, the platform's watts and
the supply's efficiency curve are estimates and are labelled so.

## Proposed design

1. `form_factor = "aio"`: no battery, an internal supply
   (`psu_capacity_w`, `psu_class` "bronze" or "platinum"), and a new
   `panel_w` load that is on whenever the system is on.
2. Two presets:
   - `pro24-aio` (Core Ultra 5 235, `cpu_pl1_w` 65, `cpu_pl2_w` 121,
     `psu_capacity_w` 160, `psu_class` bronze),
   - `pro24-aio-240` (same processor, 240 W platinum), marked "supply
     pairing to confirm" until Dell's owner's manual or setup guide says
     which supply ships with the 65W model.
3. Ledger for `aio`: `P_wall · η(load) = P_cpu + P_panel + P_platform`.
   With the estimates `P_panel` ≈ 15 W at 250 nits and `P_platform` ≈
   15 W (board, memory, SSD, fans, Wi-Fi): a PL2 burst is about 151 W DC,
   **9 W under the 160 W supply** (89 W under the 240 W). At PL1 the load
   is about 95 W, 59 % of the 160 W supply.
4. Efficiency: interpolate the 80 PLUS 115 V points (Bronze 82/85/82 %,
   Platinum 90/92/89 % at 20/50/100 % load; standard thresholds, to cite).
   At PL1 the wall draw is about 112.5 W on the Bronze supply against
   104.0 W on the Platinum, 8 % more for the same work; at PL2, 183 W
   against 166 W.
5. Heat: in the `aio` form factor every watt, the panel's included,
   leaves through the same shell; the existing case-temperature term
   takes their sum, so the panel's 15 W shows as warmer air past the
   processor's heat sink at the same CPU load (sized by an estimate the
   lab states).
6. A lab, "the label says 65 W": run `stress` on `pro24-aio`, show PL2
   holding until the turbo window ends, the supply's load at 94 %, and
   the PL1 plateau.

## Implementation steps

1. Re-read the Dell Pro 24 All-in-One owner's manual and setup guide on
   dell.com for the supply that ships with the 65W model, operating
   temperature, and USB power budgets (PowerShare, Type-C); record them
   in `PhysicsClient/sources.json`.
2. Add `aio` to the form-factor enum, `panel_w`, `psu_class` and
   `cpu_pl2_w` (if not already present) with defaults that leave every
   existing preset's trace byte-identical (golden check).
3. Add the two presets and the `pro24-aio` lab.
4. Tests: ledger closes on every tick for `aio`; PL2 burst DC ≤ supply
   rating on both presets; Bronze wall draw > Platinum wall draw at the
   same DC; existing golden digests unchanged.
5. `brandmap.py` and the catalog page: add the product with its dell.com
   source and the "pairing to confirm" note.

## Acceptance criteria

- `pro24-aio` under `stress` shows a PL2 phase at 121 W and a PL1
  plateau at 65 W, with supply load ≤ 100 % throughout.
- Wall-draw difference between the two presets at PL1 is between 5 and
  12 % (the curve's estimate band), and the UI labels both curves as
  80 PLUS thresholds, not measurements.
- Every figure in the presets traces to `sources.json` or is marked
  estimate.

## Effort estimate with reasoning

L (1 to 2 days): a new form factor touches the engine's ledger, the
models, two presets, a lab, the catalog page and tests, and the source
reading (owner's manual) still has to be done before the supply pairing
can be trusted.

## Risks

- The supply pairing is the main open fact; until it is read, the
  240 W preset stays marked and the lesson leans on the 160 W one only if
  Dell confirms it for the 65W model.
- Dell may tune PL1/PL2 below Intel's 65/121 W in this chassis; the BIOS
  "Thermal management" modes and the manual decide that, not ARK.
- The dell.com page showed "Sold Out" on 2026-12-07; the product is
  current (price, offers dated November to December 2026) but stock may
  vary.

## Status history

- 2026-12-09: Proposed (16:00 ET slot). dell.com US page, Dell's product
  brochure v2 04/2025 and Intel ARK read; panel, platform and
  efficiency-curve watts are estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
