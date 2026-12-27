# DCI-085 PhysicsData's days-to-full that knows when it is wrong: a short-window check, a range, and an expansion that does not read as "never full" for a week

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsData's AIOps half forecasts days-to-full from a straight line fitted
over the last 168 hours of array fill. The twin teaches, on purpose, that
this forecast is "confidently wrong for one window after every change". It
does not teach what a real console does about it: notice the change and
say so. And it has one failure that is not a lesson but an artefact: when
capacity is **expanded**, fill drops from about 75 % to about 41 %, the
168-hour line through that drop has a negative slope, and the forecast
reads 999 days ("never full") for the next week while the array is in fact
filling at the same rate as before, about 23 days from full.

This item keeps the 168-hour forecast as the headline and adds:

1. a **24-hour check fit**; when the two disagree by more than a ratio, the
   console reports a **range** and the words "the fill rate changed";
2. **level shifts are not slopes**: a capacity event restarts the fit window
   at the event, so an expansion never reads as negative growth.

## Motivation

Run on `add-ai-factory-twins` at `8a5be8a` while writing this spec, on the
`days-to-full` guided scenario (720 h; `inject-capacity` at 48 h doubles the
fill rate; `expand-capacity` at 240 h). Columns: the engine's 168-hour
forecast, its own `forecast_error_days`, and a 24-hour fit computed the same
way from the trace's `array_fill_pct`:

| t (h) | Fill % | 168 h forecast (days) | Engine error (days) | 24 h fit (days) |
|---|---|---|---|---|
| 36 | 55.46 | 148.5 | 0.0 | 152.4 |
| 72 | 58.20 | 39.3 | 22.6 | 16.8 |
| 120 | 63.20 | 22.5 | 7.7 | 14.8 |
| 168 | 68.20 | 16.8 | 4.1 | 12.8 |
| 216 | 73.20 | 10.7 | 0.0 | 10.7 |
| 252 | 41.95 | 999.0 | 975.8 | 999 |
| 264 | 43.20 | 999.0 | 976.3 | 22.8 |
| 336 | 50.70 | 999.0 | 979.3 | 19.8 |
| 396 | 56.95 | 999.0 | 981.8 | 17.3 |
| 408 | 58.20 | 16.7 | 0.0 | 16.8 |

- After the demand change the 24-hour fit is right within a day (16.8 days
  at t = 72 h against a true 16.7) while the headline says 39.3. The
  disagreement itself is the signal a console would use.
- After the expansion the headline reads "never" for 156 hours with an
  error the engine records as 975 to 982 days. The engine's error gauge is
  pinned at its ceiling for that week, which teaches nothing about
  forecasting; it is the fit straddling a step.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsData/backend/app/engine.py` lines 184 to 196: appends `(t, fill)`
  to `fill_history`, takes the points newer than `forecast_window_h` (168,
  estimate), uses the **first and last** point of the window as the slope
  (not a least-squares fit), and returns 999 when the slope is at or below
  0.01 %/day. `forecast_error_days = |forecast − true|` with
  `true = (100 − fill) / fill_rate_day`.
- `expand-capacity` (lines 133 to 139) lowers `array_fill` and logs
  "Capacity expanded — the forecast bought the time to do this"; nothing
  tells the forecast that the drop was capacity, not consumption.
- The `forecast-lag` explain entry states `lag = the window`; the
  `days-to-full` scenario runs the outage and averted branches.
- `SimState` carries `daysToFullForecast`, `forecastErrorDays` and
  `arrayFillPct`; the `forecast` map region is coloured by
  `min(100, error × 10)`.

## Proposed design

### 1. The check fit and the range

Compute a second slope over `forecast_check_window_h` (24, estimate) with
the same first-and-last rule. Let `d_long` and `d_short` be the two
forecasts. The console reports:

```
if both finite and max(d_long, d_short) / min(d_long, d_short) > forecast_disagree_ratio (1.5):
    status = "rate-changed"; range = [min, max]; headline = d_long (unchanged)
else:
    status = "steady";       range = [d_long, d_long]
