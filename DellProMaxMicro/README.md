# DellProMaxMicro

A twin of the Dell Pro Max Micro Desktop, model FCM2250: a workstation in a 206 x 79.3 x 178 mm chassis (2.91 litres) with a desktop Intel Core Ultra 200S processor, up to an NVIDIA RTX PRO 4000 Blackwell SFF card at 70 W, and one external adapter, 280 W by default or 180 W as an option.

The one idea: **two chips, one brick, one breath of air.** The processor's 65 W base part bursts to 121 W while the card holds 70 W; both draw on one adapter and both exhaust into the same small box. The trace follows a ten-minute render (idle, viewport, the processor's PL2 burst, the sustained render, done). On the 280 W adapter the ledger never runs over (peak 215.5 W) and the shared air trims the burst to 111.5 W. On the 180 W what-if the burst asks 35.5 W beyond the rating, and a sharing rule decides who gives it back.

Family: client. Trace endpoint: `GET /api/render` (`?scenario=` one of `render-280` (default), `render-180`, `render-180-gpu-first`, `render-180-proportional`, `ports-loaded`, `burst-only`; `GET /api/scenarios` lists them). Tour signature step: `two-chips-one-brick`.

## Start it

```bash
scripts/dev.sh DellProMaxMicro        # backend :8133, frontend :5306
```

## Invariants

Each is a test in `backend/tests/`, recomputed from each step's loads.

- **The ledger closes on every step of every scenario:** the six delivered loads sum to the system draw and never pass the adapter's rating, and for each chip delivered + cut by heat + given back = demand.
- **The rule removes exactly what was asked beyond the rating:** processor given back + card given back = over budget.
- **On the 280 W adapter, over budget is 0 on every step**, recomputed from the loads.
- **On the 180 W what-if with both chips busy, `cpu-first` takes the burst back from the processor** (not below PL1) and never touches the card; **`gpu-first` moves the same cut to the card**; `proportional` splits it.
- **A 70 W card has no burst to give back:** with the ports loaded on 180 W, the processor is already at PL1 after the burst, so the card gives back 11 W for the rest of the render.
- **Heat caps first:** on 280 W the processor is limited by heat, not the adapter, and its cap is lower with the card busy than with the card idle. Neither chip ever passes its limit.
- **`internalPowerSupplies` is 0, counted from the map,** and moving the adapter into the chassis zone of a copy makes it 1 (carried from `DellPro5Micro`).
- **The render lasts ten minutes; the volume is computed from Dell's dimensions.**
- **Every engine constant names a source**, and the ones not marked estimated name dell.com, intel.com or nvidia.com.
- The shared trace, tour, leveling and viz invariants, and a pinned digest of every route.

## What is sourced, what is estimated, and what is not published

Read on 2026-12-10; `sources.json` records how.

**From dell.com** (US product page, FCM2250): Core Ultra 5 235 default (14 cores, 2.9 to 5.0 GHz, 65W) and options to the Ultra 9 285, all listed at 65 W; graphics integrated by default, options NVIDIA A400, A1000, AMD Radeon Pro W7400, RTX PRO 2000 Blackwell (70W) and RTX PRO 4000 Blackwell SFF Edition (70W) 24 GB GDDR7; "280W 7.4mm AC Adapter" default and "180W 7.4mm, 19.5V AC Adapter" option; up to 96 GB (2 x 48 GB DDR5-6400 CSoDIMM); one Gen4 and one Gen5 M.2 2280 slot; "2 PCIe Gen4 x8 slot (x8 and x1 electrically)"; 206 x 79.30 x 178 mm; 2.34 to 2.54 kg; $1,417.00 for the default configuration. The page does not describe the cooling.

**From Intel** (Core Ultra 5 235): 65 W processor base power, 121 W maximum turbo power, 105 °C maximum operating temperature.

**From NVIDIA** (RTX PRO 4000 Blackwell SFF): 70 W maximum power consumption, dual slot, active thermal solution, 24 GB GDDR7 with ECC.

**Computed:** 2.91 L from Dell's dimensions; 280 W over 2.91 L is 96 W per litre.

**Estimates, `estimated=True` in `backend/app/constants.py`:** the PL2 window (28 s), memory 6 W, storage 8 W, platform 15 W, the card's floor for a sharing rule (30 W), the card's exhaust rise (0.14 K/W), the mixing coefficient `k_mix` (0.2), the coolers' resistances (0.7 and 0.8 K/W), the card's slowdown temperature (87 °C). **Illustrative:** idle and viewport watts, 5 W of baseline port load, 27 W of charging in `ports-loaded`, a 25 °C room.

**Not published, and not claimed:** how this chassis shares power between the chips (the twin's three rules are labelled as its own), Dell's PL1/PL2 settings in this chassis, the cooling layout and fan count, and whether the 180 W adapter is sold with either RTX PRO card. Every 180 W scenario is labelled a what-if.

## What the bigger adapter buys, in seconds (TI-014)

`GET /api/value` and the panel beside the scenario picker turn the watts into extra time on the ten-minute render, against the same work and port load on 280 W. All figures are estimates: a chip's speed is taken as watts to a power between 1/3 (voltage and frequency scaling) and 1 (upper bound), and the unfinished work is done at the end, at the slower run's own rate.

| Scenario | Job waiting on the processor | Job waiting on the card |
|---|---|---|
| `render-180` | 4 to 15 s | none |
| `render-180-gpu-first` | none | 6 to 14 s |
| `ports-loaded` | 6 to 20 s | 35 to 112 s |

No measured performance-against-power curve was found for the Core Ultra 5 235 or the RTX PRO 4000 SFF (searched 2026-12-12). The conclusion holds only for sharing rules like the twin's, which leave sustained loads alone while the ledger has room.

## Deviations from the spec (DCI-077)

- Heat is applied before the ledger: each chip's firmware caps it by temperature, and the ledger shares what is left. The processor's heat cap uses the card's demanded power, a conservative choice, so reported temperatures can sit a little under the limit when the rule cuts the card.
- The intel.com pages for the five other processor options were not read; only the default Core Ultra 5 235 is modelled. The NVIDIA RTX PRO 2000 page was not read; Dell's 70 W figure stands for it.
- No photographs, labs or fact-registry entry yet.
- Steps are steady states; there is no thermal transient inside a step.

## What the model does not capture

No adapter efficiency or wall watts, no fan speed or noise, no slot power limits (the page's "x8 and x1 electrically" is unexplained), no other processor or card options, no thermal transients.
