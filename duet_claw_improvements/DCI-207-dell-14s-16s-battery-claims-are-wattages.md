# DCI-207 Dell 14S and Dell 16S twin: one 70 Wh pack and six battery-life claims from 14 to 39 hours, which are six average powers from 1.8 to 5.0 W, and the 16S's streaming figure beating its productivity figure while the 14S's does the opposite

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

A twin of Dell's two new consumer laptops, the **Dell 14S (DS14260)** and
**Dell 16S (DS16260)**, launched on Dell's blog on 14 May 2026. Both carry
the same 3-cell 70 Wh battery. Dell quotes three battery-life figures for
each, and they do not order the same way on the two machines. The twin's
one idea: **a battery-life figure is a wattage at a configuration.** Since
the energy is fixed, every claimed hour count is exactly an average draw
(70 Wh ÷ hours), and the six claims become six watt figures the twin can
decompose into processor, panel and platform terms. The trace is a day
unplugged with a pack ledger, run on two configurations of each machine.

## Sources (Dell's own pages)

- Dell blog, "Slim. Stylish. Superpowered: Meet the New Dell 14S and Dell
  16S", 14 May 2026: up to Intel Core Ultra 9 386H (Series 3); NPU up to
  50 TOPS; 15.3 mm metal design; from 3.2 lb (14S) and 3.9 lb (16S); from
  $1,269.99 (14S) and $1,319.99 (16S) US; FHD+ up to 400 nits, QHD+ up to
  120 Hz and 500 nits, OLED 100 % DCI-P3; battery claims in the table
  below. AMD Ryzen AI 400 configurations named without models.
- Dell 14S US product page (stored copy, 2026-12-11): 3-cell 70 Wh,
  ExpressCharge and ExpressCharge Boost capable; Core Ultra 5 322 (6 cores,
  46 TOPS NPU, up to 4.4 GHz) or Core Ultra 7 355 (8 cores); 14" FHD+
  1920 × 1200 OLED 300 nits 60 Hz, plus touch OLED and touch FHD+ options;
  16 GB LPDDR5X up to 8,533 MT/s onboard; 2 × Thunderbolt 4 (40 Gb/s) with
  Power Delivery and DisplayPort 2.1, HDMI 2.1, 2 × USB 3.2 Gen 1;
  313.7 × 224.0 × 15.4 mm; 1.49 kg (1.54 kg touch); shown as sold out.
- Dell 16S US product page (stored copy, 2026-12-10): 3-cell 70 Wh, same
  ExpressCharge wording; Core Ultra 5 322, Core Ultra 7 355 (49 TOPS NPU,
  8 cores, up to 4.7 GHz) or Core Ultra X7 358H (16 cores); 16" FHD+
  1920 × 1200 touch 400 nits 60 Hz, non-touch FHD+, non-touch QHD+
  2560 × 1600; 1.79 kg (1.86 kg touch); the page's description mentions
  2.8K OLED options it does not specify.