```

The headline stays the long-window figure, so the existing "confidently
wrong" lesson stays visible; what changes is that the console now says it
is unsure and by how much. On the fixture, t = 72 h reads "39.3 days (the
fill rate changed: 16.8 to 39.3)"; t = 216 h reads "10.7 days".

New `SimState` fields: `daysToFullCheck`, `forecastStatus`
(`"steady" | "rate-changed" | "rebaselined"`), `daysToFullLow`,
`daysToFullHigh`.

### 2. A capacity event restarts the window

On `expand-capacity` (and on any future event that changes the array's
size rather than its consumption), the engine records `rebaseline_t = t`;
both fits use only points with `t > rebaseline_t`. Until two points exist
after the event, the forecast carries forward the last pre-event *slope*
applied to the new headroom, and `forecastStatus = "rebaselined"`. On the
fixture, t = 252 h then reads about 23 days (the truth is 23.2) instead of 999, and
`forecastErrorDays` stays small through the week after the expansion.

The bend in the long-window forecast after the **demand** change is kept:
that is a real rate change and the lesson of the scenario.

### 3. Scoring the console

Add one score to the existing precision, recall and MTTD set:
`rateChangeDetectH`, the hours between a demand change and the first tick
with `forecastStatus = "rate-changed"`. On the fixture it is expected to be
under 24 h (the check fit needs a day of evidence; the exact value is
pinned once built).

### UI

The forecast tile shows the range as a bar with the headline marked, the
status in words, and on `rebaselined` the note "capacity changed: fit
restarted". The `forecast` map region keeps its error colour.

## Implementation steps

1. Constants `forecast_check_window_h` (24) and `forecast_disagree_ratio`
   (1.5), each labelled an estimate with a one-line reason.
2. Engine: the second fit, the range and status, the rebaseline on capacity
   events, the new score. Keep the first-and-last slope rule so the long
   forecast's numbers on every other scenario are unchanged.
3. Tests: the fixture table's 168-hour column unchanged at t = 36, 72, 120,
   168 and 216; `forecastStatus == "rate-changed"` at t = 72 with range
   [16.8, 39.3]; after t = 240 the forecast is finite and within 2 days of
   the truth at every tick; `rateChangeDetectH <= 24`.
4. Golden digests: `days-to-full` and `forecast-lag` change on purpose
   (new fields, and the post-expansion week); every other scenario's digest
   is unchanged. Say so in the commit.
5. Narration: re-pin the numbers in `days-to-full` and add one sentence to
   `forecast-lag` saying a console can detect its own lag by comparing
   windows. UI tile and README line.

## Acceptance criteria

- On `days-to-full`, no tick after the expansion reports 999 days; the
  forecast error stays under 2 days from t = 252 h on.
- At t = 72 h the console reports "rate-changed" with a range of 16.8 to
  39.3 days and the unchanged headline of 39.3.
- Every scenario without a capacity event reports the same
  `daysToFullForecast` as today at every tick.

## Effort estimate with reasoning

M, about 4 hours: a few lines of engine logic and three fields (1.5 h),
tests and digests (1.5 h), UI tile and narration (1 h). The thinking was the
diagnosis above; the build is small.

## Risks

- A short window is noisy on real telemetry. The twin's fill is noise-free,
  so the check fit is exact here; the explain entry says a real console
  needs a noise-aware test (a CUSUM on residuals) and that the ratio rule is
  the teaching version.
- Restarting the window on capacity events needs the engine to know which
  events change capacity. Today there is one (`expand-capacity`); a future
  "delete data" event would also be a level shift and must be added to the
  same list.
- The 999 week might have been deliberate. Nothing in the narration or tests
  says so (the narration only claims the forecast "bought the time"), but
  John should confirm before the digest changes.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py` and `presets.py` read
  on `add-ai-factory-twins` at `8a5be8a`; the table comes from running the
  `days-to-full` scenario on that branch and fitting the 24-hour column from
  its own fill trace while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend forecastRange.ts and ForecastTile.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
