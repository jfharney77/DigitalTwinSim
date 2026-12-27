# DCI-287 Dell Pro 14 Essential (PV14250) in PhysicsClient: sold without a charger and charging only between 27 and 53 W, so the lesson is which charger already in the drawer runs it; from 65 W up a bigger charger buys nothing, and a 30 W phone brick charges it in about 1.8 hours at a desk but loses ground whenever the processor turbos

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

The Dell Pro 14 Essential is Dell's entry business laptop. Dell's UK store
sells it with the line "This device charges at 27 - 53W" and, for the
configuration it lists, "Charger not included" and "No AC Adapter". That
makes it the first device in the repo where the buyer supplies the power
source, and the twin's question becomes: **which USB-C charger you already
own will run it, and how well?**

PhysicsClient already has a charger (`charger_w`), a charge taper and an
"undersized charger drains the pack while plugged in" rule. It treats the
charger's rating as what the laptop takes. This item adds the device side
of the contract: a floor (27 W) below which the laptop does not charge, and
a ceiling (53 W) above which a bigger charger is just a bigger charger.

## Motivation

- Chargers are being unbundled; a buyer who reads "charges at 27 - 53W"
  needs to know whether their 30 W phone brick, 45 W tablet charger,
  65 W laptop brick or DCI-282's 100 W GaN adapter is the right one.
- It gives PhysicsClient a 15 W-class business laptop. Its two current
  product personalities are a gaming laptop and a workstation (`product`
  is `"alienware" | "promax"`), and every preset charger is 100 W or more.
- The turbo lesson is sharp on this part: Intel lists the Core 7 150U at
  15 W base and 55 W maximum turbo, more than the laptop's 53 W ceiling on
  its own, so even the biggest charger cannot carry a full turbo burst
  without the pack.

## Current state

- Not modeled on either branch: no match for "PV14250" or "14 Essential"
  on `add-ai-factory-twins` or `main`, nor in this catalog or
  `future_enhancements/`. `DellPro14Premium` mentions only "vPro
  Essentials"; DCI-222 covers the Dell Pro 14 Plus.
- `PhysicsClient/backend/app/engine.py` (lines about 260 to 292 at
  `5a22ed8`): if `system_w <= charger_w` the surplus charges the pack at up
  to `charge_rate_max_w` (90 W, estimate) with a linear taper above
  `charge_taper_pct` (80 %); otherwise the pack covers the deficit.
- `PhysicsClient/backend/app/models.py`: `DeviceConfig` has `charger_w`,
  `battery_wh`, `cpu_pl1_w`; `Product = Literal["alienware", "promax"]`.
- DCI-282 (Proposed) adds the 100 W GaN adapter's own losses; DCI-157 and
  DCI-212 add Pro Max presets on fixed adapters. None model a device-side
  charging window.

## Facts (dell.com and intel.com, read 2026-12-14)

From Dell's product pages for the Dell Pro 14 Essential, model PV14250:

| Fact | Value | Source |
|---|---|---|
| Processors | Intel Core 7 150U (10 cores, up to 5.4 GHz); Intel Core 5 120U (10 cores) | dell.com/en-uk and /en-us product pages |
| Battery | 4-cell, 54 Wh integrated (UK page; the US page also lists a 4-cell 64 Wh option) | same |
| Charging | "This device charges at 27 - 53W"; "Charger not included" | dell.com/en-uk product page |
| Display | 14.0-inch FHD+ 1920 × 1200, 300 nits (US page) or 400 nits (UK page) | same |
| Weight | 1.56 to 1.65 kg (UK page); 1.54 kg (US page) | same |
| Ports | 1× USB-C 3.2 Gen 2 with DisplayPort and Power Delivery, 2× USB-A 5 Gbps, HDMI 1.4, a separate power-adapter port | dell.com/en-us product page |
| Price | from £1,022.21 (UK, build your own) | dell.com/en-uk product page |
| Core 7 150U power | Processor Base Power 15 W, Maximum Turbo Power 55 W, Minimum Assured Power 12 W | intel.com product specifications |

Availability note: on 2026-12-14 the US page showed this model as
"Unavailable" with no price; the UK page offered it for sale. The twin's
copy should name the UK listing as the source of the price and the
charging window.

Open questions to settle by reading, not guessing: what the laptop does
with a charger under 27 W (no charge, or a "slow charger" warning and a
trickle); whether the 53 W is measured at the USB-C port or into the pack;
and what the power-adapter port accepts. The twin must not fill these in.

