# DCI-249 The cable sets DellPro5Micro's USB-C budget: the 100 W option needs a 5 A cable, an ordinary 3 A cable caps it at 60 W so only the idle and boot steps fit (the loaded step is about 26 W over), and even on the right cable the allowed voltage drop and supply tolerance leave 6 to 11 W of headroom, not the 15 W the twin implies (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The Pro 5 Micro twin's idea is "the brick is the budget": a 90 W barrel
adapter, a five-term power ledger per step, and `overBudgetWatts` that
exists to be 0 (85 W at the `loaded` step, headroom 5 W). Its README
adds that a 100 W USB Type-C adapter is offered at the same price, that
the rear Type-C port takes 100 W so "a monitor can be the adapter", and
tests that "the 100 W USB-C adapter changes headroom by 10 W and nothing
else".

On USB-C that sentence leaves out the cable. Under USB Power Delivery,
a source offers more than 3 A only over a cable that identifies itself
as 5 A capable (an electronically marked cable). Over an ordinary 3 A
cable, the same 100 W adapter or monitor offers at most 20 V × 3 A =
60 W. And a 5 A cable is allowed a voltage drop, so the board receives
less than the adapter's label.

| Supply and cable | Most the board can get | idle 12 W | boot 45 W | sustained 70 W | burst 78 W | loaded 85 W |
|---|---|---|---|---|---|---|
| 90 W barrel (twin today) | 90 | fits | fits | fits | fits | 5 W spare |
| 100 W, 5 A cable, 20.0 V | 96.25 | fits | fits | fits | fits | 11.25 W spare |
| 100 W, 5 A cable, 19.0 V | 91.25 | fits | fits | fits | fits | 6.25 W spare |
| 100 W, 3 A cable, 20.0 V | 58.65 | fits | fits | 11.35 W over | 19.35 W over | 26.35 W over |

How the column was computed (estimates to confirm against the specs):

- Cable resistance R = 0.15 Ω round trip, from the USB Type-C cable
  specification's allowed IR drop at rated current (500 mV on VBUS plus
  250 mV on ground at 5 A). Board power at current I is
  V_s·I − I²·R; at the 5 A limit the cable may take 3.75 W.
- 19.0 V is the low end of a ±5 % tolerance on a 20 V fixed supply,
  as the USB PD specification allows a source to deliver.
- On the right cable at 20 V the loaded step draws 4.39 A at the source
  (87.9 W), of which up to 2.9 W heats the cable.

So the 100 W option is worth 1.25 to 6.25 W more headroom than the
barrel at the twin's worst step, not 10 W; on the wrong cable it is
26 W worse. What the Pro 5 Micro does when its USB-C supply offers less
than the load (refuse to boot, throttle, run on and brown out) is
unpublished, and the README already lists "behaviour on a USB-C supply
smaller than 90 W" as unknown. The twin should report the shortfall in
watts and say that, not guess the machine's response.

## Motivation

- It completes the twin's own idea: on USB-C the budget is set by the
  adapter, the cable and the voltage tolerance together, and the cable is
  the part users swap without thinking.
- "A monitor can be the adapter" is the twin's most practical claim, and
  monitors often ship with, or are used with, an ordinary 3 A cable.
- It replaces a hand-typed "+10 W" with arithmetic, and it can be checked
  against the existing ledger with no new step.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPro5Micro/backend/app/engine.py`: `ADAPTER_RATING_W = 90.0`,
  `USB_C_ADAPTER_RATING_W = 100.0`, `ADAPTER_EFFICIENCY = 0.89`,
  `power_ledger(loads, rating)`; step loads sum to 2 (standby), 12
  (idle), 45 (boot), 70 (sustained), 78 (burst) and 85 W
  (loaded).
- README: "The 100 W USB-C adapter changes headroom by 10 W and nothing
  else" (an invariant), "the rear USB Type-C port takes the machine's
  power, so a monitor can be the adapter", and the unknown USB-C
  behaviour below 90 W.
- No cable, PD contract, current limit or voltage tolerance anywhere in
  the twin.

## Proposed design

1. **`backend/app/usbc.py` (pure):** `PdContract(volts, max_amps)`,
   `contract(source_w, cable_amps)` (20 V; current min(source_w / 20,
   cable_amps)), `board_max_w(contract, r_ohm, volts)`,
   `source_power_for(board_w, volts, r_ohm)` (the quadratic root above)
   and `usbc_ledger(loads, contract, r_ohm, volts)` returning the same
   fields as `power_ledger`. Constants tagged `spec` (5 A needs an
   e-marked cable; 3 A otherwise) or `estimate` (R, tolerance).
2. **Supply picker** on the trace page: barrel 90 W; USB-C 100 W on a
   5 A cable; USB-C 100 W on a 3 A cable; a USB-C monitor (65 W or 90 W
   source, with a cable choice). `overBudgetWatts` then reads the chosen
   supply; with the barrel the trace and golden are byte-identical.
3. **Replace the "+10 W" invariant** by one computed from `usbc.py`
   (headroom 11.25 W at 20 V and R = 0.15 Ω), and add the 3 A case's
   26.35 W shortfall as a test the twin is meant to show, not to hide.
4. **Copy:** "the machine's response to a short supply is not published;
   the counter shows how short, not what happens".

## Implementation steps

1. Read the USB Type-C Cable and Connector Specification (cable IR drop
   limits) and the USB PD specification (5 A cable requirement, source
   voltage tolerance) and record both in `sources.json`; adjust R and
   the tolerance if the documents differ from the figures above.
2. Read Dell's Pro 5 Micro Setup and Specifications for the USB-C input's
   stated power and any cable requirement (the README says that page did
   not load before; try the PDF).
3. Write `usbc.py` and tests: the four table rows to 0.01 W, the
   quadratic's inverse, and monotonic shortfall in R.
4. Add the supply picker and the optional `supply` query; re-pin nothing
   for the default.
5. Tour beat after `the-brick-is-the-budget`: "on USB-C, the cable is
   part of the brick".

## Acceptance criteria

- The default barrel trace, its golden and its hero counter are
  unchanged.
- The picker reproduces the table above (or the corrected one, if the
  specs give other limits, with the change noted in the spec).
- No claim about what the Pro 5 Micro does when the supply is short.

## Effort estimate with reasoning

M (about 4 to 6 hours): a small pure module with a closed form, a
picker, and two source readings. The ledger already exists; only the
rating becomes a function of the supply and cable.

## Risks

- The IR-drop and tolerance figures are from memory of the USB
  specifications and must be confirmed before they are pinned.
- Real cables are often better than the allowed worst case; the copy
  should present 96.25 W as the worst case on a compliant cable, not the
  typical value.
- Some monitors negotiate less than 100 W even on a 5 A cable; the picker
  should take the monitor's offer as an input, not assume one.

## Status history

- 2026-12-12: Proposed (12:00 ET slot). Ledger loads, ratings and README
  claims read from `DellPro5Micro` on `add-ai-factory-twins` `5f368ec`;
  the 3 A / 5 A cable rule, the IR-drop allowance and the voltage
  tolerance are this item's working figures from the USB specifications,
  to be confirmed in step 1; every table value is this item's own
  arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
