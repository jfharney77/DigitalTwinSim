# DCI-157 Dell Pro Max 14 (MC14250) in PhysicsClient: a 14-inch, 1.79 kg workstation whose parts can ask for about 205 W at a burst, fed by a 100 W or 130 W USB-C adapter and a 72 Wh battery

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

Add the Dell Pro Max 14 (model MC14250), Dell's smallest current Pro Max
laptop, as two configuration presets in `PhysicsClient`: one on the
100 W adapter and one on the 130 W adapter Dell lists for it. Its
lesson for the twin: in a 14-inch, 18.9 mm workstation, the limits that
decide what the GPU gets are the adapter and the battery, before the
chip's own range. Intel lists the processors at 28 W base power and up
to 115 W turbo; NVIDIA lists the RTX PRO 500 Blackwell laptop GPU's
graphics power as a 35 to 75 W range; Dell sells the machine with a
100 W or 130 W USB-C adapter. A full burst (115 + 75 + about 15 W for
the rest of the system) is about 205 W, so on either adapter the
battery carries the difference during bursts, and the sustained limits
decide whether the battery is ever asked to.

## Motivation

`PhysicsClient` models the Alienware 16 and 18, an Alienware tower and
the Pro Max 16 Plus (`presets.py`: chargers of 240, 330 and 280 W). All
of them have adapters larger than or close to their parts' combined
draw. The Pro Max 14 is the opposite case: the adapter is the smallest
in the twin and the GPU's upper range alone is three quarters of it.
The `undersized-charger` scenario (and DCI-101's supply bar) shows a
synthetic case; this item gives it a real Dell product, with both
adapters Dell sells, so the comparison is a buying decision rather than
a fault.

Not modelled on either branch: "Pro Max 14" and "MC14250" match nothing
in `add-ai-factory-twins` or `main` (searched on 2026-12-09), and no
catalog item names it. `DellProMaxPlus` is the 16-inch Plus with a
discrete NPU.

## Sources read (2026-12-09)

- **dell.com US product page**, "Dell Pro Max 14 Laptop", Tech Specs
  section (stored copy retrieved 2026-12-08; the page marked the
  product "Unavailable" with a technical-issue notice and showed no
  price). Processors: Intel Core Ultra 5 225H and 235H, Core Ultra 7
  255H and 265H ("24MB, 16 cores, 16 threads, up to 5.30 GHz Turbo,
  45W" for the 265H vPro Enterprise line). Graphics: "NVIDIA RTX PRO 500
  Blackwell, 6 GB GDDR7" or Intel Arc Pro 140T integrated. Memory: one
  LPCAMM module, 16, 32 or 64 GB, up to 7,500 MT/s. Battery: "4 cell,
  72Whr", Express Charge or long-lifecycle. Weight from 3.95 lb
  (1.79 kg); height 14.79 mm front, 18.90 mm rear, 24.65 mm peak;
  313.0 × 227.3 mm. Ports: two Thunderbolt 4 (40 Gbps) with Power
  Delivery, two USB-A 5 Gbps, HDMI 2.1, 1 GbE, headset jack. The page
  lists no adapter wattage and no thermal statement.
- **Dell Pro Max 14 spec sheet** (delltechnologies.com, Swedish
  edition; no revision date): every listed processor at "28 W"; power
  adapters "100 W ... USB Type-C" and "130 W ... USB Type-C"; 72 Wh
  battery; maximum memory 64 GB LPCAMM2 LPDDR5x at 7,467 MT/s. The GPU
  line reads "kommer snart" (coming soon). No GPU wattage.
- **NVIDIA RTX PRO laptop GPU comparison page** (en-gb, stored copy
  2026-12-09): RTX PRO 500 Blackwell graphics power "35-75W", 6 GB
  GDDR7, 96-bit, 1,792 CUDA cores, 294 AI TOPS (FP4 with sparsity);
  the footnote says the range includes Dynamic Boost.

Open, and stated so in the twin: the GPU power Dell configures in this
chassis (anywhere in 35 to 75 W), the processor's sustained and burst
limits in this chassis, the adapter shipped with each configuration,
and the operating temperature range. The US page's 45 W against the
spec sheet's 28 W is a base-power versus marketing-figure difference to
reconcile against Intel's ARK pages before any number is pinned.

## Current state

- `PhysicsClient/backend/app/presets.py`: `ConfigPreset` entries with
  `battery_wh`, `charger_w`, `ram_gb`, `nvme_count`, `npu`; workload
  presets include `render`, `llm-gpu` and `stress`; scenarios include
  `undersized-charger` (adapter + battery = system + charge) and
  `render-on-battery`.
- The skin cap (46 °C) and the "about 130 W on a lap at 22 °C" total
  heat ceiling in `labs.py` were set for 16- and 18-inch chassis; a
  14-inch shell has less surface, so the cap must be re-derived for
  this preset rather than inherited.

## Proposed design

- Two presets, `pm14-100w` and `pm14-130w`, with `compare_preset_id`
  pointing at each other: same Core Ultra 7 265H and RTX PRO 500, 72 Wh,
  only the adapter differs.
- New fields on the config if missing: `gpu_tgp_range_w = (35, 75)`
  with the configured value an estimate flagged as such, and
  `cpu_base_w = 28`, `cpu_turbo_w = 115` sourced from Intel.
- A `pm14-burst` scenario: `render` workload, showing the battery
  making up the deficit during the processor's burst window and the
  firmware's sustained limits taking over; the counters `adapterW`,
  `batteryAssistW` and `minutesToFloor` (time until the battery reaches
  the level at which the firmware stops assisting).
- Illustrative arithmetic for the spec (every input but the adapters,
  battery and Intel/NVIDIA ranges is an estimate): a burst of 205 W
  draws 105 W from the battery on the 100 W adapter and 75 W on the
  130 W adapter; a sustained 45 + 50 + 15 = 110 W draws 10 W from the
  battery on the 100 W adapter (7.2 h to empty at that rate) and
  nothing on the 130 W adapter, which leaves about 20 W to charge.
- A skin-surface estimate for a 313 × 227 mm shell scaled from the
  16-inch preset's area, labelled estimated, so the 14-inch ceiling is
  lower than the 16-inch one in the same 22 °C room.

## Implementation steps

1. Re-read the US product page live and Dell's MC14250 owner's manual
   (support site, manuals tab) for the adapter per configuration, the
   GPU power and the operating range; read Intel ARK for the 225H, 235H,
   255H and 265H power figures.
2. Add the presets and fields with a source string on every number.
3. Add `pm14-burst` with its three counters and a test pinning the
   deficit arithmetic (205 − 100 = 105, 205 − 130 = 75) and the
   adapter + battery = system + charge identity on every step.
4. Re-derive the skin ceiling for the 14-inch area with its test.
5. Update the preset picker and the catalog card; keep every existing
   digest unchanged.

## Acceptance criteria

- Both presets load; switching between them changes only `charger_w`.
- The burst scenario's identity holds on every step, and the battery
  assist is zero on the 130 W preset at the sustained point.
- Every figure from Dell, Intel or NVIDIA carries its source; every
  other figure is marked estimated.
- Existing PhysicsClient digests are unchanged.

## Effort estimate

L, about 1 to 1.5 days: two presets, one scenario, a skin-area
re-derivation and the source reading the open questions need.

## Risks

- Dell does not publish the configured GPU power; picking a value
  inside 35 to 75 W changes the story's numbers. Mitigation: show the
  whole range as a band and pin only the arithmetic.
- The US page showed the product as unavailable when read; re-check it
  is still sold before building, and fall back to the UK or Canada page.

## Status history

- 2026-12-09: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/pm14.py and a test. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