Not found on Dell's pages read: adapter wattage, processor power limits,
panel power, and the exact configuration behind each battery claim (the
blog's footnotes give some; reading them in full is step 1). Nothing below
attributes an unsourced number to Dell.

## Worked case: the claims as watts

| Machine | Dell's claim | Hours | Average draw (70 Wh ÷ h) |
|---|---|---|---|
| 14S | productivity | 24 | 2.92 W |
| 14S | streaming | 18 | 3.89 W |
| 14S | all-day test (Core Ultra 7 355, FHD per the footnote) | 39 | 1.79 W |
| 16S | productivity | 14 | 5.00 W |
| 16S | streaming | 26 | 2.69 W |
| 16S | all-day test (Core Ultra 7 355, FHD per the footnote) | 29 | 2.41 W |

- Streaming over productivity is 0.75 on the 14S and 1.86 on the 16S, on
  the same battery. A laptop does not do that by itself; the two claims on
  each machine must come from different configurations (panel, processor,
  brightness). The twin makes the reader find which.
- The all-day figures differ by 0.62 W on the same processor and panel
  class. The 16S's panel has about 1.31 times the 14S's area (16:10 at 16"
  against 14": 0.0742 m² against 0.0568 m²); a backlit panel's power
  scales with area at fixed brightness, which is the twin's first
  candidate for that 0.62 W (an estimate until a panel datasheet is read).

## Motivation

The repo's client twins (XPS 14, Pro 14 Premium, Pro 5 Micro, Pro Rugged
14) each have one battery story. None asks why one maker's two hour counts
for the same machine disagree, which is the question a buyer actually has
when reading a product page. The 14S and 16S are a clean case: same
battery, same processor family, same launch, opposite orderings. Neither
machine appears anywhere on either branch.

## Current state

- No `Dell14S` or `Dell16S` directory; neither name appears on `main` or
  `add-ai-factory-twins`.
- `scripts/new_twin.py` scaffolds a twin from a template; `DellXPS14`
  (client laptop, power story) is the nearest template.
- `DellProRugged14/backend/app/engine.py` has a pack ledger
  (`lone_pack_hours`, per-pack drawn Wh) worth reusing in shape.
- DCI-055 and DCI-200 (lifecycle) and the OLED monitor twin
  (`DellAlienwareOLED39`, picture-level power) are related but do not
  model a laptop's battery claims.

## Proposed design

- `Dell14S/` (one twin, both machines as profiles `ds14260` and
  `ds16260`), pure engine, React/Vite frontend in the Dell clean-design
  skin, `sources.json` with the three pages above.
- Model: `P = P_platform(workload, processor) + P_panel(panel, nits,
  picture level)`. An LCD panel's term depends on brightness and area, not
  on the picture; an OLED's scales with the picture's average light level,
  so a white document costs more than a dark film. Every coefficient is a
  labelled estimate, fitted so the six claims come out exactly at their
  configurations once the footnotes are read; the fit residual is shown.
- Trace: a day unplugged (boot, documents, a call, a film, sleep) on the
  configuration a reader picks, with `hoursLeft` and a ledger in which
  drawn Wh plus remaining Wh equals 70 on every step. Hero counter:
  `claimWatts`, which is `70 / claimHours` exactly, shown beside the
  modelled draw.
- A compare page: the six claims as bars in watts, grouped by machine,
  with the configuration each comes from.

## Implementation steps

1. Read the blog's footnotes in full and both product pages' battery
   footnotes; record the configuration behind each of the six claims in
   `sources.json`. If any claim has no stated configuration, mark it so
   and leave it out of the fit.
2. Scaffold with `scripts/new_twin.py Dell14S --template DellXPS14`;
   write `profiles.py` with Dell's figures only, each with its source.
3. Write `engine.py` and `power.py` with the six claim watts pinned
   (2.92, 3.89, 1.79, 5.00, 2.69, 2.41 W) and the pack ledger.
4. Fit the estimate coefficients; tests pin that every sourced claim is
   reproduced within 2 % and that the ledger closes on every step.
5. Frontend: the day trace, the compare page and the anatomy page.

## Acceptance criteria

- Both machines' Dell figures appear only with a source; estimates are
  labelled as the twin's.
- `claimWatts × claimHours == 70` for every claim, exactly.
- The 14S's streaming-over-productivity ratio (0.75) and the 16S's (1.86)
  are reproduced and explained by named configuration differences.
- Engine purity and golden digest tests as in every twin.

## Effort estimate with reasoning

L: a new twin from a template with two profiles, a small power model, a
fit, three pages and sourcing. About 1 to 1.5 days, mostly the footnote
reading and the fit.

## Risks

- If the footnotes do not name configurations, the decomposition is
  under-determined; then the twin shows the six watt figures and says what
  is not known, without a fit.
- Both product pages showed "sold out" when read; configurations may
  change. The twin records the read date.

## Status history

- 2026-12-11: Proposed (04:00 ET slot). Dell's blog (14 May 2026) and both
  US product pages read on 2026-12-11 (stored copies dated 2026-12-10 and
  2026-12-11). Neither machine is modelled on `main` or
  `add-ai-factory-twins`.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
