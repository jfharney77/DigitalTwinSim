# DCI-259 An office day on DellAlienwareOLED39, light theme against dark: at a 200-nit page the twin's own model gives 110.5 W against 41.1 W and 1,384 against 274 nit-hours a day, so a light theme spends the wear budget about five times faster (8.7 years of working days against about 44) and costs about 139 kWh a year more; and a light page asked for 400 nits is held at 323 by the limiter while the dark one keeps its 1,300-nit ceiling (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The OLED39 twin's idea is "every pixel is its own light": no backlight,
so black is free, power is an electronics floor plus a sum over lit
pixels, and wear is booked in nit-hours. Its trace is a gaming session.
The most common thing people do on a 39-inch monitor, though, is office
work, and the twin's own model answers the obvious question about it
without new physics: what does a light theme cost against a dark one?

Using the twin's constants (`WATTS_PER_AVERAGE_NIT` 0.5,
`ELECTRONICS_ON_W` 24, `LIMITER_CURVE`, `WEAR_BUDGET_NIT_HOURS`
3,000,000) and two office pictures:

- **Light theme:** 85 % of the screen a white page, 15 % text and chrome
  at a tenth of the page's luminance.
- **Dark theme:** 15 % light text and UI at the same luminance, 85 % a
  near-black background (5 nits at a 200-nit setting, 3 at 120).

| Picture | Limiter ceiling | Average nits | Light W | Panel W | Nit-hours per 8-hour day |
|---|---|---|---|---|---|
| Light, 200 nits | 465 | 173.0 | 86.5 | 110.5 | 1,384 |
| Dark, 200 nits | 1,300 | 34.2 | 17.1 | 41.1 | 274 |
| Light, 120 nits | 697 | 103.8 | 51.9 | 75.9 | 830 |
| Dark, 120 nits | 1,300 | 20.6 | 10.3 | 34.3 | 164 |
| Light, 400 nits asked | 323 | 277.3 | 138.6 | 162.6 | 2,218 |

(Computed with the twin's limiter algorithm, a bisection on the
ceiling, re-implemented from `engine.py` because the branch head is
missing `app/aging.py`, which `engine.py` imports.)

What it shows:

1. **Power:** at 200 nits, dark saves 69.4 W, about 139 kWh over 250
   eight-hour working days.
2. **Wear:** the budget of 3,000,000 nit-hours lasts about 2,170
   working days on the light theme (about 8.7 years) and about 10,950 on
   the dark theme (about 44 years). The twin's DCI-143 aging law, where
   aging grows faster than brightness, would widen that gap.
3. **The limiter:** a white page asked for 400 nits gets 323. The dark
   theme never meets the limiter, so its highlights keep the full
   1,300-nit ceiling. That is the brightness "pumping" people notice
   when a large white window opens, explained by one curve.

## Motivation

- It applies the twin's lesson to the use most buyers will have.
- The three results are each one sentence, and each changes a choice a
  user can make today (theme, brightness).
- It needs no new constants beyond the two office pictures.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellAlienwareOLED39/backend/app/engine.py`: `PEAK_NITS` 1,300,
  `FULL_FIELD_NITS` 300, `WATTS_PER_AVERAGE_NIT` 0.5, `ELECTRONICS_ON_W`
  24, `LIMITER_CURVE` (five points, the ends reported, the middle
  illustrative), `WEAR_BUDGET_NIT_HOURS` 3,000,000 (illustrative),
  `limit()`, `drive()`, scenes for dark, white, arena and HUD.
- `engine.py` imports `aging` (DCI-143), which is not committed at the
  head, so the backend does not import from a fresh copy (DCI-234).
- No office scene, no theme comparison.

## Proposed design

1. **`backend/app/office.py` (pure):** `office_picture(theme,
   page_nits)` returning `Content` for the two themes;
   `office_day(theme, page_nits, hours)` running `drive()` and booking
   nit-hours; `years_to_budget(nit_hours_per_day, days_per_year)`.
2. **`GET /api/office?nits=`** returning both themes side by side, plus
   the 400-nit light case to show the limiter.
3. **Page section** on the session page: two mini monitors (one light,
   one dark), panel watts and nit-hours per day as bars, years to budget,
   and the limiter ceiling for each.
4. **Copy:** all watts and wear figures are the twin's illustrative
   model; the theme pictures are assumptions shown on the page.

## Implementation steps

1. Commit `app/aging.py` first (see DCI-234) so the backend imports.
2. Write `office.py` and tests: the dark theme draws less than the light
   one at every brightness; panel watts equal light plus 24 W; the light
   400-nit case is limited below 400; years monotonic in nit-hours.
3. Add the endpoint and the page section; pin the table above in a
   golden.
4. One tour beat after `hud`: "the same panel at work".

## Acceptance criteria

- The table reproduces from the twin's own `drive()`; no figure is typed
  in the frontend.
- The gaming trace and its golden are unchanged.
- Every assumed picture fraction and luminance is shown on the page.

## Effort estimate with reasoning

M (about 3 to 4 hours): a thin module over the existing limiter and
emission model, one endpoint and one page section.

## Risks

- The theme pictures are simplifications; real pages vary. The page
  should let the reader change the white fraction.
- The wear budget is the twin's illustrative figure, not a panel rating;
  the years are for comparison only.
- Uniform pictures spread wear evenly; static taskbars would concentrate
  it (the HUD lesson), which this item leaves to the existing trace.

## Status history

- 2026-12-12: Proposed (20:00 ET slot). Constants read from
  `DellAlienwareOLED39/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); the table is this item's computation with the twin's
  limiter re-implemented; the office pictures are assumptions.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
