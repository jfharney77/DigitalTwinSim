# DCI-099 PhysicsData's anomaly detector on real noise: false alarms from the Gaussian tail instead of a 48·k-hour timetable, and a CUSUM that finds a slow drift a third sooner at the same false-alarm rate

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-07

## Summary

PhysicsData's AIOps half scores its anomaly detector against injected
ground truth, and the threshold knob `anomaly_k` (baseline ± kσ) is the
lesson: lower k catches issues sooner and cries wolf more often. Today
neither side of that trade comes from the noise. A false alarm is booked
on a fixed timetable, every `48 · k` hours, and an issue is detected
exactly when its drift `1.2σ × days` passes k, as if the metric had no
noise at all. This item puts a deterministic, seeded Gaussian noise stream
on the metric, lets the threshold detector run on it, and adds a second
detector (CUSUM, with EWMA as the alternative) tuned to the same
false-alarm rate. The twin can then show the real shape of the trade, and
a second lesson: at the same false-alarm rate, a detector that
accumulates evidence catches a slow drift in about 20 hours where the
threshold takes about 30.

## Motivation

The current timetable gets the false-alarm rate wrong in both directions.
For one hourly metric with unit Gaussian noise, the chance one sample
crosses ±kσ is `p = 2(1 − Φ(k))`, so the mean time between false alarms
is `1/p` hours:

| k | p per hour | Real mean time between false alarms | Twin's timetable |
|---|---|---|---|
| 1.5 | 0.134 | 7.5 h | 72 h |
| 2.0 | 0.0455 | 22 h | 96 h |
| 3.0 | 0.0027 | 370 h | 144 h |
| 4.0 | 6.3 × 10⁻⁵ | 15,800 h | 192 h |
| 5.5 | 3.8 × 10⁻⁸ | about 3,000 years | 264 h |

