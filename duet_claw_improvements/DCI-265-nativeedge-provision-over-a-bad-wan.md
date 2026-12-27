# DCI-265 What a bad WAN does to DellNativeEdge's 240 s provision: four devices pulling about 24 GB in lockstep need about a 1 Gb/s link to fit the trace, take about 65 minutes at 50 Mb/s, and with an outage every few hours a resumable pull finishes in 68 minutes where restarting from zero takes 81 (at 20 Mb/s, 170 against 265) (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellNativeEdge's `provision` step says the OS and platform software are
"pulled, not pushed", by all four endpoints in lockstep, and
"interruption-tolerant by design: resume on WAN return". The trace gives
it 240 s (elapsed 360 to 600 s). It gives no image size and no link
speed, so "resume" is a word rather than a number, and a reader cannot
tell what kind of site the 240 s describes.

This item adds a provisioning model with the link and the outages as
inputs:

- Work: W = endpoints × image size × 8 bits. With an illustrative 6 GB a
  device and four devices, W = 192 Gb.
- Clean time: W/B plus a fixed verify-and-install time I (illustrative
  48 s, so that a 1 Gb/s link reproduces the trace's 240 s).
- Outages: the WAN alternates up periods (mean U) and down periods (mean
  D), both exponential. Illustrative U = 190 min and D = 10 min, so the
  link is up 95 % of the time.
- **Resume** (what the twin's prose claims): progress survives an outage,
  so E[T] = t + (t/U)(D + r) + I, where t = W/B and r is a 30 s
  reconnect cost.
- **Restart from zero** (the counterfactual): an outage loses the pull, so
  E[T] = (U + D)(e^{t/U} − 1) + I, the standard result for a task of
  length t under exponential interruptions with repair.

| Link | Clean | Resume | Restart |
|---|---|---|---|
| 1 Gb/s | 4.0 min | 4.2 min | 4.2 min |
| 100 Mb/s | 32.8 min | 34.6 min | 37.5 min |
| 50 Mb/s | 64.8 min | 68.3 min | 80.9 min |
| 20 Mb/s | 160.8 min | 169.6 min | 265.0 min |
| 10 Mb/s | 320.8 min | 338.5 min | 878.4 min |

The lesson: on a good link resume barely matters; once the pull is as
long as the time between outages it decides the day, because restart
time grows exponentially in t/U while resume grows linearly.

## Motivation

- "Resume" is the twin's distinguishing claim for the provision step and
  the only one with no number behind it.
- The 240 s silently assumes a fibre-class site link; most of the twin's
  stated sites (shops, substations, race weekends) are not that. The
  model shows what the same step looks like there.
- DCI-210 covers site availability with a second node, and DCI-066 covers
  drift while the WAN is dark in PhysicsFleet; neither models a transfer
  across outages.

## Current state

- `DellNativeEdge/backend/app/engine.py` at `5f368ec`: `provision` step
  (about lines 341 to 400), elapsed 600 s after `onboard` at 360 s; its
  technical prose: "OS + platform runtime pulled by all four endpoints in
  lockstep: fetch from Orchestrator, verify against attestation-rooted
  trust, install. Interruption-tolerant by design: resume on WAN return."
- `_endpoints()` returns the four endpoints; `OnboardState` has no byte or
  link fields.
- `DellNativeEdge/backend/app/scenarios.py` has an attestation-failure
  scenario but no WAN scenario.

## Proposed design

- `backend/app/wan.py` (pure):
  - `WanInputs(endpoints=4, image_gb=6.0, link_mbps=1000, up_min=190,
    down_min=10, reconnect_s=30, install_s=48)`.
  - `clean_s`, `resume_s`, `restart_s` as above; `implied_link_mbps(240)`
    returns the link that reproduces the trace (1,000 Mb/s with the
    defaults).
  - `table()` returns the five rows above.
- `/api/wan` with the inputs as query parameters. The happy-path trace
  stays as it is; its prose gains one sentence naming the implied link.
- Optional scenario "a bad WAN day": the provision step dwells with a
  progress bar that pauses for each outage and resumes, using a seeded
  outage sequence so the trace stays deterministic.

## Implementation steps

1. Look in Dell's NativeEdge documentation for the operating-system and
   platform image sizes and any statement on resumable downloads or
   minimum site bandwidth; cite what exists and keep the rest
   illustrative.
2. Write `wan.py` and `tests/test_wan.py` pinning the table above to
   0.1 min and checking that resume ≤ restart for every row and that both
   equal clean plus I as U grows without bound.
3. Add `/api/wan` and a small table beside the provision step.
4. If John wants it, add the seeded "bad WAN day" scenario with its own
   golden.

## Acceptance criteria

- The defaults reproduce the trace's 240 s at 1 Gb/s.
- The five-row table is pinned and resume never exceeds restart.
- Every input on the response carries "illustrative" unless a Dell
  source replaces it.
- The existing golden is byte-identical.

## Effort estimate with reasoning

M (about 3 to 5 hours): closed-form formulas, one endpoint, a table, and
a documentation search; the optional scenario adds an hour.

## Risks

- Image size and outage statistics are illustrative; the table's shape
  holds for any values, the minutes do not.
- Lockstep means one outage stalls all four devices; if NativeEdge pulls
  per device independently, the model splits W but the conclusion holds.
- Real outages are not exponential (they cluster); a heavier tail makes
  restart worse still, so the comparison is conservative.

## Status history

- 2026-12-13: Proposed (00:00 ET slot). Step times and prose read from
  `DellNativeEdge` at `add-ai-factory-twins` (`5f368ec`); table from a
  scratch calculation of the formulas above, all estimates.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
