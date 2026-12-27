# DCI-228 How slow ransomware must go to stay under DellPowerScaleCybersecurity's lockout: a rate threshold set so the account's owner is falsely locked out once a year sits at the owner's rare copy bursts (about 1,500 to 2,150 events a window, estimate), so an attacker working at night can encrypt about 34,000 files a night unseen; a night baseline and a daily total cut that to about 1,350 files a day, and the trace's own 40-second signal would lock the owner out on about 200 of 250 working days

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

The DellPowerScaleCybersecurity twin states its limit in words: "an
attack slow enough to stay under the threshold leaves no event". This
item turns that sentence into a model: what threshold a behavioural
detector can afford, what rate that leaves an attacker, and what a
different signal buys. The answer is not intuitive. The threshold is not
set by the owner's average work; it is set by the owner's **rare
legitimate bursts** (unzipping an archive, saving a project folder),
because a false lockout costs the owner up to 48 hours (the twin's
default expiry). An attacker who encrypts at a steady pace just under
that burst size is never seen.

All inputs below are **estimates** (an office user's write pattern), and
the twin must label them so. The tables come from exact compound-Poisson
probabilities (Panjer recursion), checked by a seeded simulation.

Estimated owner behaviour while at work (8 h a day): single modifying
writes at 120 an hour, plus copy bursts at 1 an hour whose size is
geometric with mean 200 files. At night (16 h): 2 background writes an
hour. Budget: one false lockout per identity per year (1 in 250 working
days). The attacker accepts a 5 % chance per day of being seen.

| Window W | Threshold θ (events in W) | Attacker at night, unseen | Attacker by day, 95 % unseen |
|---|---|---|---|
| 10 s | 1,519 | 8.7 million files/night (θ/W) | 1.45 million/day |
| 60 s | 1,530 | 1.47 million/night | 244,000/day |
| 600 s | 1,640 | 157,000/night | 26,000/day |
| 3,600 s | 2,152 | **34,432/night** | **5,360/day** |

- Short windows are the worst: the threshold barely changes (it is the
  burst tail), but the attacker's safe rate is θ/W.
- **The trace's own detector** signals 40 s after the first file at
  8 files a second, which implies a threshold of about 320 events in
  40 s. Against the estimated owner above, that threshold fires on about
  80 % of working days: **about 200 false lockouts a year** for one
  identity. The twin's 40-second signal is only honest for an owner who
  never copies a folder.
- **Two fixes, combined:** a night threshold set from night behaviour
  (θ = 8 per hour at the same budget) leaves the attacker **128 files a
  night**; a daily-total threshold per identity (mean 2,560, θ = 5,253)
  leaves about **1,220 extra files a day**. Together: about **1,350 files
  a day**, so an estimated 400,000-file reach takes about 300 days
  instead of about 10.
- The sliding-window false rate is about 2.2 times the non-overlapping
  approximation (seeded simulation: 35 false-lockout days in 4,000 at
  W = 600 s, against a budget of 16), so every threshold is calibrated by
  simulation before it is pinned.

## Motivation

- It is the twin's own stated blind spot, and the reader can see it move
  with one slider (the window) and one switch (the signal).
- It explains a real design choice in behavioural detectors without
  naming any vendor's internals: why thresholds are per identity, per
  time of day, and cumulative, not one global rate.
- It complements DCI-223 (content sampling in DellCyberDetect): that
  item catches encryption by what the blocks look like, this one by how
  fast they change. Together they bound both kinds of evasion.
- DellPowerScaleCybersecurity has had no item in the catalog before this
  slot (DCI-226 is the other).

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellPowerScaleCybersecurity/backend/app/engine.py`: one incident,
  `ENCRYPT_FILES_PER_SECOND = 8`, `T_FIRST_ENCRYPTED = 620`, signal at
  660 s, lockout at 700 s, `SEVERITY` per phase. No model of the
  owner's legitimate activity, no threshold, no window.
- `usecases.py` and `catalog.py` describe the detector qualitatively
  (signals and severities, lockout scoped by directory-group reach,
  48-hour default expiry, all from Superna's documentation as the README
  says).
- DCI-099 (Approved) builds a CUSUM detector for PhysicsData's sensor
  drift. That is a different signal (a continuous level, not event
  counts) and a different twin; this item may reuse its notation but not
  its code.

## Proposed design

### Data model

- `ActivityProfile(singles_per_h_day, bursts_per_h_day, burst_mean,
  singles_per_h_night, day_hours, source)`, with `source = "estimate"`
  on the default profile.
- `Detector(kind, window_s, threshold, period)` with `kind` in `rate`,
  `rate_by_period`, `daily_total`, and `period` in `day`, `night`, `all`.
- `Budget(false_lockouts_per_year = 1, working_days = 250,
  attacker_risk_per_day = 0.05)`.

### Mathematics

Events from the owner in a window of W seconds are compound Poisson:
singles N₁ ~ Poisson(λW) plus K ~ Poisson(βW) bursts, each of size
S ~ Geometric(p) on 1, 2, ... with mean 1/p. The burst part has the
Panjer recursion

g(0) = e^(−βW), g(n) = (βW / n) · Σ_{k=1..n} k · p(1−p)^(k−1) · g(n−k),

and the window count's pmf is g convolved with the Poisson pmf (computed
in log space; e^(−960) underflows for the daily total).

Threshold: θ_W = min{c : P(N_W > c) ≤ b_W}, where b_W is the per-window
budget. The non-overlapping approximation b_W = (1/250)/(day_s / W)
undercounts a sliding window, so θ_W is then raised until a seeded
sliding-window simulation meets the daily budget.

Attacker alone (night, background ~0): evenly spaced events put at most
⌈rW⌉ in any window, so the safe rate is r* = θ/W exactly.

Attacker under the owner's noise (day): the largest a (events per
window) with P(N_W > θ − a) ≤ 0.05 / (day_s / W); safe rate a/W.

Daily total: the same compound sum over the whole working day
(mean 120·8 + 8·200 = 2,560); θ_day at the 1/250 tail; attacker's
extra files a day is the largest a with P(N_day > θ_day − a) ≤ 0.05.

### Algorithm

`backend/app/slow.py` (pure): `window_pmf(profile, W, period)`,
`threshold(profile, W, budget)`, `calibrate(profile, W, budget, seed)`
(sliding simulation, raises θ until the daily false rate meets the
budget), `safe_rate(profile, detector, budget, period)` and
`days_to_reach(files, detectors)`. A new trace variant
`GET /api/incident?attacker=slow` replays the incident at the night
safe rate under each detector, so the hero counters stay as they are and
the slow attack is a second story beside the fast one.

## Implementation steps

1. Write `DellPowerScaleCybersecurity/spec_slow_attack.md` with the
   derivations above and the tables re-computed by
   `tools/psc_slow_tables.py` (deterministic Panjer plus seeded
   sliding simulation, seed 228).
2. Write `slow.py` with the four-row window table, the night and daily
   thresholds and the trace-implied false-lockout rate pinned in tests.
3. Add the `slow` trace variant and a "detector" control (rate,
   by-period, daily total); keep `unaffectedUsersInterrupted = 0` on
   every step of both traces.
4. Add a use case and a tour stop, labelled as estimates, and a line in
   the README replacing "leaves no event" with the numbers.

## Acceptance criteria

- Panjer pmfs sum to 1 within 1e-9 for every window in the table.
- The four thresholds and safe rates match the table after calibration
  is applied (pinned values are the calibrated ones, with the
  uncalibrated ones in the spec for reference).
- The trace-implied threshold (320 events in 40 s) reproduces about 80 %
  false-lockout days under the default profile.
- The seeded simulation's false-lockout rate at each pinned threshold is
  within the budget's 95 % binomial interval.
- No existing counter or test of the fast incident changes.

## Effort estimate with reasoning

XL (3 or more days) and **Deep reasoning**: the compound-Poisson
derivation, the sliding-window correction, the calibration loop and the
honest labelling of every estimated input need long design and checking
passes; the code itself is modest.

## Risks

- The owner profile drives every number. The twin must show it as an
  editable estimate, not as a fact about any real user or product.
- Real detectors use more signals than counts (rename patterns, file
  types, honeypot files). The spec must say this is a counts-only
  model of the twin's stated threshold, not of Dell's or Superna's
  detector.
- A daily-total detector detects late (end of day). The spec states the
  delay next to the file count, so it is not read as a pure win.

## Status history

- 2026-12-11: Proposed (20:00 ET slot). `engine.py`, `README.md`,
  `usecases.py` read on `add-ai-factory-twins` 5a22ed8. Tables from a
  scratch Panjer script with a seeded sliding-window check (seed 226);
  all activity inputs and the 400,000-file reach are estimates.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