A touchy console at k = 1.5 is ten times noisier than the twin shows; a
deaf console at k = 5.5 never false-alarms in reality but does once per
11 days in the twin. The detection side is wrong the other way: noise
helps a drifting signal cross the line early, so the real threshold
detector is faster than `k / 1.2` days. The knob teaches the right
direction with the wrong numbers, and it cannot teach that a better
detector beats a better threshold.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsData/backend/app/engine.py` around lines 198 to 235: per active
  issue, `signal = days_active × issue_signal_sigma` (1.2σ per day, an
  estimate); flagged when `signal > anomaly_k`. False positives:
  `fp_every_h = int(48 × anomaly_k)`, one benign flag whenever
  `t % fp_every_h == 0`. Precision, recall and MTTD are computed from
  those counts.
- Metric noise elsewhere in the engine is a fixed sinusoid mix
  (`sin(t / 7.3 + channel) · 0.6 + sin(t / 23.1 + 2.7 channel) · 0.4`,
  scaled by `noise_sigma` 1.0), described in the README as deterministic
  by design.
- `models.py`: `anomaly_k` from 1.0 to 6.0, default 3.0. `presets.py`:
  consoles at k = 3, 1.5 ("touchy") and 5.5 ("deaf"); guided scenarios
  `tune-the-detector` (480 h, three issues starting at 48, 120 and
  240 h) and `scored-detection`; `labs.py` grades the knob.

Running `tune-the-detector` at five settings:

| k | Flags | Of which benign | Precision | Recall | MTTD |
|---|---|---|---|---|---|
| 1.5 | 9 | 6 | 33.3 % | 100 % | 31 h |
| 2.0 | 8 | 5 | 37.5 % | 100 % | 41 h |
| 3.0 | 6 | 3 | 50.0 % | 100 % | 61 h |
| 4.0 | 5 | 2 | 60.0 % | 100 % | 81 h |
| 5.5 | 4 | 1 | 75.0 % | 100 % | 111 h |

With real unit noise on one hourly metric over 480 h, the expected benign
flags would be about 64, 22, 1.3, 0.03 and 0.

## The model

1. **Noise.** `n(t, ch) = Φ⁻¹(u(t, ch, seed))`, where `u` is a
   counter-based hash of (t, channel, seed) mapped to (0, 1). The trace
   stays a pure function of the scenario: no global random state, same
   bytes every run, and a `noise_seed` field lets a lab show a second
   draw. A residual autocorrelation option (AR(1) with φ) can come later;
   the first version is white noise, stated in the README.
2. **Threshold detector (today's knob).** Flag when `|x_t| > k`, with a
   re-arm rule (one flag per excursion, re-armed after the metric is back
   inside the band for an hour) so a single bad hour is one alarm.
3. **CUSUM.** `S⁺_t = max(0, S⁺_{t−1} + x_t − κ)`,
   `S⁻_t = max(0, S⁻_{t−1} − x_t − κ)`, flag when either exceeds h, reset
   on a flag. κ = 0.25σ (half the shift the drift reaches in 10 hours),
   h chosen so the in-control mean time to a false alarm (ARL₀) equals the
   threshold detector's `1/p` for the same knob, so the two detectors are
   compared at equal noise cost.
4. **EWMA** (alternative): `z_t = λ x_t + (1 − λ) z_{t−1}`, flag when
   `|z_t| > L σ √(λ / (2 − λ))`, λ = 0.05, L matched the same way.
5. **Scoring** is unchanged: benign flags are false positives, the first
   flag after an issue's onset is a detection.

### Worked numbers

Seeded simulations (Python `random`, 3,000 drifts at 1.2σ per day, ARL₀
from 600 in-control runs; to be re-run with the engine's own generator):

| Knob | ARL₀ (both detectors) | Threshold: mean / p90 time to detect | CUSUM (h) | EWMA (L) |
|---|---|---|---|---|
| k = 3 | about 370 h | 30.4 h / 43 h | 7.93: 20.6 h / 26 h | 2.48: 20.2 h / 26 h |
| ARL₀ = 720 h | 720 h (k = 3.20) | 34.1 h / 46 h | 9.16: 21.9 h / 27 h | 2.76: 21.5 h / 27 h |

The twin today says 61 h at k = 3. At k = 2 the false-alarm interval
(22 h) is shorter than any detection time, so "detections" there are
mostly luck; the lab should say so rather than score them.

## Proposed design

- `detector: "threshold" | "cusum" | "ewma"` in `DataConfig`, default
  `"threshold"`; `noise_mode: "timetable" | "gaussian"`, default
  `"timetable"` so today's traces and golden digests stand until John
  agrees to flip it.
- `PhysicsData/backend/app/detect.py` (pure): the noise hash, the three
  detectors, and `calibrate(detector, arl0)` returning h or L from a
  pinned lookup table (computed once by a tool script, not at run time).
- `SimState` gains `metric_value`, `detector_stat` and `detector_limit`
  so `StripCharts` can draw the metric, the band and the statistic.
- A guided scenario, "same alarms, sooner": k = 3 and CUSUM at equal ARL₀
  on the same seeded run, three drifts, scored side by side.

## Implementation steps

1. Write `tools/make_detector_tables.py`: ARL₀ and time-to-detect by
   simulation with a fixed seed, at least 10,000 in-control runs per
   point; commit the table with its seed and run count.
2. `detect.py` with tests: the hash noise has mean 0 and variance 1
   within 1 % over 10⁶ samples and a lag-1 autocorrelation within ±0.005;
   the threshold detector's empirical false-alarm rate at k = 3 matches
   `2(1 − Φ(3))` within 10 %; CUSUM's ARL₀ matches its table entry within
   10 %.
3. Wire the modes into `engine.py`, keeping `noise_mode = "timetable"`
   byte-identical.
4. Draw the band and statistic in `StripCharts`; update the explain text
   for the knob with the `1/p` formula.
5. Re-grade `tune-the-detector` and `scored-detection` under
   `"gaussian"` in a separate commit, with John's agreement, and regenerate
   the digests.

## Acceptance criteria

- Under `"gaussian"`, benign flags over a long in-control run match
  `run_hours × p` within the binomial 95 % interval for k = 2, 3 and 4.
- At k = 3, the threshold detector's mean detection time on the guided
  drifts is within 15 % of the table (30 h), not 61 h.
- At equal ARL₀, CUSUM's mean detection time is at least 25 % shorter
  than the threshold's on the same seeded runs.
- `noise_mode = "timetable"` leaves every existing trace and digest
  unchanged.

## Effort estimate with reasoning

L, about 1 to 1.5 days: the detectors are a few lines each, but the
tables need long seeded runs, the hash generator needs statistical tests,
two labs must be re-graded and the strip chart gains a layer.

## Risks

- One hourly white-noise metric is a simplification; real AIOps metrics
  are autocorrelated and many are watched at once, which shortens the
  real false-alarm interval further (by the number of metrics). Say which
  is modelled.
- Seeded noise makes two runs of the "same" scenario differ only if the
  seed changes; labs must fix the seed so grading stays deterministic.
- 1.2σ per day is an estimate; the CUSUM advantage depends on drifts
  being slow relative to the noise and shrinks for sudden steps.
- Keep clear of DCI-085 (the days-to-full forecast); this item touches
  only the anomaly detector.

## Status history

- 2026-12-07: Proposed. `engine.py`, `constants.py`, `models.py`,
  `presets.py` and `labs.py` read on `add-ai-factory-twins` at `8a5be8a`;
  the twin's table comes from running `tune-the-detector` at five values
  of k; the tail rates are exact; the detection-time table was simulated
  with short seeded scripts while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/detect.py and tools/make_detector_tables.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