## Proposed design

### Model changes (all defaults keep today's behaviour)

`DeviceConfig` gains `sink_min_w: float | None` and `sink_max_w: float |
None`. In the charging branch:

```
if sink_min_w is not None and charger_w < sink_min_w:   # refused contract
    available = 0          # behaviour flagged until Dell's manual confirms it
else:
    available = min(charger_w, sink_max_w or inf)
```

and the existing rules then run on `available` instead of `charger_w`.
`Product` gains `"pro"` with a 14-inch business chassis budget, or the
preset reuses `"promax"` as DCI-157 did and says so (decide in step 1).

### Numbers (scratch script, engine's rules, every load an estimate)

Pack 54 Wh, start 10 %, taper above 80 % as the engine has it,
`charge_rate_max_w` 90 W:

| Charger | System at 6 W (idle) | 9 W (office) | 20 W (sustained work) |
|---|---|---|---|
| 27 W | 1.8 h to 80 % | 2.1 h | 5.4 h |
| 30 W | 1.6 h | 1.8 h | 3.8 h |
| 45 W | 58 min | 63 min | 91 min |
| 65 W | 48 min | 52 min | 69 min |
| 100 W | 48 min | 52 min | 69 min (capped at 53 W) |

- **From 65 W up the charger makes no difference**: the 53 W ceiling binds.
- **From 45 to 65 W saves 10 to 22 minutes**; below 45 W the charger, not
  the pack, sets the time.
- **Turbo on any charger**: a 55 W processor burst plus about 10 W for
  the rest of the laptop (estimate) is about 65 W against at most 53 W in,
  so the pack supplies about 12 W even on the 100 W adapter and about 38 W
  on a 27 W brick. Turbo is short, so this is a dip on the gauge, not a
  flat battery; the sustained limit this chassis sets is not published
  and stays an estimate.

### Presets and scenario

- Config presets `PV14_C7_54WH` (Core 7 150U, 54 Wh) on chargers of 30,
  45, 65 and 100 W (the 100 W one names DCI-282's adapter when that lands).
- Guided scenario "The charger in the drawer": the same office workload
  and a 30-second turbo burst on four chargers, with the questions "Which
  charger is enough?" and "Why does the 100 W one not charge faster?".
- One `set-charger` event at 20 W to show the floor (with the behaviour
  under 27 W labelled as unconfirmed until read).

## Implementation steps

1. Read the PV14250 owner's manual's power-adapter and battery sections
   (the support page returned no content to a fetch; open the PDF), Dell's
   USB-C charging support article for "slow charger" behaviour, and
   confirm the 64 Wh option is still sold. Record each source in
   `PhysicsClient/sources.json`.
2. Add `sink_min_w`/`sink_max_w` with a property test: with both `None`
   every existing golden trace is byte-identical.
3. Write the presets and the scenario; pin the table above in a test
   (within one minute) using the engine's charging loop.
4. Add the "charging window" to `DeviceView`'s power path: a bar from 0 to
   the charger's watts with the 27 to 53 W band shaded and the system draw
   as a tick.
5. Add the product to `ProductGallery` with the UK price and its date.

## Acceptance criteria

- On the 65 W and 100 W chargers the charge curves are identical.
- Office load on 30 W reaches 80 % in 108 ± 2 minutes from 10 %.
- A 30-second 55 W turbo on the 100 W charger shows battery discharge of
  about 12 W for its duration.
- Every value in the facts table cites its page and read date; every load
  figure is marked estimated.

## Effort estimate with reasoning

L (about 1 to 1.5 days): a model change in a twin with goldens and
property tests, four presets, a guided scenario, one drawing addition and
the reading of the manual and charging articles.

## Risks

- Dell's two country pages disagree on brightness and battery options;
  the twin must cite the page each value came from.
- The 27 W floor's behaviour is the most interesting part of the lesson
  and the least documented; if the manual does not say, the scenario must
  present it as unknown.
- US availability: the model may be leaving Dell's US store. If the UK page
  also goes, mark the item Suspended rather than modelling a withdrawn
  product as current.

## Status history

- 2026-12-13: Proposed (20:00 ET slot). Product pages on dell.com (en-uk and
  en-us) and Intel's 150U specification page read 2026-12-14 UTC; the
  owner's manual's specification page returned no content. Charge times
  from a scratch run of the engine's charging rules.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
