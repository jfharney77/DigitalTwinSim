# DCI-217 Dell Pro Rugged 13 (RA13250, and its PR713260 "Extreme" refresh) as DellProRugged14's fully rugged sibling: the same 53.5 Wh pack, a second bay that ships with either a pack or a blank airbay cover, and a 1,400-nit panel, so the one-pack build loses power 4.6 hours into the Rugged 14's shift while the two-pack build with spares still never turns off

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

`DellProRugged14` argues that a rugged laptop with two hot-swap bays never
has to turn off. Dell's smaller, fully rugged machine, the **Dell Pro
Rugged 13**, uses the same 3-cell 53.5 Wh pack, but Dell sells it with the
second bay holding either a pack or a blank cover ("airbay cover options"
in Dell's configurator). That makes it the natural counterfactual the
Rugged 14 twin only simulates: the same shift run by a buyer who chose
the cover.

Running the Rugged 14 twin's own schedule with the Rugged 13's brighter
panel (estimate below):

| Build | Outdoor load | Shift demand | Result |
|---|---|---|---|
| Rugged 14, two packs and two spares (today's twin) | 17.0 W | 118.4 Wh | 0 interruptions |
| Rugged 13, two packs and two spares | 18.1 W | 119.6 Wh | 0 interruptions (pack A hands over at 4.4 Wh, B ends its stint at 3.9 Wh) |
| Rugged 13, one pack, airbay cover | 18.1 W | 119.6 Wh | power lost at 275.0 min (4.58 h), 13.1 min into the second outdoor stretch; 66.1 Wh unserved |
| Rugged 14 one-pack counterfactual (same rule) | 17.0 W | 118.4 Wh | power lost at 278.6 min (4.64 h), 16.7 min into the same stretch; 64.9 Wh unserved |

At the outdoor load alone one pack lasts **2.95 h** on the Rugged 13
against **3.15 h** on the Rugged 14; dimming the Rugged 13 to 1,100 nits
brings it to 16.3 W and back above the Rugged 14.

## Motivation

The catalog has the Rugged 14 (twin) and the Rugged 12 tablet mentioned,
but no Rugged 13 anywhere on either branch. The airbay option turns the
Rugged 14 twin's `run_shift(with_spares=False)` counterfactual into a real
product decision a buyer makes in the configurator, and the 1,400-nit
panel shows that the brightest screen is also the biggest single load
outdoors.

## Current state

- `DellProRugged14/backend/app/engine.py` (on `add-ai-factory-twins`
  `5a22ed8`): `PACK_WH_FULL` 53.5, `_SUN` 5 / 7.5 / 4.5 W (1,100 nits +
  5G, illustrative), `_CAB` 4.5 / 2.5 / 1.5 W, boot 26 W for 25 s; the
  schedule's durations read from the trace (25 s, 3 h, 80 min, 10 s,
  60 s, 20 s, 90 min, 160 min, 70 s, 20 s, 150 min). Delivered 118.4 Wh.
- No `DellProRugged13` directory, preset or catalog row exists on either
  branch; "Rugged 13", "RA13250" and "PR713260" appear nowhere in the
  catalog.

## Sources (read 2026-12-11)

- **Dell US product page**, Dell Pro Rugged 13 (RA13250), stored copy
  2026-11-19: Intel Core Ultra 5 135U (12 cores, 15 W); 16 GB LPDDR5x;
  13.3-inch touch FHD, **1,400 nits**, passive pen; **3-cell 53.5 Wh
  ExpressCharge battery**; 2.40 kg; 36.5 x 324 x 220 mm; Thunderbolt 4,
  HDMI 2.1, RS-232, RJ45 and an optional I/O bay; configuration shown
  at $5,038.00. No IP rating, drop height or temperature range on the
  page.
- **Dell New Zealand product page**, same model: marked no longer
  available there; its configurator lists the battery "with airbay cover
  options" and processor options up to the Core Ultra 7 165H (28 W).
  The page's tech-spec block is headed with another model, so only the
  battery line is used, and the second-bay reading must be confirmed in
  the owner's manual.
- **StorageReview, 1 October 2026** (reported, not Dell): the refresh is
  the **Dell Pro Rugged 13 Extreme, PR713260**, with Core Ultra 5 335,
  5 338H or X7 368H, "supports up to two hot-swappable batteries" of
  53.5 Wh, IP66, transit drops to 1.82 m, operating range **−29 to 63
  °C**, 2.41 kg, on Dell.com "in early October". Notebookcheck repeats
  the same figures. A dell.com page for PR713260 was not found in this
  run.

## Proposed design

1. **`DellProRugged14` gains a model switch**, not a new twin: a
   `model` parameter (`rb14250` default, `ra13250`, `pr713260`) on
   `/api/shift`, with per-model constants in a sourced table
   (`models.py`): panel size, nits, pack count options, starting weight,
   operating range where published.
2. **Panel power by brightness and area** (estimate, labelled): backlight
   watts scale with luminance and panel area at equal efficacy, so
   `display = 7.5 W x (1,400 / 1,100) x (13.3 / 14)^2 = 8.615 W`
   outdoors; in the cab the panel runs at the same few hundred nits, so
   only area scales it (2.256 W, cab load 8.256 W). Boot stays 26 W.
   Compute and radio stay the Rugged 14 twin's illustrative figures,
   labelled as such.
3. **`second_bay: "pack" | "airbay"`** on the shift. With `airbay` the
   handover steps have no second pack to hand to: the ledger runs one
   pack to empty and `powerInterruptions` becomes 1 with the unserved
   watt-hours on the step where it happens. The existing invariant "the
   machine never turns off" stays true for every build with two packs.
4. **Catalog and anatomy rows** for both Rugged 13 models with every
   figure tagged Dell / reported / estimate, and the PR713260 range
   (−29 to 63 °C) shown as reported until a Dell page confirms it.
   DCI-218's cold-weather model is where that range gets used.

## Implementation steps

1. Read the RA13250 owner's manual battery and "airbay" pages and look
   for a PR713260 page on dell.com; record both in `sources.json`.
2. Add the model table and the panel scaling with a pytest pinning 8.615
   W, 18.115 W outdoors, 8.256 W in the cab and 16.269 W outdoors at
   1,100 nits.
3. Add `second_bay` with pytests: two packs give 119.59 Wh delivered and 0
   interruptions; airbay gives 1 interruption at 16,499 s and 66.09 Wh
   unserved; the Rugged 14 airbay counterfactual 16,716 s and 64.90 Wh.
4. Model picker and a "second bay" toggle in `ShiftControls.tsx`; the
   counters already show interruptions and unserved watt-hours.

## Acceptance criteria

- The default trace is unchanged field for field (golden digest).
- Every Rugged 13 constant carries its source and read date; the panel
  watts say "estimate: scaled from the Rugged 14 twin by nits and area".
- With `airbay` the trace shows exactly one interruption, at the step and
  second above, and no draw from an empty or open bay.

## Effort estimate with reasoning

L, about a day and a half: a model table, one scaling rule, a bay option
threaded through an existing ledger and its invariants, UI controls, and
the reading of Dell's manual (which may change the second-bay reading).

## Risks

- Whether the 2025 RA13250 takes a second battery at all, or only the
  cover, is inferred from the configurator line; the manual decides.
- The panel estimate ignores efficacy differences between the two panels;
  if Dell publishes either panel's power, use it.
- The PR713260 figures are a reviewer's report of Dell's launch; keep
  them labelled until dell.com shows the model.

## Status history

- 2026-12-11: Proposed (12:00 ET slot). Dell US page (stored copy
  2026-11-19) and Dell NZ page read 2026-12-11; StorageReview and
  Notebookcheck read 2026-12-11 (stored copies). `DellProRugged14`
  README and `engine.py` read on `add-ai-factory-twins` 5a22ed8; the
  shift tables from running the unchanged engine's schedule through a
  scratch ledger.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
