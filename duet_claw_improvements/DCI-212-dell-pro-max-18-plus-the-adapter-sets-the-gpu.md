# DCI-212 Dell Pro Max 18 Plus (MB18250) in PhysicsClient: Dell's default 165 W adapter under a 175 W RTX PRO 5000 and a 55 W Core Ultra 9 285HX, where the unchanged engine drains the pack at 69.5 W while plugged in and empties it in 73 minutes, and the 280 W adapter, a $10 option, covers even the 266 W peak

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

Add Dell's 18-inch mobile workstation, the **Dell Pro Max 18 Plus**
(model MB18250), to `PhysicsClient` as two configuration presets: the top
GPU on Dell's default 165 W adapter, and the same machine on the 280 W
adapter Dell sells for $10 more. The lesson: on the largest Pro Max, the
part that decides whether the top GPU can run flat out while plugged in
is the adapter in the box, not the GPU or the cooling.

Running the unchanged PhysicsClient engine with Dell's and Intel's
figures (CPU 55 W, GPU 175 W, 96 Wh, 64 GB, two drives) at full load in a
22 °C room:

| Adapter | Steady system draw | Peak | Pack while plugged in |
|---|---|---|---|
| 165 W (Dell's default) | 234.5 W (CPU 48.4, GPU 154.0, base 24, fans 8.1) | 266.3 W | drains at 69.5 W; empty at 4,395 s (73 min) |
| 280 W (+$10 on dell.com) | 240.0 W | 266.3 W | never drains |
| none (unplugged) | 240.0 W at 10 min | 266.3 W | shuts down at 1,282 s (21 min), 2 % left |

The run also exposes an engine gap: on the 165 W adapter the engine keeps
drawing 69.5 W from the pack after it reaches 0 % (4,400 s to the end of
the run), while unplugged it shuts down at 2 %. A plugged-in machine with
an empty pack must cap itself to the adapter; this item adds that rule.

## Sources

- **Dell Pro Max 18 Plus spec sheet** (delltechnologies.com, read
  2026-12-11): Intel Core Ultra 5 245HX, Ultra 7 265HX, Ultra 9 285HX,
  each "55 W"; NVIDIA RTX PRO 1000, 2000 (8 GB), 3000 (12 GB), 4000
  (16 GB) and 5000 Blackwell (24 GB GDDR7); 18" QHD+ 120 Hz, 500 nits,
  100 % DCI-P3; 6-cell 96 Wh battery, ExpressCharge Boost; 165 W and
  280 W USB Type-C adapters; from 3.25 kg; 402 × 279.95 mm, 19.56 mm rear,
  31.70 mm peak; up to 256 GB CAMM2; "three fans, stacked GPU/CPU
  architecture". No GPU wattage is listed.
- **dell.com US configuration page** for the MB18250 (stored copy
  retrieved 2026-12-09): from $4,190.00; RTX PRO 5000 Blackwell +$3,560;
  165 W USB-C adapter as the default and 280 W USB-C +$10; 96 Wh battery,
  long-lifecycle option +$20. No GPU wattage, no thermal figures.
- **Intel ARK, Core Ultra 9 285HX** (read 2026-12-11): base power 55 W,
  maximum turbo power 160 W, minimum assured power 45 W, maximum
  operating temperature 105 °C.
- **StorageReview** review of the Pro Max 18 Plus with RTX PRO 5000
  (12 September 2025, modified 2026-10-29): the GPU configured with a
  175 W power limit; PCMark battery test 3 h 39 min. This is a reviewer's
  reading, not Dell's; the 175 W is used as the preset's GPU limit and
  labelled so.

Not on Dell's pages read: GPU power, total system power, how the firmware
shares power between CPU and GPU, and what the machine does when the
adapter is short. Note that USB Power Delivery 3.1's extended power range
tops out at 240 W (48 V at 5 A); how Dell's 280 W USB-C adapter goes past
that is a question for step 1, not a claim here.

## Motivation

`PhysicsClient` has four laptop presets (`presets.py`): Alienware 16 on
240 W, Alienware 18 on 330 W, and the Pro Max 16 Plus twice on 280 W.
DCI-157 adds the Pro Max 14 on 100 W and 130 W, the small end. The
18 Plus is the large end, and the more surprising one: its default
adapter is smaller than its GPU's limit alone. The `undersized-charger`
scenario shows this with a synthetic 180 W brick; this item makes it a
real Dell order screen with a $10 decision. "Pro Max 18 Plus" and
"MB18250" match nothing on `main` or `add-ai-factory-twins` except one
`DellProMaxPlus` catalog entry that calls the 18-inch a reported option
for the NPU card (searched 2026-12-11).

Battery claim as watts, in the style of DCI-207: StorageReview's 3 h 39 min
on 96 Wh is an average of 26.3 W.

## Current state

- `PhysicsClient/backend/app/presets.py`: `DeviceConfig` with
  `cpu_pl1_w`, `gpu_tgp_w`, `battery_wh`, `charger_w`; `PROMAX_GPU`
  (55 W, 115 W, 96 Wh, 280 W) is the nearest preset.
- `PhysicsClient/backend/app/engine.py`, `simulate()`: when
  `system_w > charger_w` the pack covers the difference
  (`batt_out = system_w - charger_w`) and `energy_wh` is clamped at 0,
  but nothing caps `system_w` once the pack is empty.
- `constants.py`: `fan_count_laptop` is 2; the 18 Plus has three fans.
  `base_laptop_w` plus RAM and drive terms gives 24 W here.

## Proposed design

- Two presets: `promax18-165` (55 / 175 / 96 Wh / 165 W) and
  `promax18-280` (same, 280 W), paired with `compare_preset_id`, blurbs
  citing Dell's order page.
- A `fan_count` field on `DeviceConfig` (default from the constant), set
  to 3 for the 18 Plus.
- **Empty-pack rule** in the supply step: when plugged in, short and the
  pack at its reserve (the 2 % unplugged shutdown already uses), scale
  CPU and GPU demand so `system_w <= charger_w`, record `pl_state =
  "adapter-limited"`. The GPU's sustained figure on 165 W then follows
  from the allocator (the twin's own number, labelled; a hand estimate is
  165 − 55 − 24 − fans ≈ 80 W, about 46 % of 175 W).
- A guided scenario `adapter-in-the-box`: same job on both presets for an
  hour; question "How long does the 165 W machine hold full speed, and
  what does it run at afterwards?"

## Implementation steps

1. Read the 18 Plus owner's manual and Dell's adapter page for the
   280 W adapter's USB-C mode and any stated behaviour when the adapter
   is undersized; record in the scenario's sources.
2. Add `fan_count` and the two presets; tests pin 165 / 280, 96 Wh and
   the 55 W and 175 W limits with their sources.
3. Add the empty-pack rule; tests: at full load on 165 W the pack empties
   at 4,395 s (±1 %) and afterwards `battery_discharge_w == 0` and
   `system_w <= 165`; on 280 W `min_battery_pct == 100`; unplugged
   shutdown time unchanged at 1,282 s.
4. Add the scenario and an explain entry for the 26.3 W reading of the
   battery test.
5. Re-pin golden digests only for traces the empty-pack rule changes
   (the `undersized-charger` scenario if its pack empties) and say so.

## Acceptance criteria

- Every Dell figure carries its source; 175 W is labelled as
  StorageReview's reading.
- The 165 W preset shows the pack draining while plugged in and then the
  machine capped at the adapter; the 280 W preset never drains.
- No step of any trace draws from a pack at 0 %.
- Existing presets' traces are unchanged unless their pack empties.

## Effort estimate with reasoning

L: two presets and a field are quick, but the empty-pack rule touches the
supply step every laptop trace runs through, the scenario needs prose at
reading levels, and the sourcing for the adapter behaviour needs a manual
read. About a day.

## Risks

- Dell may cap the GPU in firmware on the 165 W adapter from the start
  rather than drain the pack; the twin cannot know without the manual or
  a measurement. If step 1 finds Dell's rule, use it in place of the
  drain-then-cap rule.
- 175 W is one reviewer's reading of one unit's configured limit.

## Status history

- 2026-12-11: Proposed (08:00 ET slot). Dell's spec sheet and Intel ARK
  read 2026-12-11, dell.com configuration page from a stored copy dated
  2026-12-09, StorageReview's review read 2026-12-11. Engine figures from
  running the unchanged `PhysicsClient` engine on `add-ai-factory-twins`
  5a22ed8.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
