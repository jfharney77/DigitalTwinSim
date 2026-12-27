# DCI-222 Dell Pro 14 Plus (PB14250) as DellPro14Premium's sibling: one chassis on dell.com in 15 configurations, two Intel families (Core Ultra 200U with DDR5, 200V with LPDDR5X) and only 10 of the 15 labelled vPro, so the same broken update is fixed remotely on 10 builds and ends in a box on 5, and only the 200U laptop build can take the RJ45 port

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

`DellPro14Premium/` models one remote repair of the Dell Pro 14 Premium
(PA14260): an update breaks Windows, IT reaches the management engine
out-of-band over Wi-Fi, repairs the laptop over KVM and hands it back.
Its hero counter `devicesShipped` is 0, and the same steps with no
out-of-band channel (`shippedWithoutOob`) end at 1.

The Dell Pro 14 Plus is the tier below, sold in the same Dell Pro line,
and its dell.com page shows exactly why that counterfactual matters to a
buyer. In Dell's US listing (stored copy read 2026-12-11) the same
chassis comes in 15 configurations on two Intel families:

| Family | Processors listed | Memory listed | vPro label on the card |
|---|---|---|---|
| Core Ultra 200U | Ultra 5 235U, Ultra 7 265U (12 cores) | "16 GB DDR5", "32 GB DDR5" ("1 x 16 GB, DDR5, up to 5600 MT/s" in the spec block) | 3 of 4 |
| Core Ultra 200V | Ultra 5 236V, Ultra 7 266V, Ultra 7 268V (8 cores) | "16 GB LPDDR5X", "32 GB LPDDR5X" | 7 of 11 |

So 5 of the 15 listed builds carry no vPro label. In the twin those are
the laptops for which `reachable()` can never return out-of-band, and the
repair trace ends with `devicesShipped = 1`. The vPro label does not
always cost more: the 236V builds are listed at $1,896 to $2,232 with the
label and $1,926 to $2,102.95 without it; the 266V pair is $2,083
without and $2,311 with it (+$228).

The page also says the optional RJ45 port (1 GbE) is "not configurable on
2-in-1 chassis or with Core Ultra 200V Series CPUs regardless of chassis
type", so a wired network kind exists only on the 200U laptop build.

## Motivation

- The Pro 14 Plus is a current Dell commercial laptop that neither branch
  models (checked: no `PB14250` or "Pro 14 Plus" outside
  `PhysicsClient`'s brand-naming copy, which uses the name as an example).
- It turns the Premium twin's counterfactual into a buying decision: the
  vPro label on a configuration card decides whether the fleet's next
  broken update is fixed remotely or goes in a box.
- It keeps the twin honest about two hardware facts the Premium twin does
  not have to face: a configuration with no vPro, and a wired port that
  exists only on some builds.

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellPro14Premium/backend/app/engine.py`: `reachable(provisioned,
  host_on, os_running, on_ac, network)` with `network` in `wifi` /
  `cellular`; out-of-band needs `provisioned`, Wi-Fi and host power or AC.
  `FLEET = dict(provisioned=True, on_ac=True, network="wifi")`. Running it:
  10 steps, `devicesShipped` 0 throughout, `shippedWithoutOob` 1 from step
  3 (the first out-of-band step) to the end.
- `anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`; frontend
  `PathView`, `RepairControls`, `RepairCounters`.
- DCI-194 (Approved) adds a fleet rescue planner to the same twin. This
  item adds the model choice the planner can later read.

Source for the product: Dell's US product page for the Dell Pro 14 Plus
Laptop or 2-in-1 (spd `dell-pro-pb14250-2-in-1-laptop`, stored copy
2026-12-11): 15 configurations with processor, memory, vPro label and
price; spec block: "3-cell, 55 Wh" battery, "Starting weight: 3.09 lb
(1.40 kg)", 14-inch FHD+ (1920 x 1200) 300-nit panel, two Thunderbolt 4
ports, "Intel Wi-Fi 6E AX211" on the default build, and "Intel vPro
Enabled" under Systems Management. The page does not name an AMT tier,
the adapter wattage, or whether memory is on a module.

## Proposed design

- `DellPro14Premium/backend/app/models_catalog.py` (or a `models` block in
  `catalog.py`): a `LaptopModel` with `id` (`pa14260`, `pb14250`),
  `family` (`200U` / `200V`), `vpro: bool`, `memory` string, `rj45: bool`
  and `source`, and the 15 PB14250 rows transcribed with their dell.com
  strings. One row (`235U`, $1,764) is flagged: its card shows no vPro
  label while the page's spec block for the same build says "235U vPro";
  the twin treats it as unknown and says so.
- `reachable()` gains `vpro: bool = True` and a third network kind,
  `ethernet`. Out-of-band becomes `vpro and provisioned and network in
  oob_networks and (host_on or on_ac)`, where `oob_networks` is `("wifi",
  "ethernet")` only after the manual reading below confirms wired AMT on
  this model; until then `ethernet` is in-band only and a test marks the
  gap as a strict xfail.
- `simulate(model="pa14260", config=None)`: default unchanged (golden
  digest unchanged). With `model="pb14250"` and a config id, the same ten
  steps run with that config's flags; a non-vPro config ends with
  `devicesShipped = 1` and its copy names the card's missing label.
- `/api/repair?model=&config=` and a `ConfigPicker` beside
  `RepairControls`: the 15 rows grouped by family, each with a reachable /
  ships badge, plus a one-line count ("10 of 15 can be repaired
  remotely").

## Implementation steps

1. Read the PB14250 owner's manual and service manual (memory: module or
   soldered on 200U; on-package on 200V; Ethernet; AMT and vPro tiers) and
   Intel's AMT documentation for wired versus wireless power states.
2. Transcribe the 15 rows with their exact strings and the read date;
   test that 10 rows have `vpro=True`, 5 `False`, and that every 200V row
   has `rj45=False`.
3. Extend `reachable()` and add the parametrised truth-table test (vPro
   off always gives no out-of-band; Wi-Fi rule unchanged).
4. Add the `model`/`config` parameters; pin the default golden digest.
5. `ConfigPicker`, copy at the twin's reading levels, and one tour step
   ("the label on the card").

## Acceptance criteria

- Default trace byte-identical to today's golden.
- For every PB14250 config: `devicesShipped` is 0 if `vpro` and 1 if not,
  with all other counters following the existing invariants.
- Every transcribed field carries its dell.com string and read date; the
  235U label conflict is shown, not resolved by guess.
- Nothing in the twin claims memory is soldered or on-package until the
  manual says so.

## Effort estimate with reasoning

L: a second model in an existing twin with a 15-row transcription, one
engine parameter with a truth-table test, an endpoint parameter, a
picker and copy at several reading levels, plus the manual reading that
decides the wired rule. About a day and a half.

## Risks

- Dell's listing changes often; the 15 rows are a dated snapshot and the
  twin must say so.
- "vPro" on a card does not say which tier (Enterprise or Essentials).
  Out-of-band KVM needs AMT; if a listed build is vPro Essentials only,
  its out-of-band abilities differ. The manual reading in step 1 must
  settle this before the badge says "repairable remotely".
- Wired AMT behaviour in sleep and on battery differs from wireless;
  modelling it from memory would be wrong, hence the xfail until read.

## Status history

- 2026-12-11: Proposed (16:00 ET slot). Dell's US PB14250 product page
  read (stored copy 2026-12-11); `DellPro14Premium` README and
  `engine.py` read and run on `add-ai-factory-twins` 5a22ed8. First Dell
  Pro 14 Plus item on either branch.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
